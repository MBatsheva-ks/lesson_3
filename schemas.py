from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


# ---------- Users ----------

class UserCreate(BaseModel):
    name: str = Field(..., max_length=100)
    email: EmailStr
    user_name: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=6, max_length=72)
    role: str = Field(default="developer", pattern="^(developer|qa|team_lead)$")
    is_active: bool = True


class UserUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    email: Optional[EmailStr] = None
    user_name: Optional[str] = Field(None, min_length=3, max_length=100)
    password: Optional[str] = Field(None, min_length=6, max_length=72)
    role: Optional[str] = Field(None, pattern="^(developer|qa|team_lead)$")
    is_active: Optional[bool] = None


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    user_name: str
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
# ---------- Projects ----------

class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)
    owner_id: int


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    owner_id: int
    created_at: datetime

    class Config:
        from_attributes = True
# ---------- Tasks ----------

class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)
    status: str = Field(default="todo", pattern="^(todo|in_progress|done)$")
    project_id: int
    assignee_id: Optional[int] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=150)
    description: Optional[str] = Field(None, max_length=1000)
    status: Optional[str] = Field(None, pattern="^(todo|in_progress|done)$")
    assignee_id: Optional[int] = None


class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    status: str
    project_id: int
    assignee_id: Optional[int] = None
    created_at: datetime

class Config:
    from_attributes = True

class LoginRequest(BaseModel):
    user_name: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"