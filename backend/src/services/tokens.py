from datetime import timedelta

import jwt

from src.config import settings
from src.repositories.token import TokenRepository
from src.schemas.auth import TokenPair
from src.security import create_token, decode_token


async def issue_tokens(tokens: TokenRepository, user_id: int) -> TokenPair:
    access_lifetime = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_lifetime = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    version = await tokens.get_version(user_id)
    refresh_token = create_token(user_id, "refresh", refresh_lifetime, ver=version)
    jti = decode_token(refresh_token, "refresh")["jti"]
    await tokens.save_refresh(jti, user_id, refresh_lifetime)
    return TokenPair(
        access_token=create_token(user_id, "access", access_lifetime),
        refresh_token=refresh_token,
        expires_in=int(access_lifetime.total_seconds()),
    )


async def consume_refresh_token(tokens: TokenRepository, token: str) -> int | None:
    """Invalidate a refresh token and return its user id, or None if it is not usable."""
    try:
        payload = decode_token(token, "refresh")
    except jwt.InvalidTokenError:
        return None
    user_id = int(payload["sub"])
    if not await tokens.delete_refresh(payload["jti"]):
        return None
    if payload.get("ver") != await tokens.get_version(user_id):
        return None
    return user_id
