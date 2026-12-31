import re
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field


def strong(value: str) -> str:
    if not all(re.search(p, value) for p in (r"[a-z]", r"[A-Z]", r"\d", r"[^\w\s]")):
        raise ValueError("Use upper and lower case letters, a digit and a symbol")
    return value


Password = Annotated[str, Field(min_length=12, max_length=128), AfterValidator(strong)]
Email = Annotated[EmailStr, AfterValidator(str.lower)]


class Login(BaseModel):
    email: Email
    password: str = Field(max_length=128)


class Forgot(BaseModel):
    email: Email


class Reset(BaseModel):
    token: str = Field(max_length=200)
    password: Password


class ChangePassword(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: Password


class UserCreate(BaseModel):
    email: Email
    full_name: str = Field(min_length=2, max_length=150)
    role: Literal["SuperAdmin", "HR", "Manager", "Employee"]


class UserStatus(BaseModel):
    is_active: bool


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: str
    full_name: str
    is_active: bool
    role_names: list[str]
    created_at: datetime


class Me(UserOut):
    permission_names: list[str]


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    actor_id: UUID | None
    action: str
    resource_type: str
    resource_id: UUID | None
    meta: dict
    created_at: datetime
