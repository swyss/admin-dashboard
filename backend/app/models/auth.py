from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import Field

from .base import ApiModel

USERNAME_PATTERN = r"^[a-zA-Z0-9._-]+$"
MIN_PASSWORD_LENGTH = 12


class Role(StrEnum):
    """admin: everything incl. user management; controller: operate devices and edit data; viewer: read only."""

    ADMIN = "admin"
    CONTROLLER = "controller"
    VIEWER = "viewer"


class LoginRequest(ApiModel):
    username: str = Field(min_length=1, max_length=64, pattern=USERNAME_PATTERN)
    password: str = Field(min_length=1, max_length=256)


class User(ApiModel):
    username: str
    display_name: str
    role: Role


# -----------------------------------------------------------------------------
# User management
# -----------------------------------------------------------------------------
class UserAccount(User):
    active: bool
    created_at: datetime
    updated_at: datetime
    last_login_at: datetime | None


class UserCreate(ApiModel):
    username: str = Field(min_length=2, max_length=64, pattern=USERNAME_PATTERN)
    display_name: str = Field(min_length=1, max_length=80)
    role: Role
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=256)
    active: bool = True


class UserUpdate(ApiModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    role: Role | None = None
    active: bool | None = None
    password: str | None = Field(default=None, min_length=MIN_PASSWORD_LENGTH, max_length=256)


class PasswordChange(ApiModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=256)


class Permission(ApiModel):
    key: str
    roles: list[Role]
