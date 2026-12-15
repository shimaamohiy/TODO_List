
def create_test_course(client, code):
    response = client.post(
        "/courses/",
        json={
            "course_code": code,
            "course_name": f"{code} Course",
            "credit_hours": 3
        }
    )

    assert response.status_code == 201
    return response.json()["id"]


# Test 1: Add prerequisite successfully

def test_create_prerequisite(client):
    course_id = create_test_course(client, "PRE101")
    prerequisite_id = create_test_course(client, "PRE102")

    response = client.post(
        "/prerequisites/",
        json={
            "course_id": course_id,
            "prerequisite_course_id": prerequisite_id
        }
    )

    assert response.status_code == 201
    assert response.json()["course_id"] == course_id
    assert response.json()["prerequisite_course_id"] == prerequisite_id


# Test 2: Get all prerequisites

def test_get_all_prerequisites(client):
    course_id = create_test_course(client, "PRE103")
    prerequisite_id = create_test_course(client, "PRE104")

    client.post(
        "/prerequisites/",
        json={
            "course_id": course_id,
            "prerequisite_course_id": prerequisite_id
        }
    )

    response = client.get("/prerequisites/")

    assert response.status_code == 200
    assert len(response.json()) == 1


# Test 3: Get prerequisites by course ID

def test_get_prerequisites_by_course(client):
    course_id = create_test_course(client, "PRE105")
    prerequisite_id = create_test_course(client, "PRE106")

    client.post(
        "/prerequisites/",
        json={
            "course_id": course_id,
            "prerequisite_course_id": prerequisite_id
        }
    )

    response = client.get(f"/prerequisites/{course_id}")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["prerequisite_course_id"] == prerequisite_id


# Test 4: Prevent duplicate prerequisite

def test_duplicate_prerequisite(client):
    course_id = create_test_course(client, "PRE107")
    prerequisite_id = create_test_course(client, "PRE108")

    data = {
        "course_id": course_id,
        "prerequisite_course_id": prerequisite_id
    }

    first_response = client.post(
        "/prerequisites/",
        json=data
    )

    assert first_response.status_code == 201

    second_response = client.post(
        "/prerequisites/",
        json=data
    )

    assert second_response.status_code == 409


# Test 5: Prevent course from being its own prerequisite

def test_course_cannot_be_its_own_prerequisite(client):
    course_id = create_test_course(client, "PRE109")

    response = client.post(
        "/prerequisites/",
        json={
            "course_id": course_id,
            "prerequisite_course_id": course_id
        }
    )

    assert response.status_code == 400


# Test 6: Reject nonexistent course

def test_prerequisite_with_nonexistent_course(client):
    prerequisite_id = create_test_course(client, "PRE110")

    response = client.post(
        "/prerequisites/",
        json={
            "course_id": 999,
            "prerequisite_course_id": prerequisite_id
        }
    )

    assert response.status_code == 404

def test_student_cannot_create_prerequisite(client):
    client.post("/users/register", json={
        "full_name": "Student",
        "email": "prereqstudent@test.com",
        "password": "12345678"
    })

    login = client.post("/users/login", json={
        "email": "prereqstudent@test.com",
        "password": "12345678"
    })

    client.headers.update({
        "Authorization": f"Bearer {login.json()['access_token']}"
    })

    response = client.post("/prerequisites/", json={
        "course_id": 1,
        "prerequisite_course_id": 2
    })

    assert response.status_code == 403


def test_create_prerequisite_without_token(client):
    client.headers.pop("Authorization", None)

    response = client.post("/prerequisites/", json={
        "course_id": 1,
        "prerequisite_course_id": 2
    })

    assert response.status_code == 401
