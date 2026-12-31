from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from src.models.enums import UserRole
from src.schemas.auth import UserPublic


class UserUpdate(BaseModel):
    """Fields a user may update directly; email has a separate OTP flow."""

    model_config = ConfigDict(extra="forbid")

    username: str | None = Field(
        default=None, min_length=3, max_length=100, pattern=r"^[^@\s]+$"
    )
    phone: str | None = Field(default=None, pattern=r"^[0-9]{11}$")

    @field_validator("username", mode="before")
    @classmethod
    def username_not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("Username cannot be null.")
        return value


class EmailChangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_email: EmailStr = Field(max_length=255)


class EmailChangeConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(pattern=r"^\d{6}$")


class AdminUserUpdate(BaseModel):
    """Admin may edit basic account fields, but cannot bypass email OTP."""

    model_config = ConfigDict(extra="forbid")

    username: str | None = Field(
        default=None, min_length=3, max_length=100, pattern=r"^[^@\s]+$"
    )
    phone: str | None = Field(default=None, pattern=r"^[0-9]{11}$")

    @field_validator("username", mode="before")
    @classmethod
    def username_not_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("Username cannot be null.")
        return value


class AdminUser(UserPublic):
    role: UserRole
    is_active: bool


class Pagination(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


class UserList(BaseModel):
    items: list[AdminUser]
    pagination: Pagination
