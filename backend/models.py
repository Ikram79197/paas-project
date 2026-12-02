"""Tables de la base de donnees : users, apps, deployments."""

from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    apps: Mapped[list["App"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class App(Base):
    __tablename__ = "apps"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Le nom devient le sous-domaine : unique sur toute la plateforme
    name: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    repo_url: Mapped[str] = mapped_column(String(500))
    env: Mapped[dict] = mapped_column(JSON, default=dict)
    instances: Mapped[int] = mapped_column(Integer, default=1)
    # created | building | running | stopped | failed
    status: Mapped[str] = mapped_column(String(20), default="created")
    language: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    owner: Mapped[User] = relationship(back_populates="apps")
    deployments: Mapped[list["Deployment"]] = relationship(
        back_populates="app", cascade="all, delete-orphan", order_by="Deployment.id.desc()"
    )


class Deployment(Base):
    """Historique : une ligne par clic sur "Deployer"."""

    __tablename__ = "deployments"

    id: Mapped[int] = mapped_column(primary_key=True)
    app_id: Mapped[int] = mapped_column(ForeignKey("apps.id"))
    # building | success | failed
    status: Mapped[str] = mapped_column(String(20), default="building")
    logs: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    app: Mapped[App] = relationship(back_populates="deployments")
