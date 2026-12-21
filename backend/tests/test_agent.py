"""Deterministic agent tests: no Gemini key, no internet.

1. Tool functions are tested directly against an in-memory database.
2. The /agent/chat endpoint is tested with a fake agent (dependency override).
"""
from types import SimpleNamespace

import pytest

from agent import (
    MAX_HISTORY_TURNS,
    TaskAgent,
    build_contents,
    tool_create_task,
    tool_delete_task,
    tool_get_tasks,
    tool_update_task,
)
from main import app
from models import User
from routers.agent import get_agent


# ---------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------

@pytest.fixture
def two_users(db_session):
    users = [
        User(full_name="User One", email="one@example.com", hashed_password="x"),
        User(full_name="User Two", email="two@example.com", hashed_password="x"),
    ]
    db_session.add_all(users)
    db_session.commit()
    return users[0].id, users[1].id


class FakeAgent:
    """Stands in for TaskAgent and records how it was called."""

    def __init__(self, result=None):
        self.calls = []
        self.result = result or {
            "response": "تم",
            "tools_used": ["create_task"],
            "needs_confirmation": False,
        }

    def process_message(self, message, user_id, db, history=None):
        self.calls.append(
            {"message": message, "user_id": user_id, "history": history}
        )
        return self.result


@pytest.fixture
def fake_agent():
    agent = FakeAgent()
    app.dependency_overrides[get_agent] = lambda: agent
    yield agent
    app.dependency_overrides.pop(get_agent, None)


# ---------------------------------------------------------------
# Tool functions
# ---------------------------------------------------------------

def test_create_task_saves_task(db_session, two_users):
    user_id, _ = two_users

    result = tool_create_task(db_session, user_id, "Study networks", priority="High")

    assert result["title"] == "Study networks"
    assert result["priority"] == "High"
    assert result["is_completed"] is False


def test_create_task_rejects_empty_title(db_session, two_users):
    user_id, _ = two_users

    result = tool_create_task(db_session, user_id, "   ")

    assert "error" in result


def test_create_task_invalid_priority_falls_back_to_medium(db_session, two_users):
    user_id, _ = two_users

    result = tool_create_task(db_session, user_id, "Task", priority="Urgent")

    assert result["priority"] == "Medium"


def test_get_tasks_filters_by_completed_and_search(db_session, two_users):
    user_id, _ = two_users
    done = tool_create_task(db_session, user_id, "Gym")
    tool_create_task(db_session, user_id, "Study")
    tool_update_task(db_session, user_id, done["id"], is_completed=True)

    completed = tool_get_tasks(db_session, user_id, completed=True)
    searched = tool_get_tasks(db_session, user_id, search="stu")

    assert [t["title"] for t in completed] == ["Gym"]
    assert [t["title"] for t in searched] == ["Study"]


def test_update_task_changes_fields(db_session, two_users):
    user_id, _ = two_users
    task = tool_create_task(db_session, user_id, "Old title")

    updated = tool_update_task(
        db_session, user_id, task["id"], title="New title", priority="Low"
    )

    assert updated["title"] == "New title"
    assert updated["priority"] == "Low"


def test_agent_tools_cannot_touch_another_users_tasks(db_session, two_users):
    owner_id, other_id = two_users
    task = tool_create_task(db_session, owner_id, "Private")

    assert tool_update_task(db_session, other_id, task["id"], title="Hacked") is None
    assert tool_delete_task(db_session, other_id, task["id"], confirmed=True)["success"] is False
    assert tool_get_tasks(db_session, other_id) == []


def test_delete_without_confirmation_does_not_delete(db_session, two_users):
    user_id, _ = two_users
    task = tool_create_task(db_session, user_id, "Keep me")

    result = tool_delete_task(db_session, user_id, task["id"])

    assert result["success"] is False
    assert result["needs_confirmation"] is True
    assert result["task"]["title"] == "Keep me"
    assert len(tool_get_tasks(db_session, user_id)) == 1


def test_delete_with_confirmation_deletes(db_session, two_users):
    user_id, _ = two_users
    task = tool_create_task(db_session, user_id, "Delete me")

    result = tool_delete_task(db_session, user_id, task["id"], confirmed=True)

    assert result["success"] is True
    assert tool_get_tasks(db_session, user_id) == []


def test_delete_unknown_task_reports_not_found(db_session, two_users):
    user_id, _ = two_users

    result = tool_delete_task(db_session, user_id, 999, confirmed=True)

    assert result["success"] is False
    assert "needs_confirmation" not in result


