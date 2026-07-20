"""Tests de los servicios (memory, local_storage, auth)."""

from __future__ import annotations

import gc
import os
import tempfile
import threading

from services.memory_service import MemoryService, _thread_local
from services.local_storage import LocalStorageService


class TestMemoryService:
    """Tests del MemoryService con SQLite."""

    def setup_method(self) -> None:
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        self.memory = MemoryService(db_path=self.db_path)

    def teardown_method(self) -> None:
        if hasattr(_thread_local, "conn") and _thread_local.conn is not None:
            _thread_local.conn.close()
            _thread_local.conn = None
        gc.collect()
        os.close(self.db_fd)
        try:
            os.unlink(self.db_path)
        except PermissionError:
            pass  # Windows: archivo puede estar bloqueado temporalmente

    def test_save_and_get_message(self) -> None:
        self.memory.save_message("conv1", "user", "Hola")
        history = self.memory.get_history("conv1")
        assert len(history) == 1
        assert history[0]["role"] == "user"
        assert history[0]["content"] == "Hola"

    def test_multiple_messages(self) -> None:
        self.memory.save_message("conv1", "user", "Msg 1")
        self.memory.save_message("conv1", "assistant", "Resp 1")
        self.memory.save_message("conv1", "user", "Msg 2")
        history = self.memory.get_history("conv1")
        assert len(history) == 3

    def test_conversation_isolation(self) -> None:
        self.memory.save_message("conv_a", "user", "Hola A")
        self.memory.save_message("conv_b", "user", "Hola B")
        history_a = self.memory.get_history("conv_a")
        history_b = self.memory.get_history("conv_b")
        assert len(history_a) == 1
        assert len(history_b) == 1

    def test_get_nonexistent_conversation(self) -> None:
        history = self.memory.get_history("no_existe")
        assert history == []

    def test_clear_all(self) -> None:
        self.memory.save_message("conv1", "user", "Hola")
        self.memory.clear_all()
        assert self.memory.get_history("conv1") == []

    def test_delete_conversation(self) -> None:
        self.memory.save_message("conv1", "user", "Hola")
        self.memory.save_message("conv2", "user", "Hola 2")
        self.memory.delete_conversation("conv1")
        assert self.memory.get_history("conv1") == []
        assert len(self.memory.get_history("conv2")) == 1

    def test_list_conversations(self) -> None:
        self.memory.save_message("conv1", "user", "Hola")
        self.memory.save_message("conv2", "user", "Hola")
        convs = self.memory.list_conversations()
        assert len(convs) == 2


class TestLocalStorage:
    """Tests del LocalStorageService."""

    def setup_method(self) -> None:
        self.storage = LocalStorageService()

    def test_append_and_read(self) -> None:
        sheet_name = "Test_Test"
        self.storage.create_sheet(sheet_name, ["Nombre", "Valor"])
        self.storage.append_row(sheet_name, ["Juan", "100"])
        data = self.storage.read_sheet(sheet_name)
        assert data is not None
        assert len(data) >= 2

    def test_get_headers(self) -> None:
        sheet_name = "Test_Headers"
        self.storage.create_sheet(sheet_name, ["A", "B", "C"])
        headers = self.storage.get_headers(sheet_name)
        assert headers == ["A", "B", "C"]

    def test_detect_structure(self) -> None:
        sheet_name = "Test_Struct"
        self.storage.create_sheet(sheet_name, ["X", "Y"])
        struct = self.storage.detect_structure(sheet_name)
        assert struct["headers"] == ["X", "Y"]
        assert struct["column_count"] == 2
