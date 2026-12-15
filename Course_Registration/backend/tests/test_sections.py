
# Test 1: Create a section successfully

def test_create_section(client):
    course_response = client.post(
        "/courses/",
        json={
            "course_code": "SEC101",
            "course_name": "Testing Course",
            "credit_hours": 3
        }
    )

    course_id = course_response.json()["id"]

    response = client.post(
        "/sections/",
        json={
            "course_id": course_id,
            "section_number": "01",
            "instructor_name": "Dr. Ahmed",
            "days": "Sunday, Tuesday",
            "start_time": "10:00",
            "end_time": "11:30",
            "capacity": 30,
            "room": "Lab 1"
        }
    )

    assert response.status_code == 201
    assert response.json()["section_number"] == "01"
    assert response.json()["course_id"] == course_id


# Test 2: Get all sections

def test_get_all_sections(client):
    course_response = client.post(
        "/courses/",
        json={
            "course_code": "SEC102",
            "course_name": "Database Course",
            "credit_hours": 3
        }
    )

    course_id = course_response.json()["id"]

    client.post(
        "/sections/",
        json={
            "course_id": course_id,
            "section_number": "01",
            "instructor_name": "Dr. Sara",
            "days": "Monday",
            "start_time": "09:00",
            "end_time": "10:00",
            "capacity": 25,
            "room": "Room 2"
        }
    )

    response = client.get("/sections/")

    assert response.status_code == 200
    assert len(response.json()) == 1


# Test 3: Get section by ID

def test_get_section_by_id(client):
    course_response = client.post(
        "/courses/",
        json={
            "course_code": "SEC103",
            "course_name": "Python Course",
            "credit_hours": 3
        }
    )

    course_id = course_response.json()["id"]

    create_response = client.post(
        "/sections/",
        json={
            "course_id": course_id,
            "section_number": "02",
            "instructor_name": "Dr. Ali",
            "days": "Wednesday",
            "start_time": "12:00",
            "end_time": "13:00",
            "capacity": 20,
            "room": "Lab 3"
        }
    )

    section_id = create_response.json()["id"]

    response = client.get(f"/sections/{section_id}")

    assert response.status_code == 200
    assert response.json()["section_number"] == "02"


# Test 4: Update section

def test_update_section(client):
    course_response = client.post(
        "/courses/",
        json={
            "course_code": "SEC104",
            "course_name": "Java Course",
            "credit_hours": 3
        }
    )

    course_id = course_response.json()["id"]

    create_response = client.post(
        "/sections/",
        json={
            "course_id": course_id,
            "section_number": "01",
            "instructor_name": "Dr. Ahmed",
            "days": "Sunday",
            "start_time": "08:00",
            "end_time": "09:00",
            "capacity": 20,
            "room": "Room 1"
        }
    )

    section_id = create_response.json()["id"]

    response = client.put(
        f"/sections/{section_id}",
        json={
            "course_id": course_id,
            "section_number": "02",
            "instructor_name": "Dr. Sara",
            "days": "Monday",
            "start_time": "10:00",
            "end_time": "11:00",
            "capacity": 30,
            "room": "Room 5"
        }
    )

    assert response.status_code == 200
    assert response.json()["section_number"] == "02"
    assert response.json()["instructor_name"] == "Dr. Sara"


# Test 5: Delete section

def test_delete_section(client):
    course_response = client.post(
        "/courses/",
        json={
            "course_code": "SEC105",
            "course_name": "C++ Course",
            "credit_hours": 3
        }
    )

    course_id = course_response.json()["id"]

    create_response = client.post(
        "/sections/",
        json={
            "course_id": course_id,
            "section_number": "01",
            "instructor_name": "Dr. Mohamed",
            "days": "Tuesday",
            "start_time": "11:00",
            "end_time": "12:00",
            "capacity": 25,
            "room": "Lab 4"
        }
    )

    section_id = create_response.json()["id"]

    response = client.delete(f"/sections/{section_id}")

    assert response.status_code in [200, 204]

    get_response = client.get(f"/sections/{section_id}")

    assert get_response.status_code == 404


# Test 6: Get nonexistent section

def test_get_nonexistent_section(client):
    response = client.get("/sections/999")

    assert response.status_code == 404

def test_student_cannot_create_section(client):
    client.post("/users/register", json={
        "full_name": "Test Student",
        "email": "sectionstudent@test.com",
        "password": "12345678"
    })

    login = client.post("/users/login", json={
        "email": "sectionstudent@test.com",
        "password": "12345678"
    })

    student_token = login.json()["access_token"]
    client.headers.update({
        "Authorization": f"Bearer {student_token}"
    })

    response = client.post("/sections/", json={
        "course_id": 1,
        "section_number": 1,
        "instructor_name": "Test Instructor",
        "days": "Sunday",
        "start_time": "10:00",
        "end_time": "12:00",
        "capacity": 30,
        "room": "A101"
    })

    assert response.status_code == 403


def test_create_section_without_token(client):
    client.headers.pop("Authorization", None)

    response = client.post("/sections/", json={
        "course_id": 1,
        "section_number": 1,
        "instructor_name": "Test Instructor",
        "days": "Sunday",
        "start_time": "10:00",
        "end_time": "12:00",
        "capacity": 30,
        "room": "A101"
    })

    assert response.status_code == 401

def test_student_cannot_update_section(client):
    client.post("/users/register", json={
        "full_name": "Student",
        "email": "updatestudent@test.com",
        "password": "12345678"
    })

    login = client.post("/users/login", json={
        "email": "updatestudent@test.com",
        "password": "12345678"
    })

    token = login.json()["access_token"]
    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    response = client.put("/sections/1", json={
        "course_id": 1,
        "section_number": 1,
        "instructor_name": "Updated Instructor",
        "days": "Monday",
        "start_time": "10:00",
        "end_time": "12:00",
        "capacity": 30,
        "room": "A101"
    })

    assert response.status_code == 403


def test_student_cannot_delete_section(client):
    client.post("/users/register", json={
        "full_name": "Student",
        "email": "deletestudent@test.com",
        "password": "12345678"
    })

    login = client.post("/users/login", json={
        "email": "deletestudent@test.com",
        "password": "12345678"
    })

    token = login.json()["access_token"]
    client.headers.update({
        "Authorization": f"Bearer {token}"
    })

    response = client.delete("/sections/1")

    assert response.status_code == 403
