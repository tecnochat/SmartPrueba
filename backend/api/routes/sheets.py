"""Google Sheets router — manage sheet connections."""

from __future__ import annotations

import os
from typing import Any

from fastapi import APIRouter, Query

from api.dependencies import AuthDep
from api.models.schemas import SheetInfo

router = APIRouter(prefix="/api/sheets", tags=["sheets"])


@router.get("/local")
async def list_local_sheets(
    _auth: AuthDep,
    sheet: str | None = Query(None, description="Filter by sheet name"),
    limit: int = Query(100, ge=1, le=1000, description="Max rows per sheet"),
    offset: int = Query(0, ge=0, description="Row offset for pagination"),
) -> dict[str, Any]:
    """Lista las hojas almacenadas y muestra el modo de almacenamiento activo."""
    from services.hybrid_storage import HybridStorageService
    storage = HybridStorageService()
    sheets = storage.list_sheets()

    if sheet:
        sheets = [s for s in sheets if s["name"] == sheet]

    data = {}
    for s in sheets:
        name = s["name"]
        rows = storage.read_sheet(name)
        if rows:
            paginated = rows[offset : offset + limit + 1]  # +1 for headers
        else:
            paginated = rows
        data[name] = {
            "total_rows": s["rows"],
            "data": paginated,
        }
    return {
        "mode": storage.mode,
        "provider": os.getenv("ACTIVE_PROVIDER", "gemini"),
        "sheets": data,
    }
