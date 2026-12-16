
import os
import time
from pathlib import Path
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
from google import genai
from google.genai import types
from sqlalchemy.orm import Session

from models import Task


# Load API key from backend/.env
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


# Gemini configuration
GEMINI_MODEL = "gemini-3.8-flash"


# =========================================================
# DATABASE TOOLS
# =========================================================

def tool_get_tasks(
        db: Session,
        user_id: int,
        completed: Optional[bool] = None,
        search: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Retrieve the current user's tasks.

    Args:
        completed: True for completed tasks, False for pending tasks,
                   or None for all tasks.
        search: Optional keyword to search in task titles.
    """

    query = db.query(Task).filter(Task.user_id == user_id)

    if completed is not None:
        query = query.filter(Task.is_completed == completed)

    if search:
        query = query.filter(Task.title.ilike(f"%{search}%"))

    tasks = query.order_by(Task.created_at.desc()).all()

    return [
        {
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "priority": t.priority,
            "category": t.category,
            "is_completed": t.is_completed
        }
        for t in tasks
    ]


def tool_create_task(
        db: Session,
        user_id: int,
        title: str,
        description: str = "",
        priority: str = "Medium",
        category: str = "Personal"
) -> Dict[str, Any]:
    """Create a new task for the current user.

    Args:
        title: The task title.
        description: Optional task description.
        priority: Low, Medium, or High.
        category: Task category.
    """

    title = title.strip()

    if not title:
        return {"error": "Task title cannot be empty."}

    if priority not in ["Low", "Medium", "High"]:
        priority = "Medium"

    task = Task(
        title=title,
        description=description,
        priority=priority,
        category=category,
        is_completed=False,
        created_at=int(time.time() * 1000),
        user_id=user_id
    )

    db.add(task)
    db.commit()
    db.refresh(task)

    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "priority": task.priority,
        "category": task.category,
        "is_completed": task.is_completed
    }


def tool_update_task(
        db: Session,
        user_id: int,
        task_id: int,
        is_completed: Optional[bool] = None,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[str] = None,
        category: str | None = None
) -> dict[str, Any] | None:
    """Update a task belonging to the current user.

    Args:
        task_id: ID of the task to update.
        is_completed: Set True to complete or False to reopen.
        title: New task title, if changing it.
        description: New description, if changing it.
        priority: New priority: Low, Medium, or High.
        category: New category, if changing it.
    """

    task = (
        db.query(Task)
        .filter(
            Task.id == task_id,
            Task.user_id == user_id
        )
        .first()
    )

    if not task:
        return None

    if is_completed is not None:
        task.is_completed = is_completed

    if title is not None:
        task.title = title

    if description is not None:
        task.description = description

    if priority is not None and priority in ["Low", "Medium", "High"]:
        task.priority = priority

    if category is not None:
        task.category = category

    db.commit()
    db.refresh(task)

    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "priority": task.priority,
        "category": task.category,
        "is_completed": task.is_completed
    }


def tool_delete_task(
        db: Session,
        user_id: int,
        task_id: int
) -> Dict[str, Any]:
    """Delete a task belonging to the current user.

    Args:
        task_id: ID of the task to delete.
    """

    task = (
        db.query(Task)
        .filter(
            Task.id == task_id,
            Task.user_id == user_id
        )
        .first()
    )

    if not task:
        return {
            "success": False,
            "message": "Task not found."
        }

    db.delete(task)
    db.commit()

    return {
        "success": True,
        "task_id": task_id,
        "message": "Task deleted successfully."
    }


# =========================================================
# GEMINI TASK AGENT
# =========================================================

class TaskAgent:

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is missing. Check backend/.env"
            )

        self.client = genai.Client(api_key=api_key)
        self.model = GEMINI_MODEL

    def process_message(
            self,
            message: str,
            user_id: int,
            db: Session
    ) -> Dict[str, Any]:

        tools_used = []

        # -------------------------------------------------
        # Tool wrappers
        # The model sees only the arguments it needs.
        # db and user_id remain controlled by our backend.
        # -------------------------------------------------

        def get_tasks(
                completed: Optional[bool] = None,
                search: Optional[str] = None
        ) -> Dict[str, Any]:
            """Get the current user's tasks.

            Args:
                completed: True for completed, False for pending,
                           or None for all tasks.
                search: Optional keyword in task title.
            """

            tools_used.append("get_tasks")

            tasks = tool_get_tasks(
                db=db,
                user_id=user_id,
                completed=completed,
                search=search
            )

            return {"tasks": tasks}

        def create_task(
                title: str,
                description: str = "",
                priority: str = "Medium",
                category: str = "Personal"
        ) -> Dict[str, Any]:
            """Create a task for the current user.

            Args:
                title: Task title.
                description: Task description.
                priority: Low, Medium, or High.
                category: Task category.
            """

            tools_used.append("create_task")

            return tool_create_task(
                db=db,
                user_id=user_id,
                title=title,
                description=description,
                priority=priority,
                category=category
            )

        def update_task(
                task_id: int,
                is_completed: Optional[bool] = None,
                title: Optional[str] = None,
                description: Optional[str] = None,
                priority: Optional[str] = None,
                category: Optional[str] = None
        ) -> Dict[str, Any]:
            """Update a task belonging to the current user.

            Args:
                task_id: ID of the task.
                is_completed: True to complete, False to reopen.
                title: New title, if needed.
                description: New description, if needed.
                priority: Low, Medium, or High.
                category: New category, if needed.
            """

            tools_used.append("update_task")

            result = tool_update_task(
                db=db,
                user_id=user_id,
                task_id=task_id,
                is_completed=is_completed,
                title=title,
                description=description,
                priority=priority,
                category=category
            )

            if result is None:
                return {
                    "success": False,
                    "message": "Task not found for this user."
                }

            return {
                "success": True,
                "task": result
            }

        def delete_task(task_id: int) -> Dict[str, Any]:
            """Delete a task belonging to the current user.

            Args:
                task_id: ID of the task to delete.
            """

            tools_used.append("delete_task")

            return tool_delete_task(
                db=db,
                user_id=user_id,
                task_id=task_id
            )

        # -------------------------------------------------
        # System instructions
        # -------------------------------------------------

        system_instruction = """
You are a helpful AI task management assistant.

You understand Arabic and English.

Your job is to help the authenticated user manage their tasks.

You have these tools:
- get_tasks
- create_task
- update_task
- delete_task

Rules:

1. Understand the user's intent in Arabic or English.
2. Use the appropriate tool whenever the user requests a task operation.
3. Never claim that a task was created, updated, completed,
   or deleted unless the corresponding tool confirms success.
4. If the user asks to show tasks, call get_tasks.
5. If the user asks to add a task, call create_task.
6. If the user asks to complete or edit a task, call update_task.
7. If the user asks to delete a task, call delete_task.
8. If the task ID is missing for an update or delete operation,
   ask the user for clarification.
   If the user refers to a task by title instead of ID,
   call get_tasks with the title as search first.
   Then use the returned task ID to update or delete it.
   Do not ask for the ID if the task can be found by title.
9. If the title of a new task is missing, ask for it.
10. Never access or modify another user's tasks.
11. The backend provides only the authenticated user's tools.
12. Respond naturally in the same language used by the user.
13. If a tool reports that a task was not found, explain that.
14. Do not invent task information.
15. For normal greetings or general questions, answer without
    calling a task tool.
"""

        # -------------------------------------------------
        # Call Gemini with Python tools
        # -------------------------------------------------

        try:

            response = self.client.models.generate_content(
                model=self.model,
                contents=message,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    tools=[
                        get_tasks,
                        create_task,
                        update_task,
                        delete_task
                    ]
                )
            )

            final_response = response.text

            if not final_response:
                final_response = (
                    "تم تنفيذ الطلب، لكن لم أتمكن من إنشاء رد نصي."
                )

            return {
                "response": final_response,
                "tools_used": list(dict.fromkeys(tools_used))
            }

        except Exception as e:

            print("Gemini Agent Error:", str(e))

            return {
                "response": (
                    "حصلت مشكلة أثناء التواصل مع المساعد الذكي. "
                    "حاولي مرة تانية."
                ),
                "tools_used": list(dict.fromkeys(tools_used))
            }
