from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User
from schemas import ChatMessageRequest, ChatMessageResponse
from security import get_current_user
from agent import TaskAgent

router = APIRouter(
    prefix="/agent",
    tags=["AI Agent"],
    dependencies=[Depends(get_current_user)]
)

_agent_instance = None


def get_agent() -> TaskAgent:
    """Create the agent on first use (not at import time).

    This lets the server start and the tests run without a Gemini key,
    and lets tests replace the agent with app.dependency_overrides.
    """
    global _agent_instance
    if _agent_instance is None:
        try:
            _agent_instance = TaskAgent()
        except RuntimeError as exc:
            raise HTTPException(
                status_code=503,
                detail="AI Agent is not configured. Add GEMINI_API_KEY to backend/.env."
            ) from exc
    return _agent_instance


@router.post("/chat", response_model=ChatMessageResponse)
def chat_with_agent(
    request: ChatMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    agent: TaskAgent = Depends(get_agent)
):
    result = agent.process_message(
        message=request.message,
        user_id=current_user.id,
        db=db,
        history=request.history
    )
    return ChatMessageResponse(
        response=result["response"],
        tools_used=result["tools_used"],
        needs_confirmation=result.get("needs_confirmation", False)
    )
