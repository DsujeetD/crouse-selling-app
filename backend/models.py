from typing import Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class UserPublic(BaseModel):
    user_id: str
    email: EmailStr
    name: str
    picture: Optional[str] = None
    auth_provider: str = "email"


class RegisterInput(BaseModel):
    email: EmailStr
    name: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=8, max_length=128)


class LoginInput(BaseModel):
    email: EmailStr
    password: str


class GoogleSessionInput(BaseModel):
    session_id: str


class ProjectCreate(BaseModel):
    prompt: str = Field(min_length=3, max_length=4000)
    project_type: str = "fullstack"


class GenerateInput(BaseModel):
    prompt: str = Field(min_length=3, max_length=8000)


class ChatMessage(BaseModel):
    message_id: str
    role: str
    content: str
    created_at: str


class Project(BaseModel):
    project_id: str
    user_id: str
    name: str
    description: str
    initial_prompt: str
    project_type: str
    status: str
    files: Dict[str, str] = {}
    preview_html: str = ""
    published_slug: Optional[str] = None
    created_at: str
    updated_at: str
    messages: List[ChatMessage] = []


class PublicProject(BaseModel):
    name: str
    description: str
    preview_html: str
    published_slug: str
    updated_at: str