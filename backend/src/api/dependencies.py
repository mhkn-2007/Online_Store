from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyCookie
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from src.connections.postgresql import get_async_session
from src.connections.redis import get_redis
from src.models.enums import UserRole
from src.models.user import User
from src.repositories.token import TokenRepository
from src.repositories.user import UserRepository
from src.services.auth import AuthService, InvalidTokenError
from src.services.email_verification import EmailVerificationService
from src.services.password_reset import PasswordResetService
from src.services.registration import RegistrationService
from src.services.user import UserService

access_cookie = APIKeyCookie(name="access_token", auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession]:
    async for session in get_async_session():
        yield session


def get_user_repository(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> UserRepository:
    return UserRepository(db)


def get_token_repository(
    redis: Annotated[Redis, Depends(get_redis)],
) -> TokenRepository:
    return TokenRepository(redis)


def get_auth_service(
    users: Annotated[UserRepository, Depends(get_user_repository)],
    tokens: Annotated[TokenRepository, Depends(get_token_repository)],
) -> AuthService:
    return AuthService(users, tokens)


def get_email_verification_service(
    redis: Annotated[Redis, Depends(get_redis)],
) -> EmailVerificationService:
    return EmailVerificationService(redis)


def get_registration_service(
    users: Annotated[UserRepository, Depends(get_user_repository)],
    redis: Annotated[Redis, Depends(get_redis)],
    verification: Annotated[
        EmailVerificationService, Depends(get_email_verification_service)
    ],
) -> RegistrationService:
    return RegistrationService(users, redis, verification)


def get_password_reset_service(
    users: Annotated[UserRepository, Depends(get_user_repository)],
    tokens: Annotated[TokenRepository, Depends(get_token_repository)],
    verification: Annotated[
        EmailVerificationService, Depends(get_email_verification_service)
    ],
) -> PasswordResetService:
    return PasswordResetService(users, tokens, verification)


async def get_current_user(
    token: Annotated[str | None, Depends(access_cookie)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> User:
    error = HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated.")
    if token is None:
        raise error
    try:
        return await service.get_user_from_access_token(token)
    except InvalidTokenError as exc:
        raise error from exc


def get_user_service(
    users: Annotated[UserRepository, Depends(get_user_repository)],
    tokens: Annotated[TokenRepository, Depends(get_token_repository)],
    redis: Annotated[Redis, Depends(get_redis)],
    verification: Annotated[
        EmailVerificationService, Depends(get_email_verification_service)
    ],
) -> UserService:
    return UserService(users, tokens, redis, verification)


async def get_current_admin(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "You do not have permission to access this resource.",
        )
    return user
