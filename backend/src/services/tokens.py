from datetime import timedelta

import jwt
from redis.asyncio import Redis

from src.config import settings
from src.schemas.auth import TokenPair
from src.security import create_token, decode_token


def _refresh_key(jti: str) -> str:
    return f"auth:refresh:{jti}"


def _version_key(user_id: int) -> str:
    return f"auth:version:{user_id}"


async def issue_tokens(redis: Redis, user_id: int) -> TokenPair:
    access_lifetime = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_lifetime = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    version = int(await redis.get(_version_key(user_id)) or 0)
    refresh_token = create_token(user_id, "refresh", refresh_lifetime, ver=version)
    jti = decode_token(refresh_token, "refresh")["jti"]
    await redis.set(_refresh_key(jti), user_id, ex=refresh_lifetime)
    return TokenPair(
        access_token=create_token(user_id, "access", access_lifetime),
        refresh_token=refresh_token,
        expires_in=int(access_lifetime.total_seconds()),
    )


async def consume_refresh_token(redis: Redis, token: str) -> int | None:
    """Invalidate a refresh token and return its user id, or None if it is not usable."""
    try:
        payload = decode_token(token, "refresh")
    except jwt.InvalidTokenError:
        return None
    user_id = int(payload["sub"])
    # DEL is atomic, so a token can be used only once
    if not await redis.delete(_refresh_key(payload["jti"])):
        return None
    if payload.get("ver") != int(await redis.get(_version_key(user_id)) or 0):
        return None
    return user_id


async def revoke_all_refresh_tokens(redis: Redis, user_id: int) -> None:
    await redis.incr(_version_key(user_id))
