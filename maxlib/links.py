"""MAX web link parsing helpers."""

import dataclasses
import urllib.parse
from typing import Any


WEB_HOSTS = frozenset({"web.max.ru", "max.ru"})
DEFAULT_WEB_ORIGIN = "https://web.max.ru"


@dataclasses.dataclass(frozen=True)
class MaxLink:
    """Parsed MAX web or deep link."""

    raw: str
    normalized: str
    path_parts: tuple[str, ...]
    query: dict[str, str]
    fragment: str = ""

    @property
    def chat_id(self) -> str | None:
        """Returns the chat id from a MAX web chat URL, if present."""
        if not self.path_parts:
            return None
        first = self.path_parts[0]
        if first in {"chat", "chats"} and len(self.path_parts) > 1:
            return self.path_parts[1]
        if first.isdigit() or first.startswith("-"):
            return first
        return None

    @property
    def message_id(self) -> str | None:
        """Returns the message id from common MAX URL query keys."""
        return self.query.get("messageId") or self.query.get("message") or self.query.get("msg")

    @property
    def invite_token(self) -> str | None:
        """Returns an invite/deep-link token if present."""
        if not self.path_parts:
            return self.query.get("start") or self.query.get("invite")
        first = self.path_parts[0]
        if first in {"join", "invite"} and len(self.path_parts) > 1:
            return self.path_parts[1]
        return self.query.get("start") or self.query.get("invite")


def normalize_link(link: str, origin: str = DEFAULT_WEB_ORIGIN) -> str:
    """Normalizes a MAX path, hostless link, or URL into an absolute URL."""
    value = str(link).strip()
    if not value:
        raise ValueError("link must not be empty.")

    parsed = urllib.parse.urlparse(value)
    if parsed.scheme:
        return value
    if value.startswith("//"):
        return f"https:{value}"
    if not value.startswith("/"):
        value = f"/{value}"
    return urllib.parse.urljoin(origin, value)


def parse_link(link: str) -> MaxLink:
    """Parses a MAX link into stable path/query fields."""
    normalized = normalize_link(link)
    parsed = urllib.parse.urlparse(normalized)
    path_parts = tuple(
        urllib.parse.unquote(part)
        for part in parsed.path.split("/")
        if part
    )
    query = {
        key: values[-1]
        for key, values in urllib.parse.parse_qs(parsed.query, keep_blank_values=True).items()
        if values
    }
    return MaxLink(
        raw=link,
        normalized=normalized,
        path_parts=path_parts,
        query=query,
        fragment=parsed.fragment,
    )


def is_max_web_link(link: str) -> bool:
    """Returns whether a URL points to a known MAX web host."""
    try:
        normalized = normalize_link(link)
    except ValueError:
        return False
    host = urllib.parse.urlparse(normalized).hostname
    return host in WEB_HOSTS


def chat_id_from_link(link: str) -> str | None:
    """Extracts a chat id from a MAX web chat URL."""
    return parse_link(link).chat_id


def contact_id_from_dialog_link(link: str, viewer_id: int | str) -> str | None:
    """Extracts the peer contact id from a numeric dialog URL for a viewer."""
    chat_id = chat_id_from_link(link)
    if chat_id is None or not chat_id.isdigit():
        return None
    return str(int(viewer_id) ^ int(chat_id))


def message_id_from_link(link: str) -> str | None:
    """Extracts a message id from a MAX web chat URL."""
    return parse_link(link).message_id


def invite_token_from_link(link: str) -> str | None:
    """Extracts an invite token from a MAX web/deep link."""
    return parse_link(link).invite_token


def link_payload_from_resolve_response(response: dict[str, Any]) -> dict[str, Any]:
    """Returns the useful payload object from common resolve-link responses."""
    payload = response.get("payload")
    if isinstance(payload, dict):
        return payload
    result = response.get("result")
    if isinstance(result, dict):
        return result
    return response
