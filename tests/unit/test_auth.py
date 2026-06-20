import uuid


def unique_email(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4()}@example.com"


def test_register_creates_user(client):
    email = unique_email("new-user")
    response = client.post(
        "/auth/register",
        json={"email": email, "password": "super-secret-password"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == email
    assert body["is_active"] is True
    assert "id" in body


def test_register_rejects_duplicate_email(client):
    payload = {"email": unique_email("duplicate"), "password": "super-secret-password"}

    first_response = client.post("/auth/register", json=payload)
    second_response = client.post("/auth/register", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert second_response.json()["error"]["code"] == "email_already_registered"


def test_login_returns_jwt_token(client):
    payload = {"email": unique_email("login-user"), "password": "super-secret-password"}
    client.post("/auth/register", json=payload)

    response = client.post("/auth/login", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["expires_in_seconds"] > 0
    assert body["user"]["email"] == payload["email"]


def test_login_rejects_invalid_password(client):
    email = unique_email("wrong-password")
    client.post(
        "/auth/register",
        json={"email": email, "password": "super-secret-password"},
    )

    response = client.post(
        "/auth/login",
        json={"email": email, "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_credentials"
