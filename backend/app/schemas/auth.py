from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

# bcrypt giới hạn 72 BYTE (không phải ký tự): tiếng Việt 1 ký tự = 2-3 byte
MAX_PASSWORD_BYTES = 72


def _check_password_bytes(value: str) -> str:
    if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError(
            f"Mật khẩu không được vượt quá {MAX_PASSWORD_BYTES} byte "
            "(ký tự có dấu chiếm nhiều byte hơn)"
        )

    return value


class RegisterRequest(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    confirm_password: str = Field(min_length=8, max_length=72)

    @field_validator("username")
    @classmethod
    def strip_username(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Tên người dùng không được để trống")

        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("password", "confirm_password")
    @classmethod
    def check_password_length(cls, value: str) -> str:
        return _check_password_bytes(value)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Mật khẩu xác nhận không khớp")
        return self


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("password")
    @classmethod
    def check_password_length(cls, value: str) -> str:
        return _check_password_bytes(value)


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("old_password", "new_password")
    @classmethod
    def check_password_length(cls, value: str) -> str:
        return _check_password_bytes(value)


class UpdateProfileRequest(BaseModel):
    username: str = Field(min_length=2, max_length=50)


class UserResponse(BaseModel):
    user_id: str
    username: str
    email: str
    role: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UpdateUserStatusRequest(BaseModel):
    status: str = Field(pattern="^(active|locked)$")


class UpdateUserRoleRequest(BaseModel):
    role: str = Field(pattern="^(user|admin)$")
