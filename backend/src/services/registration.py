import json
from datetime import timedelta

from redis.asyncio import Redis
from starlette.concurrency import run_in_threadpool

from src.models.user import User
from src.repositories.user import DuplicateUserError, UserRepository
from src.schemas.auth import UserRegister
from src.security import password_hash
from src.services.email_verification import (
    EmailVerificationService,
    InvalidVerificationCodeError,
)


class RegistrationService:
    PENDING_TTL = timedelta(minutes=15)
    PURPOSE = "registration"

    def __init__(
        self,
        users: UserRepository,
        redis: Redis,
        verification: EmailVerificationService,
    ) -> None:
        self.users = users
        self.redis = redis
        self.verification = verification

    @staticmethod
    def _pending_key(email: str) -> str:
        return f"registration:pending:{email.strip().lower()}"

    async def start(self, data: UserRegister) -> None:
        email = data.email.lower()
        if await self.users.exists(email, data.username, data.phone):
            raise DuplicateUserError
        if await self.redis.exists(self._pending_key(email)):
            raise DuplicateUserError
        password_digest = await run_in_threadpool(password_hash.hash, data.password)
        pending = {
            "username": data.username,
            "email": email,
            "password_hash": password_digest,
            "phone": data.phone,
        }
        await self.redis.set(
            self._pending_key(email), json.dumps(pending), ex=self.PENDING_TTL
        )
        try:
            await self.verification.send_code(email, self.PURPOSE)
        except Exception:
            await self.redis.delete(self._pending_key(email))
            raise

    async def confirm(self, email: str, code: str) -> User:
        normalized_email = email.strip().lower()
        key = self._pending_key(normalized_email)
        raw = await self.redis.get(key)
        if raw is None:
            raise InvalidVerificationCodeError
        await self.verification.verify_code(normalized_email, self.PURPOSE, code)
        pending = json.loads(raw)
        user = User(
            username=pending["username"],
            email=pending["email"],
            password_hash=pending["password_hash"],
            phone=pending.get("phone"),
            avatar_key=None,
        )
        try:
            created = await self.users.create(user)
        except DuplicateUserError:
            await self.redis.delete(key)
            raise
        await self.redis.delete(key)
        return created
