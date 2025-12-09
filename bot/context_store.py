"""Simple JSON-based storage for mapping chat IDs to OpenAI thread IDs."""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Dict, Optional


class ContextStore:
    def __init__(self, storage_path: Path) -> None:
        self._path = storage_path
        self._lock = threading.Lock()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._write({})

    def get(self, chat_id: str) -> Optional[str]:
        data = self._read()
        return data.get(chat_id)

    def set(self, chat_id: str, thread_id: str) -> None:
        with self._lock:
            data = self._read()
            data[chat_id] = thread_id
            self._write(data)

    def _read(self) -> Dict[str, str]:
        if not self._path.exists():
            return {}
        return json.loads(self._path.read_text(encoding="utf-8"))

    def _write(self, data: Dict[str, str]) -> None:
        self._path.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
