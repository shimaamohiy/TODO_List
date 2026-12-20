
def test_register_user(client):
    response = client.post(
        "/auth/register",
        json={
            "full_name": "Ahmed Mohamed",
            "email": "ahmed@test.com",
            "password": "password123"
        }
    )

    assert response.status_code == 201
    assert response.json()["full_name"] == "Ahmed Mohamed"
    assert response.json()["email"] == "ahmed@test.com"
    assert "hashed_password" not in response.json()


def test_register_duplicate_email(client, registered_user):
    response = client.post(
        "/auth/register",
        json={
            "full_name": "Another User",
            "email": "test@example.com",
            "password": "password123"
        }
    )

    assert response.status_code == 409


def test_register_duplicate_email_ignores_case(client, registered_user):
    response = client.post(
        "/auth/register",
        json={
            "full_name": "Another User",
            "email": "TEST@Example.com",
            "password": "password123"
        }
    )

    assert response.status_code == 409


def test_register_invalid_email(client):
    response = client.post(
        "/auth/register",
        json={
            "full_name": "Test User",
            "email": "not-an-email",
            "password": "password123"
        }
    )

    assert response.status_code == 422


def test_register_short_password(client):
    response = client.post(
        "/auth/register",
        json={
            "full_name": "Test User",
            "email": "short@test.com",
            "password": "123"
        }
    )

    assert response.status_code == 422


def test_login_success(client, registered_user):
    response = client.post(
        "/auth/login",
        data={
            "username": "test@example.com",
            "password": "password123"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password(client, registered_user):
    response = client.post(
        "/auth/login",
        data={
            "username": "test@example.com",
            "password": "wrongpassword"
        }
    )

    assert response.status_code == 401


def test_get_current_user(client, auth_headers):
    response = client.get(
        "/auth/me",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"


def test_get_current_user_without_token(client):
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_register_normalizes_email_case(client):
    response = client.post(
        "/auth/register",
        json={
            "full_name": "Case User",
            "email": "CaseUser@Example.com",
            "password": "password123"
        }
    )
    assert response.status_code == 201
    assert response.json()["email"] == "caseuser@example.com"
