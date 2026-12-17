"""Formats des donnees envoyees et recues par l'API (validation Pydantic)."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

APP_NAME_PATTERN = r"^[a-z0-9]([a-z0-9-]{0,30}[a-z0-9])?$"
# Nom de branche Git (ex. main, dev, feature/login) ; ne commence pas par "-"
BRANCH_PATTERN = r"^[A-Za-z0-9_][A-Za-z0-9._/-]{0,99}$"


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
    branch: str = Field(default="main", pattern=BRANCH_PATTERN)
    auto_deploy: bool = False
    env: dict[str, str] = {}
    instances: int = Field(default=1, ge=1)


class AppUpdate(BaseModel):
    repo_url: str | None = Field(default=None, min_length=5, max_length=500)
    branch: str | None = Field(default=None, pattern=BRANCH_PATTERN)
    auto_deploy: bool | None = None
    env: dict[str, str] | None = None


class ScaleIn(BaseModel):
    instances: int = Field(ge=1)


class AppOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    repo_url: str
    branch: str
    auto_deploy: bool
    # A coller dans GitHub : Settings > Webhooks (visible seulement par le proprietaire)
    webhook_path: str = ""
    webhook_secret: str
    env: dict[str, str]
    instances: int
    status: str
    language: str | None
    url: str = ""  # calcule a partir du nom (sous-domaine)
    # Add-on base de donnees (None si l'app n'en a pas) : visible seulement par le proprietaire
    database: "DatabaseOut | None" = None
    created_at: datetime
    updated_at: datetime


class DatabaseIn(BaseModel):
    engine: str = Field(default="postgres", pattern=r"^(postgres|mysql|sqlserver)$")


class DatabaseOut(BaseModel):
    engine: str
    engine_label: str
    status: str  # creating | ready | failed
    error: str | None = None
    name: str
    user: str
    host: str
    port: int
    password: str
    url: str  # = variable DATABASE_URL injectee dans l'application
    jdbc_url: str  # = SPRING_DATASOURCE_URL (Java)


AppOut.model_rebuild()


class DeploymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str
    trigger: str
    commit: str | None
    logs: str
    started_at: datetime
    finished_at: datetime | None
