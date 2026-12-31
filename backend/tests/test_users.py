import pytest

from src.models.enums import UserRole
from tests.test_auth import BASE as AUTH
from tests.test_auth import register_and_verify

ME = "/api/v1/users/me"
EMAIL_CHANGE = f"{ME}/email-change"
VERIFY_EMAIL_CHANGE = f"{EMAIL_CHANGE}/verify"
ADMIN = "/api/v1/admin/users"
BOSS = {
    "username": "boss",
    "email": "boss@example.com",
    "password": "password123",
    "phone": "09111111111",
}
SARA = {
    "username": "sara",
    "email": "sara@example.com",
    "password": "password123",
    "phone": "09123456789",
}


def login(client, user):
    client.cookies.clear()
    body = {"identifier": user["email"], "password": user["password"]}
    return client.post(f"{AUTH}/login", json=body)


@pytest.fixture
def people(client):
    register_and_verify(client, BOSS)
    register_and_verify(client, SARA)
    client.app.state.test_users.users[1].role = UserRole.ADMIN
    return client


def assert_no_secrets(body):
    assert not {"password", "password_hash", "token"} & set(body)


@pytest.mark.parametrize(
    "method,url",
    [
        ("get", ME),
        ("patch", ME),
        ("post", EMAIL_CHANGE),
        ("post", VERIFY_EMAIL_CHANGE),
        ("get", ADMIN),
        ("get", f"{ADMIN}/1"),
        ("patch", f"{ADMIN}/1"),
        ("delete", f"{ADMIN}/1"),
    ],
)
def test_requires_authentication(client, method, url):
    assert client.request(method, url, json={}).status_code == 401


@pytest.mark.parametrize(
    "method,url",
    [
        ("get", ADMIN),
        ("get", f"{ADMIN}/1"),
        ("patch", f"{ADMIN}/1"),
        ("delete", f"{ADMIN}/1"),
    ],
)
def test_admin_routes_forbidden_for_customers(people, method, url):
    login(people, SARA)
    assert people.request(method, url, json={}).status_code == 403


def test_get_and_update_profile(people):
    login(people, SARA)
    assert_no_secrets(people.get(ME).json())
    response = people.patch(ME, json={"username": "sara2", "phone": None})
    assert response.status_code == 200
    assert response.json()["username"] == "sara2"
    assert response.json()["phone"] is None
    assert response.json()["email"] == SARA["email"]
    assert response.json()["email_verified"] is True


@pytest.mark.parametrize(
    "body",
    [
        {"username": "a"},
        {"username": None},
        {"email": "new@example.com"},
        {"email": None},
        {"phone": "123"},
        {"role": "admin"},
        {"is_active": False},
    ],
)
def test_update_validation(people, body):
    login(people, SARA)
    assert people.patch(ME, json=body).status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        {"username": "boss"},
        {"phone": "09111111111"},
    ],
)
def test_update_conflict(people, body):
    login(people, SARA)
    assert people.patch(ME, json=body).status_code == 409


def test_unchanged_unique_fields_are_allowed(people):
    login(people, SARA)
    response = people.patch(
        ME, json={"username": SARA["username"], "phone": SARA["phone"]}
    )
    assert response.status_code == 200


def test_email_change_requires_code_and_updates_only_after_confirmation(people):
    login(people, SARA)
    people.app.state.test_email_codes.clear()
    new_email = "New@Example.com"

    response = people.post(EMAIL_CHANGE, json={"new_email": new_email})
    assert response.status_code == 202
    assert response.json()["message"].startswith("A verification code was sent")
    assert people.get(ME).json()["email"] == SARA["email"]
    assert people.get(ME).json()["email_verified"] is True

    codes = people.app.state.test_email_codes
    assert "new@example.com" in codes
    verify = people.post(VERIFY_EMAIL_CHANGE, json={"code": codes["new@example.com"]})
    assert verify.status_code == 200
    assert verify.json()["email"] == "new@example.com"
    assert verify.json()["email_verified"] is True
    assert "new@example.com" in codes


