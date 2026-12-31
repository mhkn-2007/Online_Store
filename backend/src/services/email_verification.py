import hashlib
import hmac
import json
import secrets
from datetime import timedelta
from typing import Protocol

from redis.asyncio import Redis

from src.config import settings
from src.services.email_delivery import send_email


class EmailSender(Protocol):
    async def __call__(self, recipient: str, subject: str, body: str) -> None: ...


class EmailVerificationError(Exception):
    pass


class InvalidVerificationCodeError(EmailVerificationError):
    pass


class VerificationAttemptsExceededError(EmailVerificationError):
    pass


class EmailVerificationService:
    """Reusable, purpose-scoped email OTP service backed by Redis."""

    def __init__(
        self,
        redis: Redis,
        sender: EmailSender = send_email,
        lifetime: timedelta = timedelta(minutes=10),
        max_attempts: int = 5,
    ) -> None:
        self.redis = redis
        self.sender = sender
        self.lifetime = lifetime
        self.max_attempts = max_attempts

    @staticmethod
    def _key(email: str, purpose: str) -> str:
        digest = hashlib.sha256(email.strip().lower().encode()).hexdigest()
        return f"email-verification:{purpose}:{digest}"

    @staticmethod
    def _digest(email: str, purpose: str, code: str) -> str:
        value = f"{purpose}:{email.strip().lower()}:{code}"
        return hmac.new(
            settings.JWT_SECRET_KEY.encode(), value.encode(), hashlib.sha256
        ).hexdigest()

    async def send_code(self, email: str, purpose: str) -> None:
        normalized_email = email.strip().lower()
        code = f"{secrets.randbelow(1_000_000):06d}"
        payload = json.dumps(
            {"digest": self._digest(normalized_email, purpose, code), "attempts": 0}
        )
        await self.redis.set(
            self._key(normalized_email, purpose), payload, ex=self.lifetime
        )
        try:
            await self.sender(
                normalized_email,
                "Your verification code",
                f"Your verification code is {code}. It expires in {int(self.lifetime.total_seconds() // 60)} minutes.",
            )
        except Exception:
            await self.redis.delete(self._key(normalized_email, purpose))
            raise

    async def verify_code(self, email: str, purpose: str, code: str) -> None:
        key = self._key(email, purpose)
        raw = await self.redis.get(key)
        if raw is None:
            raise InvalidVerificationCodeError
        payload = json.loads(raw)
        attempts = int(payload.get("attempts", 0))
        if attempts >= self.max_attempts:
            await self.redis.delete(key)
            raise VerificationAttemptsExceededError
        expected = self._digest(email, purpose, code)
        if not hmac.compare_digest(str(payload["digest"]), expected):
            payload["attempts"] = attempts + 1
            if payload["attempts"] >= self.max_attempts:
                await self.redis.delete(key)
                raise VerificationAttemptsExceededError
            await self.redis.set(key, json.dumps(payload), keepttl=True)
            raise InvalidVerificationCodeError
        await self.redis.delete(key)
