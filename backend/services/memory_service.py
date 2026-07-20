"""Conversation storage with SQLite persistence."""

from __future__ import annotations

import os
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any

DB_DIR = os.getenv("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data"))
DB_PATH = os.path.join(DB_DIR, "conversations.db")

_thread_local = threading.local()


class MemoryService:
    """Conversation storage backed by SQLite (thread-safe via per-thread connections)."""

    def __init__(self, db_path: str = DB_PATH) -> None:
        self._db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        if not hasattr(_thread_local, "conn") or _thread_local.conn is None:
            conn = sqlite3.connect(self._db_path, timeout=30, isolation_level=None)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA busy_timeout=5000")
            conn.execute("PRAGMA foreign_keys=ON")
            _thread_local.conn = conn
        return _thread_local.conn

    def _init_db(self) -> None:
        conn = self._get_conn()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                owner_id TEXT NOT NULL DEFAULT 'default',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (conversation_id) REFERENCES conversations(id)
            );
            CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id, created_at);
        """)
        # Migration: add owner_id if missing (for existing databases)
        try:
            cursor = conn.execute("PRAGMA table_info(conversations)")
            columns = [row[1] for row in cursor.fetchall()]
            if "owner_id" not in columns:
                conn.execute("ALTER TABLE conversations ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'default'")
        except Exception:
            pass
        conn.commit()

    # MemoryManager protocol
    def save_message(self, conversation_id: str | None, role: str, content: str, owner_id: str = "default") -> None:
        cid = conversation_id or "_default"
        conn = self._get_conn()
        conn.execute("INSERT OR IGNORE INTO conversations (id, owner_id) VALUES (?, ?)", (cid, owner_id))
        conn.execute("INSERT INTO messages (conversation_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                     (cid, role, content, datetime.now(timezone.utc).isoformat()))
        conn.commit()

    def get_history(self, conversation_id: str | None) -> list[dict[str, Any]]:
        cid = conversation_id or "_default"
        conn = self._get_conn()
        cursor = conn.execute("SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY created_at", (cid,))
        return [{"role": row["role"], "content": row["content"]} for row in cursor.fetchall()]

    # Higher-level helpers
    def store_conversation(self, conversation_id: str, messages: list[dict[str, Any]]) -> None:
        conn = self._get_conn()
        conn.execute("INSERT OR REPLACE INTO conversations (id) VALUES (?)", (conversation_id,))
        conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
        for msg in messages:
            conn.execute("INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
                         (conversation_id, msg.get("role", "user"), msg.get("content", "")))
        conn.commit()

    def get_conversation(self, conversation_id: str) -> list[dict[str, Any]] | None:
        return self.get_history(conversation_id) or None

    def list_conversations(self, owner_id: str = "default") -> list[dict[str, Any]]:
        conn = self._get_conn()
        cursor = conn.execute("""
            SELECT c.id, c.created_at,
                   (SELECT content FROM messages WHERE conversation_id = c.id AND role = 'user' ORDER BY created_at LIMIT 1) AS first_message,
                   (SELECT COUNT(*) FROM messages WHERE conversation_id = c.id) AS message_count
            FROM conversations c WHERE c.owner_id = ? ORDER BY c.created_at DESC
        """, (owner_id,))
        return [{"conversation_id": row["id"], "title": self._make_title(row["first_message"]),
                 "created_at": row["created_at"], "message_count": row["message_count"]} for row in cursor.fetchall()]

    def delete_conversation(self, conversation_id: str, owner_id: str = "default") -> None:
        conn = self._get_conn()
        conn.execute("DELETE FROM messages WHERE conversation_id = ? AND conversation_id IN (SELECT id FROM conversations WHERE owner_id = ?)", (conversation_id, owner_id))
        conn.execute("DELETE FROM conversations WHERE id = ? AND owner_id = ?", (conversation_id, owner_id))
        conn.commit()

    def clear_all(self, owner_id: str = "default") -> None:
        conn = self._get_conn()
        conn.execute("DELETE FROM messages WHERE conversation_id IN (SELECT id FROM conversations WHERE owner_id = ?)", (owner_id,))
        conn.execute("DELETE FROM conversations WHERE owner_id = ?", (owner_id,))
        conn.commit()

    @staticmethod
    def _make_title(first_message: str | None) -> str:
        if not first_message:
            return "Nueva conversación"
        return first_message[:60] + "..." if len(first_message) > 60 else first_message
