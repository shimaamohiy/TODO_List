
def test_admin_can_create_course(client):

    response = client.post(
        "/courses/",
        json={
            "course_code": "ADMIN101",
            "course_name": "Admin Course",
            "credit_hours": 3
        }
    )

    assert response.status_code == 201


def test_student_cannot_create_course(client):

    # Register student
    client.post(
        "/users/register",
        json={
            "full_name": "Test Student",
            "email": "student@test.com",
            "password": "12345678"
        }
    )

    # Login student
    login_response = client.post(
        "/users/login",
        json={
            "email": "student@test.com",
            "password": "12345678"
        }
    )

    student_token = login_response.json()["access_token"]

    # Use student token
    client.headers.update({
        "Authorization": f"Bearer {student_token}"
    })

    response = client.post(
        "/courses/",
        json={
            "course_code": "STUDENT101",
            "course_name": "Student Course",
            "credit_hours": 3
        }
    )

    assert response.status_code == 403


def test_create_course_without_token(client):

    # Remove Admin token
    client.headers.pop("Authorization", None)

    response = client.post(
        "/courses/",
        json={
            "course_code": "NOAUTH101",
            "course_name": "Unauthorized Course",
            "credit_hours": 3
        }
    )

    assert response.status_code == 401
