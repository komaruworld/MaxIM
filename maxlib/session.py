"""MAX web session parsing and persistence helpers."""

import dataclasses
import json
import pathlib
from typing import Any


AUTH_STORAGE_KEY = "__oneme_auth"
DEVICE_ID_STORAGE_KEY = "__oneme_device_id"
TOKEN_KEY = "token"
VIEWER_ID_KEY = "viewerId"
DEVICE_ID_KEY = "deviceId"


@dataclasses.dataclass(frozen=True)
class Session:
    """Authentication data required to connect to MAX websocket."""

    token: str
    viewer_id: str
    device_id: str

    def to_json_dict(self) -> dict[str, str]:
        """Returns the legacy JSON shape used by this project."""
        return {
            TOKEN_KEY: self.token,
            VIEWER_ID_KEY: self.viewer_id,
            DEVICE_ID_KEY: self.device_id,
        }


def session_from_mapping(data: dict[str, Any]) -> Session:
    """Builds a validated session from a JSON-compatible mapping."""
    token = _required_string(data, TOKEN_KEY)
    viewer_id = _required_id(data, VIEWER_ID_KEY)
    device_id = _required_string(data, DEVICE_ID_KEY)
    return Session(token=token, viewer_id=viewer_id, device_id=device_id)


def load_session(path: str | pathlib.Path = "session.json") -> Session:
    """Loads and validates a MAX session JSON file."""
    session_path = pathlib.Path(path)
    try:
        with session_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError as error:
        raise FileNotFoundError(
            f"Session file '{session_path}' not found. Run save_session.py first."
        ) from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Session file '{session_path}' is not valid JSON.") from error

    if not isinstance(data, dict):
        raise ValueError(f"Session file '{session_path}' must contain a JSON object.")
    return session_from_mapping(data)


def save_session(
    session: Session,
    path: str | pathlib.Path = "session.json",
) -> None:
    """Saves a MAX session JSON file."""
    session_path = pathlib.Path(path)
    with session_path.open("w", encoding="utf-8") as file:
        json.dump(session.to_json_dict(), file, indent=2, ensure_ascii=False)


def session_from_local_storage(local_storage: dict[str, Any]) -> Session:
    """Extracts a MAX session from web.max.ru localStorage values."""
    auth_value = _required_string(local_storage, AUTH_STORAGE_KEY)
    device_id = _required_string(local_storage, DEVICE_ID_STORAGE_KEY)
    try:
        auth_data = json.loads(auth_value)
    except json.JSONDecodeError as error:
        raise ValueError(f"Local storage key '{AUTH_STORAGE_KEY}' is not valid JSON.") from error

    if not isinstance(auth_data, dict):
        raise ValueError(f"Local storage key '{AUTH_STORAGE_KEY}' must contain a JSON object.")

    token = _required_string(auth_data, TOKEN_KEY)
    viewer_id = _required_id(auth_data, VIEWER_ID_KEY)
    return Session(token=token, viewer_id=viewer_id, device_id=device_id)


def _required_string(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"Missing or invalid session value for '{key}'.")
    return value


def _required_id(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if isinstance(value, str) and value:
        return value
    if isinstance(value, int):
        return str(value)
    raise ValueError(f"Missing or invalid session value for '{key}'.")
