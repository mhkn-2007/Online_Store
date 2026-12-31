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
        query = select(User).where(func.lower(User.email) == email.strip().lower())
        return await self.db.scalar(query)

    async def get_by_username(self, username: str) -> User | None:
        return await self.db.scalar(select(User).where(User.username == username))

    async def get_by_unique_field(self, field: str, value: str | None) -> User | None:
        columns = {
            "username": User.username,
            "phone": User.phone,
        }
        if field not in columns:
            raise ValueError(f"Unsupported unique field: {field}")
        if value is None:
            return None
        return await self.db.scalar(select(User).where(columns[field] == value))

    async def exists(self, email: str, username: str, phone: str | None = None) -> bool:
        conditions = [
            func.lower(User.email) == email.strip().lower(),
            User.username == username,
        ]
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

    async def list_users(
        self, offset: int, limit: int, is_active: bool | None = None
    ) -> tuple[list[User], int]:
        query = select(User)
        if is_active is not None:
            query = query.where(User.is_active.is_(is_active))
        total = await self.db.scalar(select(func.count()).select_from(query.subquery()))
        rows = await self.db.scalars(
            query.order_by(User.id).offset(offset).limit(limit)
        )
        return list(rows), total or 0

    async def update(self, user: User, changes: dict[str, object]) -> User:
        for field, value in changes.items():
            setattr(user, field, value)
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
