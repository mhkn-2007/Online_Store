from datetime import timedelta
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from redis.asyncio import Redis
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from src.api.dependencies import get_current_user, get_db
from src.connections.redis import get_redis
from src.models.user import User
from src.schemas.auth import (
    LoginRequest,
    PasswordChangeRequest,
    RefreshTokenRequest,
    TokenPair,
    UserPublic,
    UserRegister,
)
from src.security import DUMMY_HASH, decode_token, password_hash
from src.services.tokens import (
    consume_refresh_token,
    issue_tokens,
    revoke_all_refresh_tokens,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

Db = Annotated[AsyncSession, Depends(get_db)]
RedisClient = Annotated[Redis, Depends(get_redis)]
CurrentUser = Annotated[User, Depends(get_current_user)]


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


MAX_LOGIN_ATTEMPTS = 5
LOGIN_WINDOW = timedelta(minutes=15)


@router.post("/login", response_model=TokenPair)
async def login(
    data: LoginRequest, request: Request, db: Db, redis: RedisClient
) -> TokenPair:
    email = data.email.lower()
    client = request.client.host if request.client else "unknown"
    attempts_key = f"auth:attempts:{client}:{email}"
    await redis.set(attempts_key, 0, ex=LOGIN_WINDOW, nx=True)
    if await redis.incr(attempts_key) > MAX_LOGIN_ATTEMPTS:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many login attempts. Try again later.",
        )
    user = await db.scalar(select(User).where(func.lower(User.email) == email))
    valid = await run_in_threadpool(
        password_hash.verify, data.password, user.password_hash if user else DUMMY_HASH
    )
    if user is None or not valid:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Incorrect email or password."
        )
    await redis.delete(attempts_key)
    return await issue_tokens(redis, user.id)


@router.post("/refresh", response_model=TokenPair)
async def refresh(data: RefreshTokenRequest, db: Db, redis: RedisClient) -> TokenPair:
    user_id = await consume_refresh_token(redis, data.refresh_token)
    if user_id is None or await db.get(User, user_id) is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token.")
    return await issue_tokens(redis, user_id)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    data: RefreshTokenRequest, user: CurrentUser, redis: RedisClient
) -> None:
    invalid = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token.")
    try:
        payload = decode_token(data.refresh_token, "refresh")
    except jwt.InvalidTokenError as exc:
        raise invalid from exc
    if int(payload["sub"]) != user.id:
        raise invalid
    await consume_refresh_token(redis, data.refresh_token)


@router.patch("/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    data: PasswordChangeRequest, user: CurrentUser, db: Db, redis: RedisClient
) -> None:
    valid = await run_in_threadpool(
        password_hash.verify, data.current_password, user.password_hash
    )
    if not valid:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "Current password is incorrect."
        )
    user.password_hash = await run_in_threadpool(password_hash.hash, data.new_password)
    # revoke first: if Redis is down, the password stays unchanged
    await revoke_all_refresh_tokens(redis, user.id)
    await db.commit()
