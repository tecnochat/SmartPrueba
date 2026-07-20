"""Configuration router — manage application settings."""

from __future__ import annotations

from fastapi import APIRouter

from api.dependencies import AuthDep, SettingsDep
from api.models.schemas import ConfigResponse, ProviderInfo
from api.store import get_config

router = APIRouter(prefix="/api/config", tags=["config"])

# Usa el store compartido (visible también desde chat.py)
_config_store = get_config()

# Available providers list
_AVAILABLE_PROVIDERS: list[ProviderInfo] = [
    ProviderInfo(id="gemini", name="Gemini (Google)", models=["gemini-2.0-flash", "gemini-2.0-pro"], enabled=True),
    ProviderInfo(id="openai", name="OpenAI", models=["gpt-4o-mini", "gpt-4o"], enabled=True),
    ProviderInfo(id="claude", name="Claude (Anthropic)", models=["claude-sonnet-4-20250514", "claude-haiku-3-5"], enabled=True),
    ProviderInfo(id="deepseek", name="DeepSeek", models=["deepseek-chat"], enabled=True),
]


@router.get("", response_model=ConfigResponse)
async def get_config_endpoint(
    settings: SettingsDep,
    _auth: AuthDep,
) -> ConfigResponse:
    """Return the current application configuration (read-only)."""
    return ConfigResponse(
        provider=_config_store.get("provider", "gemini"),
        apiKey="••••••••" if _config_store.get("apiKey") else "",
        sheetId=_config_store.get("sheetId") or None,
        model=_config_store.get("model", "gemini-2.0-flash"),
        temperature=float(_config_store.get("temperature", 0.7)),
        max_tokens=int(_config_store.get("max_tokens", 4096)),
        sheet_name=None,
        language=_config_store.get("language", "es"),
    )


@router.get("/providers", response_model=list[ProviderInfo])
async def list_providers(
    _auth: AuthDep,
) -> list[ProviderInfo]:
    """Return the list of available AI providers and their models."""
    return _AVAILABLE_PROVIDERS
