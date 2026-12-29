from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from src.connections.postgresql import get_async_session
from src.connections.redis import get_redis
from src.models.user import User
from src.repositories.token import TokenRepository
from src.repositories.user import UserRepository
from src.services.auth import AuthService, InvalidTokenError

bearer = HTTPBearer(auto_error=False, scheme_name="BearerAuth")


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


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> User:
    error = HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Not authenticated.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise error
    try:
        return await service.get_user_from_access_token(credentials.credentials)
    except InvalidTokenError as exc:
        raise error from exc
