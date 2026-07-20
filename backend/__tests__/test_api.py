"""Tests de los endpoints de la API."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


class TestHealth:
    """Tests del endpoint /health."""

    async def test_health_returns_ok(self, client: AsyncClient) -> None:
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


class TestChat:
    """Tests del endpoint /api/chat."""

    async def test_chat_demo_mode(self, client: AsyncClient) -> None:
        """Sin API Key configurada debe responder en modo demo."""
        resp = await client.post(
            "/api/chat",
            json={"message": "Hola"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "response" in data
        assert "Modo demostración" in data["response"]

    async def test_chat_empty_message(self, client: AsyncClient) -> None:
        """Mensaje vacío debe devolver error de validación."""
        resp = await client.post(
            "/api/chat",
            json={"message": ""},
        )
        assert resp.status_code == 422  # Validation error

    async def test_chat_invalid_body(self, client: AsyncClient) -> None:
        """Cuerpo inválido debe devolver 422."""
        resp = await client.post(
            "/api/chat",
            json={},
        )
        assert resp.status_code == 422

    async def test_chat_history_empty(self, client: AsyncClient) -> None:
        """Historial debe estar vacío después de limpiarlo."""
        await client.delete("/api/chat/history")
        resp = await client.get("/api/chat/history")
        assert resp.status_code == 200
        assert resp.json() == []


class TestConfig:
    """Tests del endpoint /api/config."""

    async def test_get_config_defaults(self, client: AsyncClient) -> None:
        resp = await client.get("/api/config")
        assert resp.status_code == 200
        data = resp.json()
        assert "provider" in data
        assert "model" in data

    async def test_get_providers_list(self, client: AsyncClient) -> None:
        resp = await client.get("/api/config/providers")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0
        assert data[0]["id"] in ("gemini", "openai", "claude", "deepseek")


class TestSheets:
    """Tests del endpoint /api/sheets."""

    async def test_local_sheets(self, client: AsyncClient) -> None:
        resp = await client.get("/api/sheets/local")
        assert resp.status_code == 200
        data = resp.json()
        assert "mode" in data
        assert "provider" in data
