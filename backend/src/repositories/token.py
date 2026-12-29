from datetime import timedelta

from redis.asyncio import Redis


def _refresh_key(jti: str) -> str:
    return f"auth:refresh:{jti}"


def _version_key(user_id: int) -> str:
    return f"auth:version:{user_id}"


def _attempts_key(identifier: str) -> str:
    return f"auth:attempts:{identifier}"


class TokenRepository:
    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    async def save_refresh(self, jti: str, user_id: int, lifetime: timedelta) -> None:
        await self.redis.set(_refresh_key(jti), user_id, ex=lifetime)

    async def delete_refresh(self, jti: str) -> bool:
        # DEL is atomic, so a token can be used only once
        return bool(await self.redis.delete(_refresh_key(jti)))

    async def get_version(self, user_id: int) -> int:
        return int(await self.redis.get(_version_key(user_id)) or 0)

    async def bump_version(self, user_id: int) -> None:
        await self.redis.incr(_version_key(user_id))

    async def add_login_attempt(self, identifier: str, window: timedelta) -> int:
        key = _attempts_key(identifier)
        await self.redis.set(key, 0, ex=window, nx=True)
        return await self.redis.incr(key)

    async def clear_login_attempts(self, identifier: str) -> None:
        await self.redis.delete(_attempts_key(identifier))
