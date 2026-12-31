from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User


class DuplicateUserError(Exception):
    """A unique constraint on the users table was violated."""


class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, user_id: int) -> User | None:
        return await self.db.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        query = select(User).where(func.lower(User.email) == email.lower())
        return await self.db.scalar(query)

    async def get_by_username(self, username: str) -> User | None:
        return await self.db.scalar(select(User).where(User.username == username))

    async def exists(self, email: str, username: str, phone: str | None = None) -> bool:
        conditions = [func.lower(User.email) == email.lower(), User.username == username]
        if phone is not None:
            conditions.append(User.phone == phone)
        query = select(User.id).where(or_(*conditions))
        return await self.db.scalar(query.limit(1)) is not None

    async def create(self, user: User) -> User:
        self.db.add(user)
        try:
            await self.db.commit()
        except IntegrityError as exc:
            await self.db.rollback()
            raise DuplicateUserError from exc
        await self.db.refresh(user)
        return user

    async def update_password(self, user: User, password_hash: str) -> None:
        user.password_hash = password_hash
        await self.db.commit()
