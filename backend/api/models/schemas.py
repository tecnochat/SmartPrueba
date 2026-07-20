"""Pydantic models for request/response validation."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ── Chat ───────────────────────────────────────────────────────────────────


class ChatRequest(BaseModel):
    """Request model for sending a chat message."""

    message: str = Field(..., min_length=1, max_length=8000, description="User message to send")
    conversation_id: str | None = Field(None, description="Conversation ID (creates new if omitted)")


class ChatResponse(BaseModel):
    """Response model for a chat reply."""

    response: str = Field(..., description="AI response text")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ── Config ─────────────────────────────────────────────────────────────────


class ConfigUpdate(BaseModel):
    """Payload for updating configuration values."""

    provider: str | None = Field(None, description="AI provider (gemini/openai/claude/deepseek)")
    apiKey: str | None = Field(None, alias="apiKey", description="API key for the selected provider")
    sheetId: str | None = Field(None, alias="sheetId", description="Google Sheet ID")
    model: str | None = Field(None, description="LLM model name")
    temperature: float | None = Field(None, ge=0.0, le=2.0, description="LLM temperature")
    max_tokens: int | None = Field(None, ge=1, description="Max tokens per response")
    language: str | None = Field(None, description="Interface language")

    model_config = {"populate_by_name": True}


class ConfigResponse(BaseModel):
    """Current configuration state."""

    provider: str = Field("gemini", description="Active AI provider")
    apiKey: str = Field("", description="API key (masked)")
    sheetId: str | None = Field(None, alias="sheetId", description="Connected sheet ID")
    model: str = Field("gemini-2.0-flash", description="Active LLM model")
    temperature: float = Field(0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(4096, ge=1)
    sheet_name: str | None = Field(None, description="Connected sheet name")
    language: str = Field("es", description="Interface language")

    model_config = {"populate_by_name": True}


# ── Sheets ────────────────────────────────────────────────────────────────


class SheetConnect(BaseModel):
    """Payload to connect a Google Sheet."""

    sheet_id: str = Field(..., min_length=1, description="Google Sheet ID to connect")
    sheet_name: str | None = Field(None, description="Optional sheet tab name")


class SheetTestResult(BaseModel):
    """Result of a connection test."""

    success: bool = Field(..., description="Whether the test passed")
    message: str = Field(..., description="Human-readable result message")
    row_count: int | None = Field(None, description="Number of rows found")
    error: str | None = Field(None, description="Error details if failed")


class SheetInfo(BaseModel):
    """Information about a connected Google Sheet."""

    sheet_id: str = Field(..., description="Google Sheet ID")
    sheet_name: str | None = Field(None, description="Sheet tab name")
    title: str | None = Field(None, description="Spreadsheet title")
    total_rows: int = Field(0, description="Total data rows")
    total_columns: int = Field(0, description="Total data columns")
    headers: list[str] = Field(default_factory=list, description="Column headers")
    last_synced: datetime | None = Field(None, description="Last sync timestamp")
    connected: bool = Field(False, description="Whether the sheet is connected")


# ── Providers ─────────────────────────────────────────────────────────────


class ProviderInfo(BaseModel):
    """Information about an available AI provider."""

    id: str = Field(..., description="Unique provider identifier")
    name: str = Field(..., description="Human-readable provider name")
    models: list[str] = Field(default_factory=list, description="Available model names")
    enabled: bool = Field(True, description="Whether the provider is enabled")
