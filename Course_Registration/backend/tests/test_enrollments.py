
# Helper functions to prepare test data

def create_student(client):
    response = client.post(
        "/users/register",
        json={
            "full_name": "Test Student",
            "email": "student@test.com",
            "password": "password123"
        }
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_course(client, code, hours=3):
    response = client.post(
        "/courses/",
        json={
            "course_code": code,
            "course_name": f"{code} Course",
            "credit_hours": hours
        }
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_section(client, course_id, number, start, end, days="Monday"):
    response = client.post(
        "/sections/",
        json={
            "course_id": course_id,
            "section_number": number,
            "instructor_name": "Dr. Test",
            "days": days,
            "start_time": start,
            "end_time": end,
            "capacity": 30,
            "room": "Room 1"
        }
    )
    assert response.status_code == 201
    return response.json()["id"]


def create_test_student(client, email):
    register = client.post("/users/register", json={
        "full_name": "Test Student",
        "email": email,
        "password": "12345678"
    })
    assert register.status_code == 201

    login = client.post("/users/login", json={
        "email": email,
        "password": "12345678"
    })
    assert login.status_code == 200

    return login.json()["access_token"]


# Test 1: Successful enrollment

def test_successful_enrollment(client):
    student_id = create_student(client)
    course_id = create_course(client, "ENR101")
    section_id = create_section(
        client, course_id, "01", "08:00", "09:00"
    )

    response = client.post("/enrollments/", json={
        "student_id": student_id,
        "section_id": section_id
    })

    assert response.status_code == 201
    assert response.json()["student_id"] == student_id
    assert response.json()["section_id"] == section_id
    assert response.json()["status"] == "enrolled"


# Test 2: Prevent duplicate enrollment

def test_duplicate_enrollment(client):
    student_id = create_student(client)
    course_id = create_course(client, "ENR102")
    section_id = create_section(
        client, course_id, "01", "08:00", "09:00"
    )

    first_response = client.post("/enrollments/", json={
        "student_id": student_id,
        "section_id": section_id
    })

    assert first_response.status_code == 201

    second_response = client.post("/enrollments/", json={
        "student_id": student_id,
        "section_id": section_id
    })

    assert second_response.status_code == 409


# Test 3: Prevent schedule conflict

def test_schedule_conflict(client):
    student_id = create_student(client)

    course1 = create_course(client, "ENR103")
    course2 = create_course(client, "ENR104")

    section1 = create_section(
        client, course1, "01", "09:00", "10:30"
    )

    section2 = create_section(
        client, course2, "01", "10:00", "11:00"
    )

    first_response = client.post("/enrollments/", json={
        "student_id": student_id,
        "section_id": section1
    })

    assert first_response.status_code == 201

    second_response = client.post("/enrollments/", json={
        "student_id": student_id,
        "section_id": section2
    })

    assert second_response.status_code == 400


# Test 4: Prevent enrollment without prerequisites

def test_missing_prerequisite(client):
    student_id = create_student(client)

    prerequisite_course = create_course(client, "ENR105")
    target_course = create_course(client, "ENR106")

    section_id = create_section(
        client, target_course, "01", "08:00", "09:00"
    )

    prerequisite_response = client.post("/prerequisites/", json={
        "course_id": target_course,
        "prerequisite_course_id": prerequisite_course
    })

    assert prerequisite_response.status_code == 201

    response = client.post("/enrollments/", json={
        "student_id": student_id,
        "section_id": section_id
    })

    assert response.status_code == 400


# Test 5: Prevent exceeding 18 credit hours

def test_credit_hours_limit(client):
    student_id = create_student(client)

    for i in range(1, 7):
        course_id = create_course(client, f"CR{i:03d}", 3)

        section_id = create_section(
            client,
            course_id,
            "01",
            f"{7+i:02d}:00",
            f"{8+i:02d}:00"
        )

        response = client.post("/enrollments/", json={
            "student_id": student_id,
            "section_id": section_id
        })

        assert response.status_code == 201

    extra_course = create_course(client, "CR007", 3)

    extra_section = create_section(
        client, extra_course, "01", "14:00", "15:00"
    )

    response = client.post("/enrollments/", json={
        "student_id": student_id,
        "section_id": extra_section
    })

    assert response.status_code == 400


# Test 6: Student cannot enroll another student

def test_student_cannot_enroll_another_student(client):
    student_token = create_test_student(
        client, "anotherstudent@test.com"
    )

    client.headers.update({
        "Authorization": f"Bearer {student_token}"
    })

    response = client.post("/enrollments/", json={
        "student_id": 999,
        "section_id": 1
    })

    assert response.status_code == 403


# Test 7: Student cannot view another student's enrollments

def test_student_cannot_view_another_student_enrollments(client):
    student_token = create_test_student(
        client, "viewstudent@test.com"
    )

    client.headers.update({
        "Authorization": f"Bearer {student_token}"
    })

    response = client.get("/enrollments/student/999")

    assert response.status_code == 403


# Test 8: Student cannot view all enrollments

def test_student_cannot_view_all_enrollments(client):
    student_token = create_test_student(
        client, "allstudent@test.com"
    )

    client.headers.update({
        "Authorization": f"Bearer {student_token}"
    })

    response = client.get("/enrollments/")

    assert response.status_code == 403


# Test 9: Student cannot drop another student's enrollment

def test_student_cannot_drop_another_student_enrollment(client):

    # Register Student One
    student_one = client.post("/users/register", json={
        "full_name": "Student One",
        "email": "studentone@test.com",
        "password": "12345678"
    })

    assert student_one.status_code == 201
    student_one_id = student_one.json()["id"]

    # Register Student Two
    student_two = client.post("/users/register", json={
        "full_name": "Student Two",
        "email": "studenttwo@test.com",
        "password": "12345678"
    })

    assert student_two.status_code == 201

    # Create course and section using Admin token
    course_id = create_course(client, "SEC101")

    section_id = create_section(
        client, course_id, "01", "10:00", "12:00", "Sunday"
    )

    # Login as Student One
    login_one = client.post("/users/login", json={
        "email": "studentone@test.com",
        "password": "12345678"
    })

    assert login_one.status_code == 200

    client.headers.update({
        "Authorization": f"Bearer {login_one.json()['access_token']}"
    })

    # Student One enrolls themselves
    enrollment = client.post("/enrollments/", json={
        "student_id": student_one_id,
        "section_id": section_id
    })

    assert enrollment.status_code == 201
    enrollment_id = enrollment.json()["id"]

    # Login as Student Two
    login_two = client.post("/users/login", json={
        "email": "studenttwo@test.com",
        "password": "12345678"
    })

    assert login_two.status_code == 200

    client.headers.update({
        "Authorization": f"Bearer {login_two.json()['access_token']}"
    })

    # Student Two tries to drop Student One's enrollment
    response = client.delete(f"/enrollments/{enrollment_id}")

    assert response.status_code == 403
