import json
import os
from copy import deepcopy


class Database:
    """Small JSON-backed key/value store for userbot runtime settings."""

    def __init__(self, path="userbot_db.json"):
        self.path = path
        self._data = {}
        self.load()

    def load(self):
        if not os.path.exists(self.path):
            self._data = {}
            return

        with open(self.path, "r", encoding="utf-8") as f:
            loaded = json.load(f)

        if not isinstance(loaded, dict):
            raise ValueError(f"Database file '{self.path}' must contain a JSON object.")

        self._data = loaded

    def save(self):
        directory = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(directory, exist_ok=True)
        tmp_path = f"{self.path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2, sort_keys=True)
        os.replace(tmp_path, self.path)

    def get(self, namespace, key=None, default=None):
        if key is None:
            return deepcopy(self._data.get(namespace, default))
        bucket = self._data.get(namespace, {})
        if not isinstance(bucket, dict):
            return deepcopy(default)
        return deepcopy(bucket.get(key, default))

    def set(self, namespace, key, value):
        bucket = self._data.setdefault(namespace, {})
        if not isinstance(bucket, dict):
            bucket = {}
            self._data[namespace] = bucket
        bucket[key] = value
        self.save()

    def delete(self, namespace, key=None):
        if key is None:
            self._data.pop(namespace, None)
        else:
            bucket = self._data.get(namespace)
            if isinstance(bucket, dict):
                bucket.pop(key, None)
        self.save()

    def clear(self):
        self._data.clear()
        self.save()

    def as_dict(self):
        return deepcopy(self._data)

    def replace(self, value):
        if not isinstance(value, dict):
            raise ValueError("Database replacement must be a dictionary.")
        self._data = deepcopy(value)
        self.save()
