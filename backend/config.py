"""Configuration de l'API, lue depuis les variables d'environnement (fichier .env a la racine)."""

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

_pg_user = os.environ.get("POSTGRES_USER", "paas")
_pg_password = os.environ.get("POSTGRES_PASSWORD", "paas_dev_password")
_pg_db = os.environ.get("POSTGRES_DB", "paas")
_pg_host = os.environ.get("POSTGRES_HOST", "localhost")

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    f"postgresql+psycopg://{_pg_user}:{_pg_password}@{_pg_host}:5432/{_pg_db}",
)

# Cle de signature des tokens JWT : a changer en production
JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret-a-changer")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.environ.get("JWT_EXPIRE_MINUTES", "1440"))

# Origines autorisees a appeler l'API depuis un navigateur (frontend React)
CORS_ORIGINS = os.environ.get(
    "CORS_ORIGINS", "http://localhost:5173,http://paas.localhost"
).split(",")

MAX_INSTANCES = int(os.environ.get("PAAS_MAX_INSTANCES", "5"))
