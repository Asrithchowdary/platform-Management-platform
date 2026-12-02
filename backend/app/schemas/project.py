from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import UserOut


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150, examples=["Website redesign"])
    description: str | None = Field(default=None, max_length=5000)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=5000)


class ProjectMemberOut(BaseModel):
    user: UserOut
    joined_at: datetime


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str | None
    owner: UserOut
    member_count: int
    total_tasks: int
    completed_tasks: int
    created_at: datetime
    updated_at: datetime


class ProjectDetail(ProjectOut):
    members: list[ProjectMemberOut]


class ProjectListResponse(BaseModel):
    items: list[ProjectOut]


class ProjectMemberListResponse(BaseModel):
    items: list[ProjectMemberOut]


class AddMemberRequest(BaseModel):
    email: EmailStr
