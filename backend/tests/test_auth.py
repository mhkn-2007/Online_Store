import pytest

BASE = "/api/v1/auth"
USER = {"username": "ali", "email": "ali@example.com", "password": "password123"}
LOGIN = {"email": USER["email"], "password": USER["password"]}


@pytest.fixture
def tokens(client):
    client.post(f"{BASE}/register", json=USER)
    return client.post(f"{BASE}/login", json=LOGIN).json()


def auth(tokens):
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def refresh_body(tokens):
    return {"refresh_token": tokens["refresh_token"]}


def test_register(client):
    response = client.post(f"{BASE}/register", json=USER)
    assert response.status_code == 201
    assert response.json()["email"] == USER["email"]
    assert "password_hash" not in response.json()


def test_register_duplicate(client):
    client.post(f"{BASE}/register", json=USER)
    assert client.post(f"{BASE}/register", json=USER).status_code == 409


def test_register_invalid_body(client):
    response = client.post(f"{BASE}/register", json={**USER, "password": "short"})
    assert response.status_code == 422


def test_login(tokens):
    assert tokens["token_type"] == "bearer"


def test_login_wrong_password_then_rate_limit(client):
    client.post(f"{BASE}/register", json=USER)
    bad = {**LOGIN, "password": "wrong-password"}
    for _ in range(5):
        assert client.post(f"{BASE}/login", json=bad).status_code == 401
    assert client.post(f"{BASE}/login", json=bad).status_code == 429


def test_refresh_token_is_single_use(client, tokens):
    body = refresh_body(tokens)
    assert client.post(f"{BASE}/refresh", json=body).status_code == 200
    assert client.post(f"{BASE}/refresh", json=body).status_code == 401


def test_logout(client, tokens):
    body = refresh_body(tokens)
    response = client.post(f"{BASE}/logout", json=body, headers=auth(tokens))
    assert response.status_code == 204
    assert client.post(f"{BASE}/refresh", json=body).status_code == 401


def test_logout_requires_auth(client, tokens):
    response = client.post(f"{BASE}/logout", json=refresh_body(tokens))
    assert response.status_code == 401


def test_change_password(client, tokens):
    body = {"current_password": USER["password"], "new_password": "new-password123"}
    response = client.patch(f"{BASE}/password", json=body, headers=auth(tokens))
    assert response.status_code == 204
    assert client.post(f"{BASE}/refresh", json=refresh_body(tokens)).status_code == 401
    new_login = {**LOGIN, "password": "new-password123"}
    assert client.post(f"{BASE}/login", json=new_login).status_code == 200


def test_change_password_wrong_current(client, tokens):
    body = {"current_password": "nope", "new_password": "new-password123"}
    response = client.patch(f"{BASE}/password", json=body, headers=auth(tokens))
    assert response.status_code == 400
