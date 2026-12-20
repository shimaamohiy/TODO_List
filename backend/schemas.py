
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Optional, Literal


class UserCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    priority: str = Field(default="Medium", pattern="^(Low|Medium|High)$")
    category: str = Field(default="Personal", max_length=100)
    due_date: Optional[int] = None
    # Lets a client upload a task that was already completed while offline.
    is_completed: bool = False


class TaskUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    priority: Optional[Literal["Low", "Medium", "High"]] = None
    category: Optional[str] = Field(default=None, min_length=1, max_length=100)
    due_date: Optional[int] = None
    is_completed: Optional[bool] = None

class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    priority: str
    category: str
    due_date: Optional[int]
    is_completed: bool
    created_at: int


class ChatHistoryItem(BaseModel):
    """One previous chat turn, sent by the client so the agent has memory."""
    role: Literal["user", "agent"]
    text: str = Field(max_length=4000)


class ChatMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[ChatHistoryItem] = Field(default_factory=list, max_length=20)


class ChatMessageResponse(BaseModel):
    response: str
    tools_used: list[str] = Field(default_factory=list)
    # True when the agent asked the user to confirm a destructive action
    needs_confirmation: bool = False

