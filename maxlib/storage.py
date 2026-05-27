"""Small JSON storage primitives used by MAX applications."""

import json
import logging
import os
import threading
from pathlib import Path
from typing import Any


logger = logging.getLogger(__name__)


class JsonDatabase:
    """Thread-safe JSON-backed namespace/key store."""

    def __init__(self, filepath: str | Path = "database.json") -> None:
        self.filepath = Path(filepath)
        self.lock = threading.Lock()
        self.data: dict[str, Any] = {}
        self._load()

    def get(self, namespace: str, key: str, default: Any = None) -> Any:
        """Returns a value from a namespace."""
        with self.lock:
            namespace_data = self.data.get(str(namespace), {})
            if not isinstance(namespace_data, dict):
                return default
            return namespace_data.get(str(key), default)

    def set(self, namespace: str, key: str, value: Any) -> None:
        """Stores a value in a namespace."""
        with self.lock:
            namespace_key = str(namespace)
            namespace_data = self.data.setdefault(namespace_key, {})
            if not isinstance(namespace_data, dict):
                namespace_data = {}
                self.data[namespace_key] = namespace_data
            namespace_data[str(key)] = value
            self._save()

    def delete(self, namespace: str, key: str | None = None) -> None:
        """Deletes a namespace or a single key inside it."""
        with self.lock:
            namespace_key = str(namespace)
            if namespace_key not in self.data:
                return
            if key is None:
                del self.data[namespace_key]
            else:
                namespace_data = self.data.get(namespace_key)
                if isinstance(namespace_data, dict):
                    namespace_data.pop(str(key), None)
            self._save()

    def clear(self) -> None:
        """Removes all stored values."""
        with self.lock:
            self.data = {}
            self._save()

    def _load(self) -> None:
        with self.lock:
            if not self.filepath.exists():
                self.data = {}
                return
            try:
                with self.filepath.open("r", encoding="utf-8") as file:
                    loaded = json.load(file)
            except (OSError, json.JSONDecodeError) as error:
                logger.error("Error loading database, initializing empty: %s", error)
                self.data = {}
                return
            self.data = loaded if isinstance(loaded, dict) else {}

    def _save(self) -> None:
        try:
            self.filepath.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.filepath.with_suffix(self.filepath.suffix + ".tmp")
            with tmp_path.open("w", encoding="utf-8") as file:
                json.dump(self.data, file, indent=2, ensure_ascii=False)
            os.replace(tmp_path, self.filepath)
        except OSError as error:
            logger.error("Error saving database: %s", error)


JSONDatabase = JsonDatabase
