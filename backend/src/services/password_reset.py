import logging
from datetime import timedelta

from starlette.concurrency import run_in_threadpool

from src.repositories.token import TokenRepository
from src.repositories.user import UserRepository
from src.security import password_hash
from src.services.email_delivery import EmailDeliveryError
from src.services.email_verification import (
    EmailVerificationService,
    InvalidVerificationCodeError,
)

logger = logging.getLogger(__name__)

PURPOSE = "password-reset"
MAX_REQUESTS = 5
REQUEST_WINDOW = timedelta(hours=1)


class TooManyResetRequestsError(Exception):
    pass


class PasswordResetService:
    def __init__(
        self,
        users: UserRepository,
        tokens: TokenRepository,
        verification: EmailVerificationService,
    ) -> None:
        self.users = users
        self.tokens = tokens
        self.verification = verification

    async def check_request(self, email: str) -> bool:
        """Rate limit the request and tell whether a code should be sent."""
        key = f"reset:{email.lower()}"
        if await self.tokens.add_login_attempt(key, REQUEST_WINDOW) > MAX_REQUESTS:
            raise TooManyResetRequestsError
        user = await self.users.get_by_email(email.lower())
        return user is not None and user.is_active

    async def send_code(self, email: str) -> None:
        try:
            await self.verification.send_code(email, PURPOSE)
        except EmailDeliveryError:
            logger.exception("Password reset email could not be sent")

    async def reset(self, email: str, code: str, new_password: str) -> None:
        await self.verification.verify_code(email, PURPOSE, code)
        user = await self.users.get_by_email(email.lower())
        if user is None or not user.is_active:
            raise InvalidVerificationCodeError
        new_hash = await run_in_threadpool(password_hash.hash, new_password)
        # revoke sessions first: if Redis is down, the password stays unchanged
        await self.tokens.bump_version(user.id)
        await self.users.update_password(user, new_hash)