def test_email_change_rejects_duplicate_email(people):
    login(people, SARA)
    response = people.post(EMAIL_CHANGE, json={"new_email": "BOSS@example.com"})
    assert response.status_code == 409
    assert people.get(ME).json()["email"] == SARA["email"]


def test_email_change_same_email_does_not_send_code(people):
    login(people, SARA)
    people.app.state.test_email_codes.clear()
    response = people.post(EMAIL_CHANGE, json={"new_email": SARA["email"].upper()})
    assert response.status_code == 202
    assert "already your current email" in response.json()["message"]
    assert people.app.state.test_email_codes == {}


def test_email_change_wrong_code_does_not_update_email(people):
    login(people, SARA)
    assert (
        people.post(EMAIL_CHANGE, json={"new_email": "new@example.com"}).status_code
        == 202
    )
    response = people.post(VERIFY_EMAIL_CHANGE, json={"code": "000000"})
    assert response.status_code == 400
    assert people.get(ME).json()["email"] == SARA["email"]


def test_email_change_rechecks_uniqueness_before_confirmation(people):
    login(people, SARA)
    people.app.state.test_email_codes.clear()
    response = people.post(EMAIL_CHANGE, json={"new_email": "raced@example.com"})
    assert response.status_code == 202
    code = people.app.state.test_email_codes["raced@example.com"]

    # Simulate another account claiming the address after the OTP was sent.
    people.app.state.test_users.users[1].email = "raced@example.com"
    confirm = people.post(VERIFY_EMAIL_CHANGE, json={"code": code})
    assert confirm.status_code == 409
    assert people.app.state.test_users.users[2].email == SARA["email"]


def test_email_change_requires_pending_request(people):
    login(people, SARA)
    response = people.post(VERIFY_EMAIL_CHANGE, json={"code": "123456"})
    assert response.status_code == 400


def test_admin_list_and_pagination(people):
    login(people, BOSS)
    body = people.get(ADMIN, params={"page": 2, "page_size": 1}).json()
    assert body["pagination"] == {
        "page": 2,
        "page_size": 1,
        "total": 2,
        "pages": 2,
    }
    assert body["items"][0]["username"] == "sara"
    assert_no_secrets(body["items"][0])
    assert people.get(ADMIN, params={"page_size": 101}).status_code == 422
    assert people.get(ADMIN, params={"page": 0}).status_code == 422


def test_admin_get_and_update(people):
    login(people, BOSS)
    assert people.get(f"{ADMIN}/2").json()["role"] == "customer"
    assert people.patch(f"{ADMIN}/2", json={"username": "renamed"}).status_code == 200
    assert people.patch(f"{ADMIN}/2", json={"username": "boss"}).status_code == 409
    assert people.patch(f"{ADMIN}/2", json={"role": "admin"}).status_code == 422
    assert (
        people.patch(f"{ADMIN}/2", json={"email": "other@example.com"}).status_code
        == 422
    )
    assert people.get(f"{ADMIN}/99").status_code == 404
    assert people.patch(f"{ADMIN}/99", json={}).status_code == 404
    assert people.delete(f"{ADMIN}/99").status_code == 404


def test_deactivation_blocks_the_account(people):
    login(people, SARA)
    sara_cookies = dict(people.cookies)
    login(people, BOSS)
    assert people.delete(f"{ADMIN}/2").status_code == 204
    assert people.get(f"{ADMIN}/2").json()["is_active"] is False
    inactive = people.get(ADMIN, params={"is_active": False}).json()
    assert [user["id"] for user in inactive["items"]] == [2]

    people.cookies.clear()
    people.cookies.set("access_token", sara_cookies["access_token"])
    assert people.get(ME).status_code == 401
    people.cookies.clear()
    people.cookies.set("refresh_token", sara_cookies["refresh_token"])
    assert people.post(f"{AUTH}/refresh").status_code == 401
    assert login(people, SARA).status_code == 401

    codes = people.app.state.test_email_codes
    codes.clear()
    response = people.post(f"{AUTH}/forgot-password", json={"email": SARA["email"]})
    assert response.status_code == 202
    assert not codes


def test_admin_cannot_deactivate_self(people):
    login(people, BOSS)
    assert people.delete(f"{ADMIN}/1").status_code == 409
