"""Simple API-key authentication for FastAPI routes."""

from __future__ import annotations

import logging
import os
import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import APIKeyHeader

API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)

logger = logging.getLogger(__name__)


def _load_api_key() -> str:
    """Read the API key from the environment variable."""
    return os.getenv("API_KEY", "")


def _is_demo_mode() -> bool:
    """Check if the application is running in explicit demo mode."""
    return os.getenv("DEMO_MODE", "").strip().lower() in ("true", "1", "yes")


def verify_api_key(
    api_key: Annotated[str | None, Depends(API_KEY_HEADER)],
) -> str | None:
    """Validate the API key provided in the ``X-API-Key`` header.

    Behaviour depends on the environment:

    * ``DEMO_MODE=true`` → open access (returns ``None``).
    * ``API_KEY`` not set and **not** demo mode → ``401`` (fail-closed).
    * ``API_KEY`` set → header must match (constant-time comparison).

    Raises
    ------
    HTTPException(401)
        If the key is required and missing or invalid.
    """
    expected = _load_api_key()

    # Explicit demo mode — open access
    if _is_demo_mode():
        return None

    # No key configured — fail-closed in production
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key not configured. Set API_KEY in .env or enable DEMO_MODE.",
            headers={"WWW-Authenticate": "APIKey"},
        )

    if api_key is None or not secrets.compare_digest(api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "APIKey"},
        )

    return api_key
