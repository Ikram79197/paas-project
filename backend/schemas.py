"""Formats des donnees envoyees et recues par l'API (validation Pydantic)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

APP_NAME_PATTERN = r"^[a-z0-9]([a-z0-9-]{0,30}[a-z0-9])?$"


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AppCreate(BaseModel):
    name: str = Field(pattern=APP_NAME_PATTERN, description="Devient le sous-domaine")
    repo_url: str = Field(min_length=5, max_length=500)
    env: dict[str, str] = {}
    instances: int = Field(default=1, ge=1)


class AppUpdate(BaseModel):
    repo_url: str | None = Field(default=None, min_length=5, max_length=500)
    env: dict[str, str] | None = None


class ScaleIn(BaseModel):
    instances: int = Field(ge=1)


class AppOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    repo_url: str
    env: dict[str, str]
    instances: int
    status: str
    language: str | None
    url: str = ""  # calcule a partir du nom (sous-domaine)
    created_at: datetime
    updated_at: datetime


class DeploymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str
    logs: str
    started_at: datetime
    finished_at: datetime | None
