
def create_student_token(client):
    # Register a new student
    register_response = client.post(
        "/users/register",
        json={
            "full_name": "Test Student",
            "email": "student_auth@test.com",
            "password": "password123"
        }
    )

    assert register_response.status_code == 201

    # Login as student
    login_response = client.post(
        "/users/login",
        json={
            "email": "student_auth@test.com",
            "password": "password123"
        }
    )

    assert login_response.status_code == 200

    return login_response.json()["access_token"]


def test_student_cannot_create_course(client):
    token = create_student_token(client)

    response = client.post(
        "/courses/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "course_code": "CS101",
            "course_name": "Introduction to Programming",
            "credit_hours": 3,
            "description": "Programming basics"
        }
    )

    assert response.status_code == 403


def test_admin_can_create_course(client):
    response = client.post(
        "/courses/",
        json={
            "course_code": "CS102",
            "course_name": "Database Systems",
            "credit_hours": 3,
            "description": "Database fundamentals"
        }
    )

    assert response.status_code == 201
    assert response.json()["course_code"] == "CS102"

def test_student_cannot_create_section(client):
    token = create_student_token(client)

    response = client.post(
        "/sections/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "course_id": 1,
            "section_number": "1",
            "instructor_name": "Test Instructor",
            "days": "Sunday",
            "start_time": "10:00",
            "end_time": "12:00",
            "capacity": 30,
            "room": "A1"
        }
    )

    assert response.status_code == 403


def test_student_cannot_create_prerequisite(client):
    token = create_student_token(client)

    response = client.post(
        "/prerequisites/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "course_id": 1,
            "prerequisite_course_id": 2
        }
    )

    assert response.status_code == 403


def test_student_cannot_add_completed_course(client):
    token = create_student_token(client)

    response = client.post(
        "/completed-courses/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "student_id": 1,
            "course_id": 1,
            "grade": "A"
        }
    )

    assert response.status_code == 403


def test_student_cannot_view_all_enrollments(client):
    token = create_student_token(client)

    response = client.get(
        "/enrollments/",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403
