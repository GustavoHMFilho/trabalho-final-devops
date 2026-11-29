"""API HTTP usada para demonstrar a esteira completa de DevOps."""

from __future__ import annotations

import os
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app import __version__

STARTED_AT = time.monotonic()


class EchoRequest(BaseModel):
    """Corpo aceito pelo endpoint de demonstração."""

    message: str = Field(min_length=1, max_length=200)


class AppState:
    """Estado mínimo que permite uma readiness probe verdadeira."""

    ready = False


state = AppState()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    state.ready = True
    yield
    state.ready = False


app = FastAPI(
    title="DevOps Final API",
    description="Microsserviço de demonstração de CI/CD, Kubernetes e Nomad.",
    version=__version__,
    lifespan=lifespan,
)


@app.get("/", tags=["aplicação"])
def root() -> dict[str, object]:
    return {
        "service": "devops-final-api",
        "message": "Pipeline DevOps funcionando!",
        "version": os.getenv("APP_VERSION", __version__),
        "environment": os.getenv("APP_ENV", "development"),
        "authors": [
            "Gustavo Henrique Moraes Filho",
            "Veronica Rodrigues da Silva Franca",
        ],
    }


@app.get("/health", tags=["plataforma"])
def health() -> dict[str, object]:
    """Liveness: verifica apenas se o processo responde."""

    return {
        "status": "healthy",
        "uptime_seconds": round(time.monotonic() - STARTED_AT, 3),
    }


@app.get("/ready", tags=["plataforma"])
def ready() -> dict[str, str]:
    """Readiness: informa se a inicialização da aplicação terminou."""

    return {"status": "ready" if state.ready else "not-ready"}


@app.get("/api/v1/info", tags=["aplicação"])
def info() -> dict[str, str]:
    return {
        "course": "DevOps na Prática",
        "artifact": "Trabalho Final - Parte 1",
        "timestamp": datetime.now(UTC).isoformat(),
    }


@app.post("/api/v1/echo", tags=["aplicação"])
def echo(payload: EchoRequest) -> dict[str, str]:
    return {"message": payload.message}
