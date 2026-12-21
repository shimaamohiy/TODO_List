
def test_create_task(client, auth_headers):
    response = client.post(
        "/tasks",
        headers=auth_headers,
        json={
            "title": "Study Python",
            "description": "Finish FastAPI project",
            "priority": "High",
            "category": "Study",
            "due_date": 1800000000000
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Study Python"
    assert data["priority"] == "High"
    assert data["category"] == "Study"
    assert data["is_completed"] is False
    assert data["id"] is not None


def test_create_task_already_completed(client, auth_headers):
    response = client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Done offline", "is_completed": True}
    )

    assert response.json()["is_completed"] is True


def test_get_all_tasks(client, auth_headers):
    client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Task 1"}
    )

    client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Task 2"}
    )

    response = client.get(
        "/tasks",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_task_by_id(client, auth_headers):
    created = client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Read a book"}
    )

    task_id = created.json()["id"]

    response = client.get(
        f"/tasks/{task_id}",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Read a book"


def test_update_task(client, auth_headers):
    created = client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Old title"}
    )

    task_id = created.json()["id"]

    response = client.patch(
        f"/tasks/{task_id}",
        headers=auth_headers,
        json={
            "title": "New title",
            "is_completed": True
        }
    )

    assert response.status_code == 200
    assert response.json()["title"] == "New title"
    assert response.json()["is_completed"] is True


def test_delete_task(client, auth_headers):
    created = client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Delete me"}
    )

    task_id = created.json()["id"]

    response = client.delete(
        f"/tasks/{task_id}",
        headers=auth_headers
    )

    assert response.status_code == 204

    get_response = client.get(
        f"/tasks/{task_id}",
        headers=auth_headers
    )

    assert get_response.status_code == 404


def test_filter_completed_tasks(client, auth_headers):
    client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Completed task"}
    )

    client.post(
        "/tasks",
        headers=auth_headers,
        json={
            "title": "Pending task",
            "is_completed": False
        }
    )

    created = client.get(
        "/tasks",
        headers=auth_headers
    ).json()

    task_id = created[0]["id"]

    client.patch(
        f"/tasks/{task_id}",
        headers=auth_headers,
        json={"is_completed": True}
    )

    response = client.get(
        "/tasks?completed=true",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert all(task["is_completed"] for task in response.json())


def test_search_tasks(client, auth_headers):
    client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Study Python"}
    )

    client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Buy groceries"}
    )

    response = client.get(
        "/tasks?search=Python",
        headers=auth_headers
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Study Python"


def test_tasks_require_authentication(client):
    response = client.get("/tasks")

    assert response.status_code == 401


def test_user_cannot_access_another_users_task(client, auth_headers):
    created = client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Private task"}
    )

    task_id = created.json()["id"]

    second_user = client.post(
        "/auth/register",
        json={
            "full_name": "Second User",
            "email": "second@example.com",
            "password": "password123"
        }
    )

    assert second_user.status_code == 201

    login = client.post(
        "/auth/login",
        data={
            "username": "second@example.com",
            "password": "password123"
        }
    )

    second_headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    response = client.get(
        f"/tasks/{task_id}",
        headers=second_headers
    )

    assert response.status_code == 404


def test_invalid_priority(client, auth_headers):
    response = client.post(
        "/tasks",
        headers=auth_headers,
        json={
            "title": "Invalid task",
            "priority": "Urgent"
        }
    )

    assert response.status_code == 422

def create_second_user(client):
    client.post(
        "/auth/register",
        json={
            "full_name": "Second User",
            "email": "second@example.com",
            "password": "password123"
        }
    )

    login = client.post(
        "/auth/login",
        data={
            "username": "second@example.com",
            "password": "password123"
        }
    )

    return {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }


def test_user_sees_only_own_tasks(client, auth_headers):
    client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "First user's task"}
    )

    second_headers = create_second_user(client)

    client.post(
        "/tasks",
        headers=second_headers,
        json={"title": "Second user's task"}
    )

    response = client.get("/tasks", headers=auth_headers)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "First user's task"


def test_user_cannot_update_another_users_task(client, auth_headers):
    created = client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Private task"}
    )

    task_id = created.json()["id"]
    second_headers = create_second_user(client)

    response = client.patch(
        f"/tasks/{task_id}",
        headers=second_headers,
        json={"title": "Hacked task"}
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_task(client, auth_headers):
    created = client.post(
        "/tasks",
        headers=auth_headers,
        json={"title": "Private task"}
    )

    task_id = created.json()["id"]
    second_headers = create_second_user(client)

    response = client.delete(
        f"/tasks/{task_id}",
        headers=second_headers
    )

    assert response.status_code == 404


def test_invalid_token(client):
    response = client.get(
        "/tasks",
        headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401


def test_get_nonexistent_task(client, auth_headers):
    response = client.get(
        "/tasks/99999",
        headers=auth_headers
    )

    assert response.status_code == 404


def test_update_nonexistent_task(client, auth_headers):
    response = client.patch(
        "/tasks/99999",
        headers=auth_headers,
        json={"title": "Updated"}
    )

    assert response.status_code == 404


def test_delete_nonexistent_task(client, auth_headers):
    response = client.delete(
        "/tasks/99999",
        headers=auth_headers
    )

    assert response.status_code == 404


def test_update_rejects_invalid_priority(client, auth_headers):
    created = client.post(
        "/tasks", headers=auth_headers, json={"title": "Priority task"}
    )
    response = client.patch(
        f"/tasks/{created.json()['id']}",
        headers=auth_headers,
        json={"priority": "Urgent"}
    )
    assert response.status_code == 422


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
