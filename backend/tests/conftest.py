import os
import re
from datetime import UTC, datetime

os.environ["DATABASE_URL"] = "postgresql+asyncpg://test:test@localhost:5432/test"
os.environ["PROJECT_NAME"] = "test"
os.environ["API_V1_STR"] = "/api/v1"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-that-is-at-least-32-bytes"
os.environ["JWT_ALGORITHM"] = "HS256"

import pytest
from fastapi.testclient import TestClient

from src.api.dependencies import (
    get_email_verification_service,
    get_redis,
    get_token_repository,
    get_user_repository,
)
from src.main import app
from src.models.enums import UserRole
from src.repositories.user import DuplicateUserError
from src.services.email_verification import EmailVerificationService


class FakeRedis:
    def __init__(self):
        self.data = {}

    async def set(self, key, value, ex=None, nx=False, keepttl=False):
        if nx and key in self.data:
            return False
        self.data[key] = value
        return True

    async def get(self, key):
        return self.data.get(key)

    async def exists(self, key):
        return int(key in self.data)

    async def delete(self, *keys):
        deleted = 0
        for key in keys:
            deleted += int(self.data.pop(key, None) is not None)
        return deleted


class FakeUserRepository:
    def __init__(self):
        self.users = {}

    async def get_by_id(self, user_id):
        return self.users.get(user_id)

    async def get_by_email(self, email):
        return next((u for u in self.users.values() if u.email == email), None)

    async def get_by_username(self, username):
        return next((u for u in self.users.values() if u.username == username), None)

    async def get_by_unique_field(self, field, value):
        if value is None:
            return None
        return next(
            (u for u in self.users.values() if getattr(u, field) == value), None
        )

    async def exists(self, email, username, phone=None):
        return any(
            u.email == email
            or u.username == username
            or (phone is not None and u.phone == phone)
            for u in self.users.values()
        )

    async def create(self, user):
        user.id = len(self.users) + 1
        user.created_at = datetime.now(UTC)
        user.updated_at = None
        # column defaults are only applied by a real database
        user.role = UserRole.CUSTOMER
        user.is_active = True
        user.email_verified = True
        self.users[user.id] = user
        return user

    async def list_users(self, offset, limit, is_active=None):
        rows = [u for u in self.users.values() if is_active in (None, u.is_active)]
        return rows[offset : offset + limit], len(rows)

    async def update(self, user, changes):
        for other in self.users.values():
            if other is not user and any(
                changes.get(f) is not None and getattr(other, f) == changes[f]
                for f in ("username", "email", "phone")
            ):
                raise DuplicateUserError
        for field, value in changes.items():
            setattr(user, field, value)
        return user

    async def update_password(self, user, password_hash):
        user.password_hash = password_hash


class FakeTokenRepository:
    def __init__(self):
        self.refresh = {}
        self.versions = {}
        self.attempts = {}

    async def save_refresh(self, jti, user_id, lifetime):
        self.refresh[jti] = user_id

    async def delete_refresh(self, jti):
        return self.refresh.pop(jti, None) is not None

    async def get_version(self, user_id):
        return self.versions.get(user_id, 0)

    async def bump_version(self, user_id):
        self.versions[user_id] = self.versions.get(user_id, 0) + 1

    async def add_login_attempt(self, identifier, window):
        self.attempts[identifier] = self.attempts.get(identifier, 0) + 1
        return self.attempts[identifier]

    async def clear_login_attempts(self, identifier):
        self.attempts.pop(identifier, None)


@pytest.fixture
def client():
    users, tokens, redis = FakeUserRepository(), FakeTokenRepository(), FakeRedis()
    email_codes = {}

    async def fake_sender(recipient, subject, body):
        email_codes[recipient] = re.search(r"\b(\d{6})\b", body).group(1)

    app.dependency_overrides[get_user_repository] = lambda: users
    app.dependency_overrides[get_token_repository] = lambda: tokens
    app.dependency_overrides[get_redis] = lambda: redis
    app.dependency_overrides[get_email_verification_service] = lambda: (
        EmailVerificationService(redis, sender=fake_sender)
    )
    app.state.test_email_codes = email_codes
    app.state.test_users = users

    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client

    app.dependency_overrides.clear()
    del app.state.test_email_codes
    del app.state.test_users