def test_due_date_is_saved_changed_and_removed(db_session, two_users):
    user_id, _ = two_users

    task = tool_create_task(db_session, user_id, "Exam", due_date="2030-05-01T09:30")
    assert task["due_date"] == "2030-05-01T09:30"

    moved = tool_update_task(db_session, user_id, task["id"], due_date="2030-05-02")
    assert moved["due_date"] == "2030-05-02T00:00"

    renamed = tool_update_task(db_session, user_id, task["id"], title="Final exam")
    assert renamed["due_date"] == "2030-05-02T00:00"

    cleared = tool_update_task(db_session, user_id, task["id"], due_date="")
    assert cleared["due_date"] is None


def test_invalid_due_date_changes_nothing(db_session, two_users):
    user_id, _ = two_users
    task = tool_create_task(db_session, user_id, "Exam")

    assert "error" in tool_create_task(db_session, user_id, "Bad", due_date="soon")
    assert "error" in tool_update_task(
        db_session, user_id, task["id"], title="Changed", due_date="soon"
    )
    assert [t["title"] for t in tool_get_tasks(db_session, user_id)] == ["Exam"]


def test_unknown_category_becomes_other(db_session, two_users):
    user_id, _ = two_users

    assert tool_create_task(
        db_session, user_id, "Milk", category="Shopping"
    )["category"] == "Other"


def test_update_rejects_empty_title(db_session, two_users):
    user_id, _ = two_users
    task = tool_create_task(db_session, user_id, "Keep")

    assert "error" in tool_update_task(db_session, user_id, task["id"], title="  ")


# ---------------------------------------------------------------
# TaskAgent with a scripted model instead of Gemini
# ---------------------------------------------------------------

class ScriptedModels:
    """Plays the model: each step receives the tools and returns the reply."""

    def __init__(self, *steps):
        self.steps = list(steps)
        self.configs = []

    def generate_content(self, model, contents, config):
        self.configs.append(config)
        tools = {tool.__name__: tool for tool in config.tools}
        return SimpleNamespace(text=self.steps.pop(0)(tools))


def scripted_agent(monkeypatch, *steps):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    agent = TaskAgent()
    agent.client = SimpleNamespace(models=ScriptedModels(*steps))
    return agent


def test_agent_chains_tools_to_complete_a_task_by_title(
        db_session, two_users, monkeypatch
):
    user_id, _ = two_users
    tool_create_task(db_session, user_id, "Gym")

    def complete_gym(tools):
        found = tools["get_tasks"](search="gym")["tasks"][0]
        assert tools["update_task"](found["id"], is_completed=True)["success"]
        return "done"

    agent = scripted_agent(monkeypatch, complete_gym)
    result = agent.process_message("finish gym", user_id, db_session)

    assert result == {
        "response": "done",
        "tools_used": ["get_tasks", "update_task"],
        "needs_confirmation": False,
    }
    assert tool_get_tasks(db_session, user_id)[0]["is_completed"] is True


def test_agent_cannot_delete_before_the_user_was_asked(
        db_session, two_users, monkeypatch
):
    user_id, _ = two_users
    task_id = tool_create_task(db_session, user_id, "Gym")["id"]

    def delete(tools):
        return str(tools["delete_task"](task_id, confirmed=True)["success"])

    agent = scripted_agent(monkeypatch, delete, delete)

    first = agent.process_message("delete gym", user_id, db_session)
    assert first["needs_confirmation"] is True
    assert len(tool_get_tasks(db_session, user_id)) == 1

    second = agent.process_message("yes", user_id, db_session)
    assert second["needs_confirmation"] is False
    assert tool_get_tasks(db_session, user_id) == []


def test_delete_confirmation_expires_after_another_message(
        db_session, two_users, monkeypatch
):
    user_id, _ = two_users
    task_id = tool_create_task(db_session, user_id, "Gym")["id"]

    def delete(tools):
        return str(tools["delete_task"](task_id, confirmed=True)["success"])

    agent = scripted_agent(monkeypatch, delete, lambda tools: "ok, kept", delete)
    for message in ("delete gym", "no", "hello"):
        agent.process_message(message, user_id, db_session)

    assert len(tool_get_tasks(db_session, user_id)) == 1


