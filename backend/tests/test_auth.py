import pytest

BASE = "/api/v1/auth"
USER = {"username": "ali", "email": "ali@example.com", "password": "password123"}
LOGIN = {"identifier": USER["email"], "password": USER["password"]}


def register_and_verify(client, user=USER):
    started = client.post(f"{BASE}/register", json=user)
    assert started.status_code == 202
    code = client.app.state.test_email_codes[user["email"]]
    return client.post(
        f"{BASE}/verify-email", json={"email": user["email"], "code": code}
    )


@pytest.fixture
def tokens(client):
    register_and_verify(client)
    client.post(f"{BASE}/login", json=LOGIN)
    return dict(client.cookies)


def use_refresh(client, tokens):
    client.cookies.clear()
    client.cookies.set("refresh_token", tokens["refresh_token"])
    return client.post(f"{BASE}/refresh")


def test_register_requires_email_verification(client):
    response = client.post(f"{BASE}/register", json=USER)
    assert response.status_code == 202
    assert client.app.state.test_email_codes[USER["email"]]
    assert client.post(f"{BASE}/login", json=LOGIN).status_code == 401


def test_verify_email_creates_user(client):
    response = register_and_verify(client)
    assert response.status_code == 201
    assert response.json()["email"] == USER["email"]
    assert "password_hash" not in response.json()


def test_register_duplicate(client):
    assert register_and_verify(client).status_code == 201
    assert client.post(f"{BASE}/register", json=USER).status_code == 409


def test_register_invalid_body(client):
    response = client.post(f"{BASE}/register", json={**USER, "password": "short"})
    assert response.status_code == 422


def test_verify_email_rejects_wrong_code(client):
    client.post(f"{BASE}/register", json=USER)
    response = client.post(
        f"{BASE}/verify-email", json={"email": USER["email"], "code": "000000"}
    )
    assert response.status_code == 400


def test_login_sets_http_only_cookies(client):
    register_and_verify(client)
    response = client.post(f"{BASE}/login", json=LOGIN)
    assert response.status_code == 204
    cookies = response.headers.get_list("set-cookie")
    assert len(cookies) == 2
    assert all("HttpOnly" in c and "Secure" in c for c in cookies)


def test_login_wrong_password_then_rate_limit(client):
    register_and_verify(client)
    bad = {**LOGIN, "password": "wrong-password"}
    for _ in range(5):
        assert client.post(f"{BASE}/login", json=bad).status_code == 401
    assert client.post(f"{BASE}/login", json=bad).status_code == 429


def test_refresh_token_is_single_use(client, tokens):
    assert use_refresh(client, tokens).status_code == 204
    assert use_refresh(client, tokens).status_code == 401


def test_logout(client, tokens):
    assert client.post(f"{BASE}/logout").status_code == 204
    assert not client.cookies
    assert use_refresh(client, tokens).status_code == 401


def test_logout_without_access_token(client, tokens):
    client.cookies.delete("access_token")
    assert client.post(f"{BASE}/logout").status_code == 204
    assert not client.cookies
    assert use_refresh(client, tokens).status_code == 401


def test_logout_without_cookies_is_idempotent(client):
    assert client.post(f"{BASE}/logout").status_code == 204


def test_change_password(client, tokens):
    body = {"current_password": USER["password"], "new_password": "new-password123"}
    response = client.patch(f"{BASE}/password", json=body)
    assert response.status_code == 204
    assert use_refresh(client, tokens).status_code == 401
    new_login = {**LOGIN, "password": "new-password123"}
    assert client.post(f"{BASE}/login", json=new_login).status_code == 204


def test_change_password_wrong_current(client, tokens):
    body = {"current_password": "nope", "new_password": "new-password123"}
    response = client.patch(f"{BASE}/password", json=body)
    assert response.status_code == 400


def test_login_with_username(client):
    register_and_verify(client)
    body = {**LOGIN, "identifier": USER["username"]}
    assert client.post(f"{BASE}/login", json=body).status_code == 204


@pytest.mark.parametrize("phone", ["0912345678", "091234567890", "0912345678a"])
def test_register_rejects_bad_phone(client, phone):
    assert (
        client.post(f"{BASE}/register", json={**USER, "phone": phone}).status_code
        == 422
    )


def test_register_duplicate_phone(client):
    register_and_verify(client, {**USER, "phone": "09123456789"})
    other = {
        **USER,
        "username": "sara",
        "email": "sara@example.com",
        "phone": "09123456789",
    }
    assert client.post(f"{BASE}/register", json=other).status_code == 409


def test_forgot_and_reset_password(client, tokens):
    email = USER["email"]
    assert (
        client.post(f"{BASE}/forgot-password", json={"email": email}).status_code == 202
    )
    code = client.app.state.test_email_codes[email]
    body = {"email": email, "code": code, "new_password": "new-password123"}
    assert client.post(f"{BASE}/reset-password", json=body).status_code == 204
    assert client.post(f"{BASE}/reset-password", json=body).status_code == 400
    assert use_refresh(client, tokens).status_code == 401
    new_login = {**LOGIN, "password": "new-password123"}
    assert client.post(f"{BASE}/login", json=new_login).status_code == 204


def test_forgot_password_unknown_email(client):
    body = {"email": "nobody@example.com"}
    assert client.post(f"{BASE}/forgot-password", json=body).status_code == 202
    assert not client.app.state.test_email_codes
