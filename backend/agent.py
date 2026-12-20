
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
from google import genai
from google.genai import types
from sqlalchemy.orm import Session

from models import Task

logger = logging.getLogger(__name__)

# Load API key from backend/.env
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


# Gemini configuration
# Override with GEMINI_MODEL in backend/.env if your model name differs.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

PRIORITIES = ["Low", "Medium", "High"]
# The categories both client apps can display and filter by.
CATEGORIES = ["Personal", "Work", "Study", "Health", "Other"]

# How many previous turns are sent to the model (keeps requests small).
MAX_HISTORY_TURNS = 10


def build_contents(message: str, history: Optional[List[Any]] = None) -> List[types.Content]:
    """Convert the client's chat history + new message into Gemini contents.

    history items need `.role` ("user" or "agent") and `.text`.
    Gemini calls the assistant role "model".
    """
    contents: List[types.Content] = []

    recent = list((history or [])[-MAX_HISTORY_TURNS:])
    # Gemini expects the conversation to start with a user turn.
    while recent and recent[0].role != "user":
        recent.pop(0)

    for item in recent:
        role = "user" if item.role == "user" else "model"
        contents.append(
            types.Content(role=role, parts=[types.Part(text=item.text)])
        )

    contents.append(
        types.Content(role="user", parts=[types.Part(text=message)])
    )
    return contents


# =========================================================
# DATABASE TOOLS
# =========================================================

def parse_due_date(value: str) -> int:
    """Convert an ISO date/time from the model to epoch milliseconds.

    shortcut: uses the server's time zone, send the client's time zone with the
    chat request if users and server can be in different zones.
    """
    return int(datetime.fromisoformat(value.strip()).timestamp() * 1000)


def task_to_dict(task: Task) -> Dict[str, Any]:
    due = task.due_date
    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "priority": task.priority,
        "category": task.category,
        "due_date": (
            None if due is None
            else datetime.fromtimestamp(due / 1000).isoformat(timespec="minutes")
        ),
        "is_completed": task.is_completed
    }


INVALID_DUE_DATE = {
    "error": "Invalid due_date. Use YYYY-MM-DD or YYYY-MM-DDTHH:MM."
}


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

    return [task_to_dict(t) for t in tasks]


def tool_create_task(
        db: Session,
        user_id: int,
        title: str,
        description: str = "",
        priority: str = "Medium",
        category: str = "Personal",
        due_date: Optional[str] = None
) -> Dict[str, Any]:
    """Create a new task for the current user.

    Args:
        title: The task title.
        description: Optional task description.
        priority: Low, Medium, or High.
        category: One of CATEGORIES; anything else becomes Other.
        due_date: Optional ISO date or date-time.
    """

    title = title.strip()

    if not title:
        return {"error": "Task title cannot be empty."}

    if priority not in PRIORITIES:
        priority = "Medium"

    if category not in CATEGORIES:
        category = "Other"

    try:
        due_millis = parse_due_date(due_date) if due_date else None
    except (ValueError, OverflowError, OSError):
        return INVALID_DUE_DATE

    task = Task(
        title=title,
        description=description,
        priority=priority,
        category=category,
        due_date=due_millis,
        is_completed=False,
        created_at=int(time.time() * 1000),
        user_id=user_id
    )

    db.add(task)
    db.commit()
    db.refresh(task)

    return task_to_dict(task)


