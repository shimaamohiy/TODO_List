
def create_test_student(client):
    response = client.post(
        "/users/register",
        json={
            "full_name": "Test Student",
            "email": "completed@test.com",
            "password": "password123"
        }
    )

    assert response.status_code == 201
    return response.json()["id"]


def create_test_course(client):
    response = client.post(
        "/courses/",
        json={
            "course_code": "COMP101",
            "course_name": "Completed Course Test",
            "credit_hours": 3
        }
    )

    assert response.status_code == 201
    return response.json()["id"]


# Test 1: Add completed course successfully

def test_add_completed_course(client):
    student_id = create_test_student(client)
    course_id = create_test_course(client)

    response = client.post(
        "/completed-courses/",
        json={
            "student_id": student_id,
            "course_id": course_id,
            "grade": "A"
        }
    )

    assert response.status_code == 201
    assert response.json()["student_id"] == student_id
    assert response.json()["course_id"] == course_id
    assert response.json()["grade"] == "A"


# Test 2: Get all completed courses

def test_get_all_completed_courses(client):
    student_id = create_test_student(client)
    course_id = create_test_course(client)

    client.post(
        "/completed-courses/",
        json={
            "student_id": student_id,
            "course_id": course_id,
            "grade": "B"
        }
    )

    response = client.get("/completed-courses/")

    assert response.status_code == 200
    assert len(response.json()) == 1


# Test 3: Get completed courses by student ID

def test_get_completed_courses_by_student(client):
    student_id = create_test_student(client)
    course_id = create_test_course(client)

    client.post(
        "/completed-courses/",
        json={
            "student_id": student_id,
            "course_id": course_id,
            "grade": "A"
        }
    )

    response = client.get(
        f"/completed-courses/student/{student_id}"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["grade"] == "A"


# Test 4: Prevent duplicate completed course

def test_duplicate_completed_course(client):
    student_id = create_test_student(client)
    course_id = create_test_course(client)

    data = {
        "student_id": student_id,
        "course_id": course_id,
        "grade": "A"
    }

    first_response = client.post(
        "/completed-courses/",
        json=data
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/completed-courses/",
        json=data
    )

    assert second_response.status_code == 409

def test_student_cannot_add_completed_course(client):
    client.post("/users/register", json={
        "full_name": "Student",
        "email": "completedstudent@test.com",
        "password": "12345678"
    })

    login = client.post("/users/login", json={
        "email": "completedstudent@test.com",
        "password": "12345678"
    })

    client.headers.update({
        "Authorization": f"Bearer {login.json()['access_token']}"
    })

    response = client.post("/completed-courses/", json={
        "student_id": 1,
        "course_id": 1,
        "grade": "A"
    })

    assert response.status_code == 403


def test_student_cannot_view_all_completed_courses(client):
    client.post("/users/register", json={
        "full_name": "Student",
        "email": "viewallcompleted@test.com",
        "password": "12345678"
    })

    login = client.post("/users/login", json={
        "email": "viewallcompleted@test.com",
        "password": "12345678"
    })

    client.headers.update({
        "Authorization": f"Bearer {login.json()['access_token']}"
    })

    response = client.get("/completed-courses/")

    assert response.status_code == 403


def test_student_cannot_view_another_student_completed_courses(client):
    client.post("/users/register", json={
        "full_name": "Student",
        "email": "othercompleted@test.com",
        "password": "12345678"
    })

    login = client.post("/users/login", json={
        "email": "othercompleted@test.com",
        "password": "12345678"
    })

    client.headers.update({
        "Authorization": f"Bearer {login.json()['access_token']}"
    })

    response = client.get("/completed-courses/student/999")

    assert response.status_code == 403
