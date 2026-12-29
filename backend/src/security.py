from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import jwt
from pwdlib import PasswordHash

from src.config import settings

password_hash = PasswordHash.recommended()
# verified when the user does not exist, so login timing does not reveal emails
DUMMY_HASH = password_hash.hash(uuid4().hex)


def create_token(
    user_id: int, token_type: str, lifetime: timedelta, **claims: Any
) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "jti": uuid4().hex,
        "iat": now,
        "exp": now + lifetime,
        **claims,
    }
    return jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def decode_token(token: str, token_type: str) -> dict[str, Any]:
    payload = jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
        options={"require": ["sub", "type", "jti", "exp"]},
    )
    if payload["type"] != token_type:
        raise jwt.InvalidTokenError("Wrong token type")
    return payload