def tool_update_task(
        db: Session,
        user_id: int,
        task_id: int,
        is_completed: Optional[bool] = None,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[str] = None,
        category: str | None = None,
        due_date: Optional[str] = None
) -> dict[str, Any] | None:
    """Update a task belonging to the current user.

    Args:
        task_id: ID of the task to update.
        is_completed: Set True to complete or False to reopen.
        title: New task title, if changing it.
        description: New description, if changing it.
        priority: New priority: Low, Medium, or High.
        category: New category, if changing it.
        due_date: New ISO date or date-time; an empty string removes it.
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

    # Validate everything before changing the task.
    if title is not None and not title.strip():
        return {"error": "Task title cannot be empty."}

    try:
        due_millis = parse_due_date(due_date) if due_date else None
    except (ValueError, OverflowError, OSError):
        return INVALID_DUE_DATE

    if is_completed is not None:
        task.is_completed = is_completed

    if title is not None:
        task.title = title.strip()

    if description is not None:
        task.description = description

    if priority in PRIORITIES:
        task.priority = priority

    if category is not None:
        task.category = category if category in CATEGORIES else "Other"

    if due_date is not None:
        task.due_date = due_millis

    db.commit()
    db.refresh(task)

    return task_to_dict(task)


def tool_delete_task(
        db: Session,
        user_id: int,
        task_id: int,
        confirmed: bool = False
) -> Dict[str, Any]:
    """Delete a task belonging to the current user.

    Deleting is destructive, so nothing is deleted unless confirmed=True.
    The first call only returns the task and asks for confirmation.

    Args:
        task_id: ID of the task to delete.
        confirmed: True only after the user explicitly confirmed.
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

    if not confirmed:
        return {
            "success": False,
            "needs_confirmation": True,
            "task": {"id": task.id, "title": task.title},
            "message": (
                "Deletion NOT done yet. Ask the user to confirm "
                "deleting this task."
            )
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
        # user_id -> task IDs the user was asked to confirm deleting.
        # shortcut: in memory, move to the database if you run several workers.
        self.pending_deletes: Dict[int, set] = {}

    def process_message(
            self,
            message: str,
            user_id: int,
            db: Session,
            history: Optional[List[Any]] = None
    ) -> Dict[str, Any]:

        tools_used = []
        # A confirmation is only valid in the message right after the question.
        confirmable = self.pending_deletes.pop(user_id, set())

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
                category: str = "Personal",
                due_date: Optional[str] = None
        ) -> Dict[str, Any]:
            """Create a task for the current user.

            Args:
                title: Task title.
                description: Task description.
                priority: Low, Medium, or High.
                category: Personal, Work, Study, Health, or Other.
                due_date: YYYY-MM-DD or YYYY-MM-DDTHH:MM, if the user gave one.
            """

            tools_used.append("create_task")

            return tool_create_task(
                db=db,
                user_id=user_id,
                title=title,
                description=description,
                priority=priority,
                category=category,
                due_date=due_date
            )

        def update_task(
                task_id: int,
                is_completed: Optional[bool] = None,
                title: Optional[str] = None,
                description: Optional[str] = None,
                priority: Optional[str] = None,
                category: Optional[str] = None,
                due_date: Optional[str] = None
        ) -> Dict[str, Any]:
            """Update a task belonging to the current user.

            Args:
                task_id: ID of the task.
                is_completed: True to complete, False to reopen.
                title: New title, if needed.
                description: New description, if needed.
                priority: Low, Medium, or High.
                category: Personal, Work, Study, Health, or Other.
                due_date: New YYYY-MM-DD or YYYY-MM-DDTHH:MM; an empty
                          string removes the due date.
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
                category=category,
                due_date=due_date
            )

            if result is None:
                return {
                    "success": False,
                    "message": "Task not found for this user."
                }

            if "error" in result:
                return {"success": False, "message": result["error"]}

            return {
                "success": True,
                "task": result
            }

        def delete_task(
                task_id: int,
                confirmed: bool = False
        ) -> Dict[str, Any]:
            """Delete a task belonging to the current user.

            Args:
                task_id: ID of the task to delete.
                confirmed: Set True ONLY if the user's latest message
                           explicitly confirmed deleting this task.
                           Otherwise leave False to ask for confirmation.
            """

            tools_used.append("delete_task")

            result = tool_delete_task(
                db=db,
                user_id=user_id,
                task_id=task_id,
                # Enforced here: the model alone cannot skip the question.
                confirmed=confirmed and task_id in confirmable
            )

            if result.get("needs_confirmation"):
                self.pending_deletes.setdefault(user_id, set()).add(task_id)

            return result

        # -------------------------------------------------
        # System instructions
        # -------------------------------------------------

        now = datetime.now()
        system_instruction = f"""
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
16. Deleting is destructive. First call delete_task with confirmed=false,
    tell the user which task will be deleted and ask them to confirm.
    Call delete_task with confirmed=true ONLY after the user clearly
    confirms (for example "نعم" or "yes") in their latest message.
17. Use the previous conversation turns to resolve references such as
    "it", "that task", "هي" or "المهمة دي".
18. The current date and time is {now:%A %Y-%m-%d %H:%M}. Convert relative
    dates such as "tomorrow" or "بكرة" to an ISO due_date yourself.
"""

        # -------------------------------------------------
        # Call Gemini with Python tools
        # -------------------------------------------------

        try:

            response = self.client.models.generate_content(
                model=self.model,
                contents=build_contents(message, history),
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
                    "Done, but I could not write a reply."
                )

            return {
                "response": final_response,
                "tools_used": list(dict.fromkeys(tools_used)),
                "needs_confirmation": user_id in self.pending_deletes
            }

        except Exception:

            logger.exception("Gemini agent request failed")
            # The user never saw the confirmation question.
            self.pending_deletes.pop(user_id, None)

            return {
                "response": (
                    "Something went wrong while contacting the AI assistant. "
                    "Please try again."
                ),
                "tools_used": list(dict.fromkeys(tools_used)),
                "needs_confirmation": False
            }
