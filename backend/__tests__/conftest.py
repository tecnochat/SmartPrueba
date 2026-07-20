"""Configuración de pytest para los tests del backend."""

from __future__ import annotations

import os
from typing import AsyncGenerator

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

# ── Forzar variables de entorno para tests ─────────────────────────────
os.environ["ACTIVE_PROVIDER"] = "gemini"
os.environ["GEMINI_API_KEY"] = ""  # vacío = modo demo
os.environ["GOOGLE_SHEET_ID"] = "test-sheet-id"
os.environ["GOOGLE_APPLICATION_CREDENTIALS_JSON"] = "{}"
os.environ["API_KEY"] = ""  # vacío
os.environ["DEMO_MODE"] = "true"  # tests corren en modo demo (open access)



@pytest.fixture
def app() -> FastAPI:
    """Retorna la instancia de la aplicación FastAPI."""
    from api.main import app as _app
    return _app


@pytest.fixture
async def client(app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    """Cliente HTTP asíncrono para testear endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def sample_tool_def() -> dict:
    """Definición de herramienta de ejemplo."""
    return {
        "name": "test_tool",
        "description": "Una herramienta de prueba",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Nombre"},
                "value": {"type": "number", "description": "Valor"},
            },
            "required": ["name"],
        },
    }
