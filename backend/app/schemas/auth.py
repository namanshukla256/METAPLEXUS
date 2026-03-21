from datetime import datetime

from pydantic import EmailStr, Field, model_validator

from app.schemas.common import ApiModel


class RegisterRequest(ApiModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    organization: str = Field(min_length=1, max_length=255)
    phone: str = Field(min_length=6, max_length=32)
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class LoginRequest(ApiModel):
    email: EmailStr
    password: str


class RefreshRequest(ApiModel):
    refresh_token: str


class UserResponse(ApiModel):
    id: int
    name: str
    email: str
    organization: str
    phone: str
    is_active: bool
    created_at: datetime | None = None


class TokenResponse(ApiModel):
    access_token: str
    refresh_token: str
    user: UserResponse
