import json
import os
import time
import html
import threading
from pathlib import Path
import re

PROJECT_ROOT = Path(__file__).resolve().parent.parent

def load_session(filepath="session.json"):
    """Loads the userbot session data from a JSON file."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Session file '{filepath}' not found! Please run 'save_session.py' first.")

    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    required_keys = ["token", "viewerId", "deviceId"]
    for key in required_keys:
        if key not in data:
            raise KeyError(f"Invalid session format! Key '{key}' is missing from the session JSON.")

    return data

def format_uptime(seconds):
    """Formats seconds into H:MM:SS string for beautiful uptime display."""
    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    return f"{hours}:{minutes:02d}:{secs:02d}"

def format_ping(latency_sec):
    """Formats round-trip latency cleanly into ms or microseconds (μs)."""
    latency_ms = latency_sec * 1000.0
    if latency_ms < 1.0:
        latency_us = latency_ms * 1000.0
        return f"{latency_us:.3f} μs"
    else:
        return f"{latency_ms:.3f} ms"

def format_bytes(value):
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

def escape_html(text):
    """Escapes text for safe HTML rendering."""
    return html.escape(str(text))

def _utf16_len(text):
    return len(str(text).encode("utf-16-le")) // 2

def _element(element_type, start, end):
    item = {"type": element_type, "length": end - start}
    if start:
        item["from"] = start
    return item

def render_message_content(text):
    """Converts lightweight markup to MAX plain text plus message elements."""
    source = html.unescape(str(text))
    source = re.sub(r"<br\s*/?>", "\n", source, flags=re.IGNORECASE)
    tag_types = {
        "b": "STRONG",
        "strong": "STRONG",
        "u": "UNDERLINE",
        "i": "EMPHASIS",
        "em": "EMPHASIS",
    }
    marker_types = {
        "**": "STRONG",
        "__": "UNDERLINE",
    }

    output = []
    elements = []
    stack = []
    pos = 0
    i = 0
    line_start = True

    def close(element_type):
        for index in range(len(stack) - 1, -1, -1):
            if stack[index][0] == element_type:
                _, start = stack.pop(index)
                if pos > start:
                    elements.append(_element(element_type, start, pos))
                return True
        return False

    while i < len(source):
        if line_start and source.startswith("> ", i):
            i += 2
            start = pos
            while i < len(source) and source[i] != "\n":
                output.append(source[i])
                pos += _utf16_len(source[i])
                i += 1
            if pos > start:
                elements.append(_element("QUOTE", start, pos))
            line_start = False
            continue

        html_tag = re.match(r"</?([a-zA-Z]+)(?:\s+[^>]*)?>", source[i:])
        if html_tag:
            tag = html_tag.group(1).lower()
            element_type = tag_types.get(tag)
            if element_type:
                is_close = source.startswith("</", i)
                if is_close:
                    close(element_type)
                else:
                    stack.append((element_type, pos))
                i += len(html_tag.group(0))
                continue
            if tag in {"code", "pre", "s", "strike", "blockquote"}:
                i += len(html_tag.group(0))
                continue

        marker = source[i:i + 2]
        if marker in marker_types:
            element_type = marker_types[marker]
            if not close(element_type):
                stack.append((element_type, pos))
            i += 2
            continue

        if source[i] == "`":
            i += 1
            continue

        output.append(source[i])
        pos += _utf16_len(source[i])
        line_start = source[i] == "\n"
        i += 1

    while stack:
        element_type, start = stack.pop()
        if pos > start:
            elements.append(_element(element_type, start, pos))

    return "".join(output), elements

def render_message_text(text):
    """Converts legacy HTML/markdown-like templates to plain MAX text."""
    rendered, _ = render_message_content(text)
    return rendered

def truncate(text, max_len=3000):
    """Truncates text to maximum length, adding ellipsis if exceeded."""
    text_str = str(text)
    if len(text_str) > max_len:
        return text_str[:max_len] + "\n..."
    return text_str

def normalize_module_name(name):
    """Normalizes module name, removing special characters and ensuring a safe Python module name."""
    clean = re.sub(r'[^a-zA-Z0-9_.]', '', name)
    return clean

class JSONDatabase:
    """A thread-safe, persistent JSON-backed key-value database for storing userbot settings and states."""
    def __init__(self, filepath="database.json"):
        self.filepath = filepath
        self.lock = threading.Lock()
        self.data = {}
        self._load()

    def _load(self):
        with self.lock:
            if os.path.exists(self.filepath):
                try:
                    with open(self.filepath, "r", encoding="utf-8") as f:
                        self.data = json.load(f)
                except Exception as e:
                    print(f"[DB] Error loading database, initializing empty: {e}")
                    self.data = {}
            else:
                self.data = {}

    def _save(self):
        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[DB] Error saving database: {e}")

    def get(self, namespace, key, default=None):
        with self.lock:
            ns_dict = self.data.get(str(namespace), {})
            return ns_dict.get(str(key), default)

    def set(self, namespace, key, value):
        with self.lock:
            ns_str = str(namespace)
            if ns_str not in self.data:
                self.data[ns_str] = {}
            self.data[ns_str][str(key)] = value
            self._save()

    def delete(self, namespace, key=None):
        with self.lock:
            ns_str = str(namespace)
            if ns_str in self.data:
                if key is None:
                    # Delete whole namespace
                    del self.data[ns_str]
                else:
                    # Delete specific key in namespace
                    if str(key) in self.data[ns_str]:
                        del self.data[ns_str][str(key)]
                self._save()

    def clear(self):
        with self.lock:
            self.data = {}
            self._save()
