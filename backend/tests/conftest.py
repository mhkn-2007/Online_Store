import os
from datetime import UTC, datetime

os.environ["DATABASE_URL"] = "postgresql+asyncpg://test:test@localhost:5432/test"
os.environ["PROJECT_NAME"] = "test"
os.environ["API_V1_STR"] = "/api/v1"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-that-is-at-least-32-bytes"
os.environ["JWT_ALGORITHM"] = "HS256"

import pytest
from fastapi.testclient import TestClient

from src.api.dependencies import get_token_repository, get_user_repository
from src.main import app


class FakeUserRepository:
    def __init__(self):
        self.users = {}

    async def get_by_id(self, user_id):
        return self.users.get(user_id)

    async def get_by_email(self, email):
        return next((u for u in self.users.values() if u.email == email), None)

    async def exists(self, email, username):
        return any(
            u.email == email or u.username == username for u in self.users.values()
        )

    async def create(self, user):
        user.id = len(self.users) + 1
        user.created_at = datetime.now(UTC)
        user.updated_at = None
        self.users[user.id] = user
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
    users, tokens = FakeUserRepository(), FakeTokenRepository()
    app.dependency_overrides[get_user_repository] = lambda: users
    app.dependency_overrides[get_token_repository] = lambda: tokens
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client
    app.dependency_overrides.clear()
