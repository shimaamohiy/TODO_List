
def test_register_user(client):
    response = client.post(
        "/users/register",
        json={
            "full_name": "Ahmed Mohamed",
            "email": "ahmed@test.com",
            "password": "password123"
        }
    )

    assert response.status_code == 201
    assert response.json()["full_name"] == "Ahmed Mohamed"
    assert response.json()["email"] == "ahmed@test.com"
    assert response.json()["role"] == "student"


def test_duplicate_email(client):
    user_data = {
        "full_name": "Ahmed Mohamed",
        "email": "duplicate@test.com",
        "password": "password123"
    }

    first_response = client.post(
        "/users/register",
        json=user_data
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/users/register",
        json=user_data
    )

    assert second_response.status_code == 409


def test_password_not_returned(client):
    response = client.post(
        "/users/register",
        json={
            "full_name": "Test User",
            "email": "secure@test.com",
            "password": "password123"
        }
    )

    assert response.status_code == 201
    assert "password" not in response.json()
    assert "password_hash" not in response.json()


def test_get_user_by_id(client):
    create_response = client.post(
        "/users/register",
        json={
            "full_name": "Sara Ali",
            "email": "sara@test.com",
            "password": "password123"
        }
    )

    user_id = create_response.json()["id"]

    response = client.get(f"/users/{user_id}")

    assert response.status_code == 200
    assert response.json()["full_name"] == "Sara Ali"
def test_login_success(client):
    # Register a user first
    register_response = client.post(
        "/users/register",
        json={
            "full_name": "Login Test",
            "email": "login@test.com",
            "password": "12345678"
        }
    )

    assert register_response.status_code == 201

    # Login with correct credentials
    response = client.post(
        "/users/login",
        json={
            "email": "login@test.com",
            "password": "12345678"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password(client):
    # Register a user first
    client.post(
        "/users/register",
        json={
            "full_name": "Login Test",
            "email": "login@test.com",
            "password": "12345678"
        }
    )

    # Login with wrong password
    response = client.post(
        "/users/login",
        json={
            "email": "login@test.com",
            "password": "wrongpassword"
        }
    )

    assert response.status_code == 401