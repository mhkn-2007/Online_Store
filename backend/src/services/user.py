from datetime import timedelta

from redis.asyncio import Redis

from src.models.user import User
from src.repositories.token import TokenRepository
from src.repositories.user import DuplicateUserError, UserRepository
from src.schemas.user import UserUpdate
from src.services.email_verification import (
    EmailVerificationService,
)


class UserNotFoundError(Exception):
    pass


class SelfDeactivationError(Exception):
    pass


class EmailAlreadyInUseError(Exception):
    pass


class EmailChangeNotRequestedError(Exception):
    pass


class UserService:
    EMAIL_CHANGE_PURPOSE = "email-change"
    EMAIL_CHANGE_TTL = timedelta(minutes=10)

    def __init__(
        self,
        users: UserRepository,
        tokens: TokenRepository,
        redis: Redis,
        verification: EmailVerificationService,
    ) -> None:
        self.users = users
        self.tokens = tokens
        self.redis = redis
        self.verification = verification

    @staticmethod
    def _pending_email_key(user_id: int) -> str:
        return f"user:email-change:pending:{user_id}"

    async def get(self, user_id: int) -> User:
        user = await self.users.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError
        return user

    async def list_users(
        self, page: int, page_size: int, is_active: bool | None
    ) -> tuple[list[User], int]:
        return await self.users.list_users((page - 1) * page_size, page_size, is_active)

    async def update(self, user: User, data: UserUpdate) -> User:
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            return user

        for field in ("username", "phone"):
            if field not in changes or changes[field] == getattr(user, field):
                continue
            existing = await self.users.get_by_unique_field(field, changes[field])
            if existing is not None and existing.id != user.id:
                raise DuplicateUserError

        return await self.users.update(user, changes)

    async def request_email_change(self, user: User, new_email: str) -> bool:
        normalized_email = new_email.strip().lower()
        if normalized_email == user.email.lower():
            await self.redis.delete(self._pending_email_key(user.id))
            return False

        existing = await self.users.get_by_email(normalized_email)
        if existing is not None and existing.id != user.id:
            raise EmailAlreadyInUseError

        key = self._pending_email_key(user.id)
        await self.redis.set(key, normalized_email, ex=self.EMAIL_CHANGE_TTL)
        try:
            await self.verification.send_code(
                normalized_email, f"{self.EMAIL_CHANGE_PURPOSE}:{user.id}"
            )
        except Exception:
            await self.redis.delete(key)
            raise
        return True

    async def confirm_email_change(self, user: User, code: str) -> User:
        key = self._pending_email_key(user.id)
        pending_email = await self.redis.get(key)
        if pending_email is None:
            raise EmailChangeNotRequestedError

        normalized_email = (
            (
                pending_email.decode()
                if isinstance(pending_email, bytes)
                else str(pending_email)
            )
            .strip()
            .lower()
        )

        await self.verification.verify_code(
            normalized_email, f"{self.EMAIL_CHANGE_PURPOSE}:{user.id}", code
        )

        existing = await self.users.get_by_email(normalized_email)
        if existing is not None and existing.id != user.id:
            await self.redis.delete(key)
            raise EmailAlreadyInUseError

        try:
            updated = await self.users.update(
                user, {"email": normalized_email, "email_verified": True}
            )
        except DuplicateUserError:
            await self.redis.delete(key)
            raise

        await self.redis.delete(key)
        return updated

    async def deactivate(self, user_id: int, admin: User) -> None:
        if user_id == admin.id:
            raise SelfDeactivationError
        user = await self.get(user_id)
        # Revoke sessions before changing the database; if Redis is down, nothing changes.
        await self.tokens.bump_version(user.id)
        await self.users.update(user, {"is_active": False})
        await self.redis.delete(self._pending_email_key(user.id))
