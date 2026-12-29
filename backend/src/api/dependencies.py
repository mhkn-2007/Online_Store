from collections.abc import AsyncGenerator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from src.connections.postgresql import get_async_session
from src.models.user import User
from src.security import decode_token

bearer = HTTPBearer(auto_error=False, scheme_name="BearerAuth")


async def get_db() -> AsyncGenerator[AsyncSession]:
    async for session in get_async_session():
        yield session


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    error = HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Not authenticated.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise error
    try:
        payload = decode_token(credentials.credentials, "access")
    except jwt.InvalidTokenError as exc:
        raise error from exc
    user = await db.get(User, int(payload["sub"]))
    if user is None:
        raise error
    return user
