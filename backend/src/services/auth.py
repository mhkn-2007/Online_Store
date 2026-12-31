from datetime import timedelta

import jwt
from starlette.concurrency import run_in_threadpool

from src.models.user import User
from src.repositories.token import TokenRepository
from src.repositories.user import DuplicateUserError, UserRepository
from src.schemas.auth import (
    LoginRequest,
    PasswordChangeRequest,
    TokenPair,
    UserRegister,
)
from src.security import DUMMY_HASH, decode_token, password_hash
from src.services.tokens import consume_refresh_token, issue_tokens

MAX_LOGIN_ATTEMPTS = 5
LOGIN_WINDOW = timedelta(minutes=15)


class UserAlreadyExistsError(Exception):
    pass


class TooManyAttemptsError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class InvalidTokenError(Exception):
    pass


class WrongPasswordError(Exception):
    pass


class AuthService:
    def __init__(self, users: UserRepository, tokens: TokenRepository) -> None:
        self.users = users
        self.tokens = tokens

    async def register(self, data: UserRegister) -> User:
        email = data.email.lower()
        if await self.users.exists(email, data.username, data.phone):
            raise UserAlreadyExistsError
        user = User(
            username=data.username,
            email=email,
            password_hash=await run_in_threadpool(password_hash.hash, data.password),
            phone=data.phone,
            avatar_key=None,
        )
        try:
            return await self.users.create(user)
        except DuplicateUserError as exc:
            raise UserAlreadyExistsError from exc

    async def login(self, data: LoginRequest, client: str) -> TokenPair:
        login = data.identifier.strip()
        user = await self.users.get_by_email(login.lower()) if "@" in login else None
        user = user or await self.users.get_by_username(login)
        # keyed by account, so switching between username and email adds no extra tries
        identifier = f"{client}:{user.id if user else login.lower()}"
        attempts = await self.tokens.add_login_attempt(identifier, LOGIN_WINDOW)
        if attempts > MAX_LOGIN_ATTEMPTS:
            raise TooManyAttemptsError
        valid = await run_in_threadpool(
            password_hash.verify,
            data.password,
            user.password_hash if user else DUMMY_HASH,
        )
        if user is None or not valid or not user.is_active:
            raise InvalidCredentialsError
        await self.tokens.clear_login_attempts(identifier)
        return await issue_tokens(self.tokens, user.id)

    async def refresh(self, refresh_token: str) -> TokenPair:
        user_id = await consume_refresh_token(self.tokens, refresh_token)
        if user_id is None:
            raise InvalidTokenError
        user = await self.users.get_by_id(user_id)
        if user is None or not user.is_active:
            raise InvalidTokenError
        return await issue_tokens(self.tokens, user_id)

    async def logout(self, refresh_token: str) -> None:
        await consume_refresh_token(self.tokens, refresh_token)

    async def change_password(self, user: User, data: PasswordChangeRequest) -> None:
        valid = await run_in_threadpool(
            password_hash.verify, data.current_password, user.password_hash
        )
        if not valid:
            raise WrongPasswordError
        new_hash = await run_in_threadpool(password_hash.hash, data.new_password)
        # revoke first: if Redis is down, the password stays unchanged
        await self.tokens.bump_version(user.id)
        await self.users.update_password(user, new_hash)

    async def get_user_from_access_token(self, token: str) -> User:
        try:
            payload = decode_token(token, "access")
        except jwt.InvalidTokenError as exc:
            raise InvalidTokenError from exc
        user = await self.users.get_by_id(int(payload["sub"]))
        if user is None or not user.is_active:
            raise InvalidTokenError
        return user
