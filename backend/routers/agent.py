from fastapi import APIRouter, Depends, status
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

agent_instance = TaskAgent()


@router.post("/chat", response_model=ChatMessageResponse)
def chat_with_agent(
    request: ChatMessageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    result = agent_instance.process_message(
        message=request.message,
        user_id=current_user.id,
        db=db
    )
    return ChatMessageResponse(
        response=result["response"],
        tools_used=result["tools_used"]
    )
