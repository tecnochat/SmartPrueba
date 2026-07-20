"""Chat router — procesa mensajes usando el Agent Runtime.
Soporta endpoints normales, streaming (SSE) y gestión de conversaciones."""

from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime, timezone

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from api.dependencies import AuthDep, OwnerDep
from api.models.schemas import ChatRequest, ChatResponse
from agent.core.agent import AgentRuntime

router = APIRouter(prefix="/api/chat", tags=["chat"])


def _format_error(error_str: str) -> str:
    if "API_KEY_INVALID" in error_str or "API key not valid" in error_str:
        return "🔑 **API Key inválida.**"
    if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str or "quota" in error_str.lower():
        return "⚠️ **Cuota de API agotada.**"
    error_id = __import__("uuid").uuid4().hex[:8]
    import logging
    logging.getLogger(__name__).exception("error_id=%s", error_id)
    return f"❌ **Error interno.** ID: {error_id}"


@router.post("", response_model=ChatResponse)
async def send_message(request: Request, body: ChatRequest, _auth: AuthDep) -> ChatResponse:
    """Procesa un mensaje del usuario (sin streaming, con tool calling completo)."""
    runtime: AgentRuntime | None = getattr(request.app.state, "runtime", None)
    if runtime is None:
        return ChatResponse(
            response=f"📋 **Mensaje recibido:** \"{body.message}\"\n\n⚠️ **Modo demostración.** Ve a Configuración ⚙️ e ingresa tu API Key.",
            timestamp=datetime.now(timezone.utc),
        )
    try:
        conv_id = body.conversation_id or f"conv_{datetime.now(timezone.utc).timestamp()}"
        result = runtime.process_message(user_message=body.message, conversation_id=conv_id)
        return ChatResponse(response=result.message, timestamp=datetime.now(timezone.utc))
    except Exception as exc:
        return ChatResponse(response=_format_error(str(exc)), timestamp=datetime.now(timezone.utc))


@router.post("/stream")
async def stream_message(request: Request, body: ChatRequest, _auth: AuthDep) -> StreamingResponse:
    """Procesa un mensaje y streamea la respuesta usando AgentRuntime internamente."""
    runtime: AgentRuntime | None = getattr(request.app.state, "runtime", None)

    async def event_stream():
        # Emit start event immediately to avoid TTFB timeout
        yield "data: {\"type\":\"start\"}\n\n"

        if runtime is None:
            yield f"data: {json.dumps({'type': 'demo'})}\n\n"
            yield "data: [DONE]\n\n"
            return

        conv_id = body.conversation_id or f"conv_{datetime.now(timezone.utc).timestamp()}"
        loop = asyncio.get_running_loop()

        # Queue for thread-safe communication from executor
        queue: asyncio.Queue = asyncio.Queue()

        def _worker():
            try:
                result = runtime.process_message(user_message=body.message, conversation_id=conv_id)
                asyncio.run_coroutine_threadsafe(queue.put(("done", result)), loop)
            except Exception as exc:
                asyncio.run_coroutine_threadsafe(queue.put(("error", exc)), loop)

        fut = loop.run_in_executor(None, _worker)

        # Keep-alive pings while waiting for the executor
        while not fut.done():
            try:
                kind, payload = await asyncio.wait_for(queue.get(), timeout=5)
            except asyncio.TimeoutError:
                yield ": keep-alive\n\n"
                continue

            if kind == "done":
                text = payload.message or "Listo."
                for i in range(0, len(text), 100):
                    chunk = text[i : i + 100]
                    yield f"data: {json.dumps({'type': 'chunk', 'text': chunk})}\n\n"
                    await asyncio.sleep(0.01)
                yield f"data: {json.dumps({'type': 'done', 'conv_id': conv_id})}\n\n"
            elif kind == "error":
                yield f"data: {json.dumps({'type': 'chunk', 'text': _format_error(str(payload))})}\n\n"
                yield f"data: {json.dumps({'type': 'done', 'conv_id': conv_id})}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/history")
async def get_history(_auth: AuthDep, _owner: OwnerDep) -> list[dict]:
    from services.memory_service import MemoryService
    ms = MemoryService()
    return ms.get_history("default") or []


@router.get("/conversations")
async def list_conversations(_auth: AuthDep, owner: OwnerDep) -> list[dict]:
    from services.memory_service import MemoryService
    ms = MemoryService()
    return ms.list_conversations(owner_id=owner)


@router.get("/conversations/{conv_id}")
async def get_conversation(conv_id: str, _auth: AuthDep, owner: OwnerDep) -> list[dict]:
    from services.memory_service import MemoryService
    ms = MemoryService()
    history = ms.get_history(conv_id)
    return history or []


@router.delete("/conversations/{conv_id}")
async def delete_conversation(conv_id: str, _auth: AuthDep, owner: OwnerDep) -> dict[str, str]:
    from services.memory_service import MemoryService
    ms = MemoryService()
    ms.delete_conversation(conv_id, owner_id=owner)
    return {"status": "ok", "message": f"Conversacion {conv_id} eliminada"}


@router.delete("/history")
async def clear_history(_auth: AuthDep, owner: OwnerDep) -> dict[str, str]:
    from services.memory_service import MemoryService
    ms = MemoryService()
    ms.clear_all(owner_id=owner)
    return {"status": "ok", "message": "Historial limpiado"}
