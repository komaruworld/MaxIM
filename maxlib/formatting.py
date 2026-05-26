"""MAX message text and element rendering."""

import html
import re
from typing import Any


_HTML_TAG_TYPES = {
    "b": "STRONG",
    "strong": "STRONG",
    "u": "UNDERLINE",
    "i": "EMPHASIS",
    "em": "EMPHASIS",
}
_MARKER_TYPES = {
    "**": "STRONG",
    "__": "UNDERLINE",
}
_IGNORED_TAGS = frozenset({"code", "pre", "s", "strike", "blockquote"})


def format_bytes(value: int | float | str | None) -> str:
    """Formats a byte count using binary units."""
    try:
        size = float(value)
    except (TypeError, ValueError):
        return "0 B"

    units = ["B", "KB", "MB", "GB", "TB"]
    index = 0
    while size >= 1024 and index < len(units) - 1:
        size /= 1024
        index += 1
    if index == 0:
        return f"{int(size)} {units[index]}"
    return f"{size:.1f} {units[index]}"


def format_uptime(seconds: int | float) -> str:
    """Formats seconds as H:MM:SS."""
    total_seconds = int(seconds)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    return f"{hours}:{minutes:02d}:{secs:02d}"


def format_ping(latency_sec: int | float) -> str:
    """Formats a latency value in milliseconds or microseconds."""
    latency_ms = float(latency_sec) * 1000.0
    if latency_ms < 1.0:
        return f"{latency_ms * 1000.0:.3f} μs"
    return f"{latency_ms:.3f} ms"


def escape_html(text: Any) -> str:
    """Escapes text for legacy callers that still expect HTML escaping."""
    return html.escape(str(text))


def render_message_text(text: Any) -> str:
    """Returns only the plain MAX text produced from lightweight markup."""
    rendered, _ = render_message_content(text)
    return rendered


def render_message_content(text: Any) -> tuple[str, list[dict[str, int | str]]]:
    """Converts lightweight markup to MAX plain text plus message elements."""
    source = html.unescape(str(text))
    source = re.sub(r"<br\s*/?>", "\n", source, flags=re.IGNORECASE)
    renderer = _MessageRenderer(source)
    return renderer.render()


class _MessageRenderer:
    """Stateful renderer for lightweight MAX markup."""

    def __init__(self, source: str) -> None:
        self._source = source
        self._output: list[str] = []
        self._elements: list[dict[str, int | str]] = []
        self._stack: list[tuple[str, int]] = []
        self._position = 0
        self._index = 0
        self._line_start = True

    def render(self) -> tuple[str, list[dict[str, int | str]]]:
        """Renders the configured source string."""
        while self._index < len(self._source):
            if self._try_render_quote():
                continue
            if self._try_render_html_tag():
                continue
            if self._try_render_marker():
                continue
            if self._source[self._index] == "`":
                self._index += 1
                continue
            self._append_character(self._source[self._index])
            self._index += 1

        self._close_open_elements()
        return "".join(self._output), self._elements

    def _try_render_quote(self) -> bool:
        if not self._line_start or not self._source.startswith("> ", self._index):
            return False

        start = self._position
        while self._source.startswith("> ", self._index):
            self._index += 2
            while self._index < len(self._source) and self._source[self._index] != "\n":
                self._append_character(self._source[self._index])
                self._index += 1

            if not self._source.startswith("\n> ", self._index):
                break

            self._append_character("\n")
            self._index += 1

        if self._position > start:
            self._elements.append(_element("QUOTE", start, self._position))
        self._line_start = False
        return True

    def _try_render_html_tag(self) -> bool:
        match = re.match(r"</?([a-zA-Z]+)(?:\s+[^>]*)?>", self._source[self._index:])
        if match is None:
            return False

        tag = match.group(1).lower()
        element_type = _HTML_TAG_TYPES.get(tag)
        if element_type is not None:
            if self._source.startswith("</", self._index):
                self._close(element_type)
            else:
                self._stack.append((element_type, self._position))
            self._index += len(match.group(0))
            return True

        if tag in _IGNORED_TAGS:
            self._index += len(match.group(0))
            return True
        return False

    def _try_render_marker(self) -> bool:
        marker = self._source[self._index:self._index + 2]
        element_type = _MARKER_TYPES.get(marker)
        if element_type is None:
            return False
        if not self._close(element_type):
            self._stack.append((element_type, self._position))
        self._index += 2
        return True

    def _append_character(self, character: str) -> None:
        self._output.append(character)
        self._position += _utf16_len(character)
        self._line_start = character == "\n"

    def _close(self, element_type: str) -> bool:
        for index in range(len(self._stack) - 1, -1, -1):
            if self._stack[index][0] == element_type:
                _, start = self._stack.pop(index)
                if self._position > start:
                    self._elements.append(_element(element_type, start, self._position))
                return True
        return False

    def _close_open_elements(self) -> None:
        while self._stack:
            element_type, start = self._stack.pop()
            if self._position > start:
                self._elements.append(_element(element_type, start, self._position))


def _element(element_type: str, start: int, end: int) -> dict[str, int | str]:
    item: dict[str, int | str] = {"type": element_type, "length": end - start}
    if start:
        item["from"] = start
    return item


def _utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2
