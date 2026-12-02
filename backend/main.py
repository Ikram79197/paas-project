"""
API du PaaS (FastAPI).

Lancer en dev :  uvicorn main:app --reload --port 8000
Documentation :  http://localhost:8000/docs
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import deployer
from apps import router as apps_router
from auth import router as auth_router
from config import CORS_ORIGINS
from database import Base, engine


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)  # cree les tables si elles n'existent pas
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


@app.get("/health", tags=["Systeme"])
def health():
    return {"status": "ok", "docker": deployer.client.ping()}
