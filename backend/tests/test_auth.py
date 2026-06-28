"""Tests for the authentication endpoints.

POST   /api/v1/auth/register  — create account, get tokens
POST   /api/v1/auth/login     — authenticate, get tokens
POST   /api/v1/auth/refresh   — exchange refresh token for new access token
GET    /api/v1/auth/me        — current user profile
"""

API_PREFIX = "/api/v1"
TEST_EMAIL = "testuser@example.com"
TEST_PASSWORD = "TestPass123"
TEST_FULL_NAME = "Test User"

REGISTER_PAYLOAD = {
    "email": TEST_EMAIL,
    "password": TEST_PASSWORD,
    "full_name": TEST_FULL_NAME,
}


async def test_register_user(client):
    """Registering a new user returns 201, tokens, and the user profile."""
    response = await client.post(f"{API_PREFIX}/auth/register", json=REGISTER_PAYLOAD)
    assert response.status_code == 201
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["expires_in"] > 0
    user = data["user"]
    assert user["email"] == TEST_EMAIL
    assert user["full_name"] == TEST_FULL_NAME
    assert user["is_active"] is True
    # password_hash must never be exposed in the API response
    assert "password" not in user
    assert "password_hash" not in user


async def test_login_success(client):
    """A registered user can log in and receive tokens."""
    await client.post(f"{API_PREFIX}/auth/register", json=REGISTER_PAYLOAD)
    response = await client.post(
        f"{API_PREFIX}/auth/login",
        json={"email": TEST_EMAIL, "password": TEST_PASSWORD},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == TEST_EMAIL


async def test_login_wrong_password(client):
    """Logging in with the wrong password is rejected with 401."""
    await client.post(f"{API_PREFIX}/auth/register", json=REGISTER_PAYLOAD)
    response = await client.post(
        f"{API_PREFIX}/auth/login",
        json={"email": TEST_EMAIL, "password": "WrongPassword123"},
    )
    assert response.status_code == 401


async def test_login_unknown_user(client):
    """Logging in with an unregistered email is rejected with 401."""
    response = await client.post(
        f"{API_PREFIX}/auth/login",
        json={"email": "nobody@example.com", "password": TEST_PASSWORD},
    )
    assert response.status_code == 401


async def test_get_me(auth_headers, client):
    """The /auth/me endpoint returns the authenticated user's profile."""
    response = await client.get(f"{API_PREFIX}/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == TEST_EMAIL
    assert data["full_name"] == TEST_FULL_NAME
    assert "password" not in data
    assert "password_hash" not in data


async def test_refresh_token(client):
    """A valid refresh token can be exchanged for a new access token."""
    reg = await client.post(f"{API_PREFIX}/auth/register", json=REGISTER_PAYLOAD)
    refresh_token = reg.json()["refresh_token"]
    response = await client.post(
        f"{API_PREFIX}/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["user"]["email"] == TEST_EMAIL


async def test_duplicate_registration(client):
    """Registering the same email twice is rejected with 409."""
    first = await client.post(f"{API_PREFIX}/auth/register", json=REGISTER_PAYLOAD)
    assert first.status_code == 201
    second = await client.post(f"{API_PREFIX}/auth/register", json=REGISTER_PAYLOAD)
    assert second.status_code == 409


async def test_me_requires_authentication(client):
    """Calling /auth/me without a token is rejected with 401."""
    response = await client.get(f"{API_PREFIX}/auth/me")
    assert response.status_code == 401
