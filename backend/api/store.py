"""Config store compartido entre routers.

Tanto ``api/routes/config.py`` como ``api/routes/chat.py`` necesitan
acceder a los mismos valores de config en memoria. Este módulo evita
imports circulares.
"""

from __future__ import annotations

# Store en memoria compartido entre routers
_config_store: dict[str, str | None] = {
    "provider": "gemini",
    "apiKey": None,
    "sheetId": None,
    "model": "gemini-2.0-flash",
    "temperature": "0.7",
    "max_tokens": "4096",
    "language": "es",
}


def get_config() -> dict[str, str | None]:
    """Devuelve referencia al store de configuración."""
    return _config_store


def update_config(values: dict[str, str | None]) -> None:
    """Actualiza valores en el store."""
    _config_store.update(values)
