"""Live tests: they call the REAL Gemini API (needs GEMINI_API_KEY + internet).

Skipped by default because results are not deterministic and use quota.
Run them with:  RUN_LIVE_AGENT_TESTS=1 python -m pytest tests/test_agent_live.py -v
"""
import os

import pytest

pytestmark = pytest.mark.skipif(
    not os.getenv("RUN_LIVE_AGENT_TESTS"),
    reason="live Gemini tests are opt-in (set RUN_LIVE_AGENT_TESTS=1)"
)

def test_agent_create_task(client, auth_headers):
    title = "شراء العشاء"

    response = client.post(
        "/agent/chat",
        headers=auth_headers,
        json={"message": f"أضف مهمة بعنوان {title}"}
    )

    assert response.status_code == 200

    data = response.json()

    assert "create_task" in data["tools_used"]
    assert title in data["response"]


def test_agent_get_tasks(client, auth_headers):
    title = "المذاكرة"

    # Create task
    create_res = client.post(
        "/agent/chat",
        headers=auth_headers,
        json={"message": f"أضف مهمة بعنوان {title}"}
    )

    assert create_res.status_code == 200

    # List tasks
    response = client.post(
        "/agent/chat",
        headers=auth_headers,
        json={"message": "اعرض مهامي"}
    )

    assert response.status_code == 200

    data = response.json()

    assert "get_tasks" in data["tools_used"]
    assert title in data["response"]


def test_agent_complete_task(client, auth_headers):
    title = "مهمة رياضية للاختبار"

    # Create task
    create_res = client.post(
        "/agent/chat",
        headers=auth_headers,
        json={"message": f"أضف مهمة بعنوان {title}"}
    )

    assert create_res.status_code == 200

    # Complete by title
    response = client.post(
        "/agent/chat",
        headers=auth_headers,
        json={
            "message": f"أكمل المهمة التي اسمها {title}"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "update_task" in data["tools_used"]


def test_agent_delete_task(client, auth_headers):
    title = "مهمة مؤقتة للاختبار"

    # Create task
    create_res = client.post(
        "/agent/chat",
        headers=auth_headers,
        json={"message": f"أضف مهمة بعنوان {title}"}
    )

    assert create_res.status_code == 200

    # Delete by title
    response = client.post(
        "/agent/chat",
        headers=auth_headers,
        json={
            "message": f"احذف المهمة التي اسمها {title}"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "delete_task" in data["tools_used"]


def test_agent_fallback_help(client, auth_headers):
    response = client.post(
        "/agent/chat",
        headers=auth_headers,
        json={"message": "مرحبا"}
    )

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data["response"], str)
    assert len(data["response"]) > 0
    assert data["tools_used"] == []
