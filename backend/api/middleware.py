"""Middleware: logging de requests."""

from __future__ import annotations

import logging
import time
from typing import Callable

from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

logger = logging.getLogger("api")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Loggea todas las requests."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start = time.perf_counter()
        try:
            response = await call_next(request)
            elapsed = time.perf_counter() - start
            logger.info("%s %s -> %s (%.0fms)", request.method, request.url.path, response.status_code, elapsed * 1000)
            return response
        except Exception as exc:
            elapsed = time.perf_counter() - start
            logger.exception("Error en %s %s (%.0fms)", request.method, request.url.path, elapsed * 1000)
            raise


def setup_error_handling(app: FastAPI) -> None:
    app.add_middleware(RequestLoggingMiddleware)
