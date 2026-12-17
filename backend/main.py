"""
API du PaaS (FastAPI).

Lancer en dev :  uvicorn main:app --reload --port 8000
Documentation :  http://localhost:8000/docs
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

import deployer
from apps import router as apps_router
from auth import router as auth_router
from config import CORS_ORIGINS
from database import Base, engine
from webhooks import router as webhooks_router


# Colonnes ajoutees apres la creation des tables (J8) : create_all ne modifie pas une table existante
MIGRATIONS = [
    "ALTER TABLE apps ADD COLUMN IF NOT EXISTS branch VARCHAR(100) NOT NULL DEFAULT 'main'",
    "ALTER TABLE apps ADD COLUMN IF NOT EXISTS auto_deploy BOOLEAN NOT NULL DEFAULT false",
    "ALTER TABLE apps ADD COLUMN IF NOT EXISTS webhook_secret VARCHAR(64)",
    # Un secret aleatoire pour les apps creees avant J8
    "UPDATE apps SET webhook_secret = replace(gen_random_uuid()::text, '-', '') WHERE webhook_secret IS NULL",
    "ALTER TABLE deployments ADD COLUMN IF NOT EXISTS trigger VARCHAR(20) NOT NULL DEFAULT 'manual'",
    'ALTER TABLE deployments ADD COLUMN IF NOT EXISTS "commit" VARCHAR(200)',
    # Add-on base de donnees par application
    "ALTER TABLE apps ADD COLUMN IF NOT EXISTS db_password VARCHAR(64)",
    "ALTER TABLE apps ADD COLUMN IF NOT EXISTS db_engine VARCHAR(20)",
    "ALTER TABLE apps ADD COLUMN IF NOT EXISTS db_status VARCHAR(20)",
    "ALTER TABLE apps ADD COLUMN IF NOT EXISTS db_error VARCHAR(400)",
    # Bases creees avant le choix du moteur : PostgreSQL
    "UPDATE apps SET db_engine = 'postgres', db_status = 'ready' WHERE db_password IS NOT NULL AND db_engine IS NULL",
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)  # cree les tables si elles n'existent pas
    with engine.begin() as conn:
        for sql in MIGRATIONS:
            conn.execute(text(sql))
    yield


app = FastAPI(
    title="Mini-PaaS API",
    description="Plateforme de deploiement d'applications conteneurisees a partir de depots Git.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(deployer.DeployError)
async def deploy_error_handler(_: Request, exc: deployer.DeployError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


app.include_router(auth_router)
app.include_router(apps_router)
app.include_router(webhooks_router)


@app.get("/health", tags=["Systeme"])
def health():
    return {"status": "ok", "docker": deployer.client.ping()}
