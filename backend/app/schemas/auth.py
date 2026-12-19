"""Pydantic schemas for authentication and user profile management."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    target_role: Optional[str] = Field(default="Software / AI Engineer", max_length=120)
    experience_level: Literal["beginner", "intermediate", "advanced"] = "beginner"


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class UserProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    target_role: Optional[str] = Field(default=None, max_length=120)
    experience_level: Optional[Literal["beginner", "intermediate", "advanced"]] = None
    preferred_languages: Optional[List[str]] = None
    target_skills: Optional[List[str]] = None
    bio: Optional[str] = Field(default=None, max_length=1000)
    theme_preference: Optional[Literal["dark", "light"]] = None


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=6, max_length=128)


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    role: str
    target_role: Optional[str] = None
    experience_level: str
    preferred_languages: List[str] = Field(default_factory=list)
    target_skills: List[str] = Field(default_factory=list)
    bio: Optional[str] = None
    theme_preference: str
    created_at: datetime
    updated_at: datetime


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic

