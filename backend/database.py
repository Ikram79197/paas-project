"""Connexion a PostgreSQL avec SQLAlchemy."""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config import DATABASE_URL

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """Dependance FastAPI : une session de base de donnees par requete."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
