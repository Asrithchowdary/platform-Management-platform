def test_register_returns_token_and_user(client):
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "password": "Password123!",
        },
    )
    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "alice@example.com"
    assert "hashed_password" not in body["user"]


def test_register_rejects_duplicate_email(client, register):
    register("alice", "alice@example.com")
    response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "alice2",
            "email": "alice@example.com",
            "password": "Password123!",
        },
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_register_validates_password_and_email(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"username": "ab", "email": "not-an-email", "password": "short"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert len(body["error"]["details"]) >= 2


def test_login_and_me(client, register, auth_header):
    token = register("alice", "alice@example.com")

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "Password123!"},
    )
    assert response.status_code == 200
    token = response.json()

    me = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert me.status_code == 200
    assert me.json()["username"] == "alice"


def test_login_rejects_wrong_password(client, register):
    register("alice", "alice@example.com")
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword!"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_protected_endpoints_require_token(client):
    response = client.get("/api/v1/projects")
    assert response.status_code == 401
    assert response.headers.get("WWW-Authenticate") == "Bearer"


def test_invalid_token_is_rejected(client):
    response = client.get(
        "/api/v1/projects", headers={"Authorization": "Bearer not-a-real-token"}
    )
    assert response.status_code == 401


def test_logout_revokes_token(client, register, auth_header):
    token = register("alice", "alice@example.com")
    headers = auth_header(token)

    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