def test_agent_failure_returns_a_message_and_forgets_confirmation(
        db_session, two_users, monkeypatch
):
    user_id, _ = two_users
    task_id = tool_create_task(db_session, user_id, "Gym")["id"]

    def ask_then_fail(tools):
        tools["delete_task"](task_id)
        raise RuntimeError("quota")

    agent = scripted_agent(monkeypatch, ask_then_fail)
    result = agent.process_message("delete gym", user_id, db_session)

    assert result["response"]
    assert result["needs_confirmation"] is False
    assert agent.pending_deletes == {}


def test_agent_tools_are_valid_gemini_function_declarations(
        db_session, two_users, monkeypatch
):
    """The SDK builds the schema from each tool's signature and docstring."""
    from google.genai import types

    user_id, _ = two_users
    agent = scripted_agent(monkeypatch, lambda tools: "hi")
    client = TaskAgent().client
    agent.process_message("hi", user_id, db_session)

    for tool in agent.client.models.configs[0].tools:
        declaration = types.FunctionDeclaration.from_callable(
            client=client._api_client, callable=tool
        )
        assert declaration.name == tool.__name__


# ---------------------------------------------------------------
# build_contents (conversation memory)
# ---------------------------------------------------------------

def test_build_contents_without_history_is_single_user_turn():
    contents = build_contents("hello")

    assert len(contents) == 1
    assert contents[0].role == "user"
    assert contents[0].parts[0].text == "hello"


def test_build_contents_maps_agent_role_to_model():
    history = [
        SimpleNamespace(role="user", text="add milk"),
        SimpleNamespace(role="agent", text="added"),
    ]

    contents = build_contents("make it high priority", history)

    assert [c.role for c in contents] == ["user", "model", "user"]
    assert contents[-1].parts[0].text == "make it high priority"


def test_build_contents_drops_leading_agent_turns():
    history = [
        SimpleNamespace(role="agent", text="old reply"),
        SimpleNamespace(role="user", text="question"),
    ]

    contents = build_contents("next", history)

    assert [c.role for c in contents] == ["user", "user"]
    assert contents[0].parts[0].text == "question"


def test_build_contents_keeps_only_recent_turns():
    history = [SimpleNamespace(role="user", text=str(i)) for i in range(30)]

    contents = build_contents("now", history)

    assert len(contents) == MAX_HISTORY_TURNS + 1
    assert contents[0].parts[0].text == str(30 - MAX_HISTORY_TURNS)


# ---------------------------------------------------------------
# /agent/chat endpoint
# ---------------------------------------------------------------

def test_chat_requires_authentication(client, fake_agent):
    response = client.post("/agent/chat", json={"message": "hi"})

    assert response.status_code in (401, 403)
    assert fake_agent.calls == []


def test_chat_returns_agent_result(client, auth_headers, fake_agent):
    response = client.post(
        "/agent/chat", headers=auth_headers, json={"message": "add task"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "response": "تم",
        "tools_used": ["create_task"],
        "needs_confirmation": False,
    }


def test_chat_forwards_history_to_agent(client, auth_headers, fake_agent):
    history = [
        {"role": "user", "text": "add milk"},
        {"role": "agent", "text": "added"},
    ]

    response = client.post(
        "/agent/chat",
        headers=auth_headers,
        json={"message": "complete it", "history": history},
    )

    assert response.status_code == 200
    call = fake_agent.calls[0]
    assert call["message"] == "complete it"
    assert [h.role for h in call["history"]] == ["user", "agent"]


def test_chat_exposes_needs_confirmation(client, auth_headers):
    agent = FakeAgent({
        "response": "هل تريد حذف المهمة؟",
        "tools_used": ["delete_task"],
        "needs_confirmation": True,
    })
    app.dependency_overrides[get_agent] = lambda: agent
    try:
        response = client.post(
            "/agent/chat", headers=auth_headers, json={"message": "delete it"}
        )
    finally:
        app.dependency_overrides.pop(get_agent, None)

    assert response.json()["needs_confirmation"] is True


def test_chat_rejects_empty_message(client, auth_headers, fake_agent):
    response = client.post("/agent/chat", headers=auth_headers, json={"message": ""})

    assert response.status_code == 422


def test_chat_rejects_invalid_history_role(client, auth_headers, fake_agent):
    response = client.post(
        "/agent/chat",
        headers=auth_headers,
        json={"message": "hi", "history": [{"role": "robot", "text": "x"}]},
    )

    assert response.status_code == 422
