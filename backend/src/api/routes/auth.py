from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from redis.asyncio import Redis
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from src.api.dependencies import get_db
from src.connections.redis import get_redis
from src.models.user import User
from src.schemas.auth import (
    UserPublic,
    UserRegister,
)
from src.security import password_hash

router = APIRouter(prefix="/auth", tags=["Authentication"])

Db = Annotated[AsyncSession, Depends(get_db)]
RedisClient = Annotated[Redis, Depends(get_redis)]


@router.post(
    "/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED
)
async def register(data: UserRegister, db: Db) -> User:
    email = data.email.lower()
    conflict = HTTPException(
        status.HTTP_409_CONFLICT, "Email or username already exists."
    )
    query = select(User.id).where(
        or_(func.lower(User.email) == email, User.username == data.username)
    )
    if await db.scalar(query.limit(1)) is not None:
        raise conflict
    user = User(
        username=data.username,
        email=email,
        password_hash=await run_in_threadpool(password_hash.hash, data.password),
        phone=data.phone,
        avatar_url="",
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise conflict from exc
    await db.refresh(user)
    return user
