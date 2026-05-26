import json
import os
import re

import maxlib.formatting
import maxlib.paths
import maxlib.storage


PROJECT_ROOT = maxlib.paths.PROJECT_ROOT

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
    return maxlib.formatting.format_uptime(seconds)

def format_ping(latency_sec):
    """Formats round-trip latency cleanly into ms or microseconds (μs)."""
    return maxlib.formatting.format_ping(latency_sec)

def format_bytes(value):
    return maxlib.formatting.format_bytes(value)

def escape_html(text):
    """Escapes text for safe HTML rendering."""
    return maxlib.formatting.escape_html(text)

def render_message_content(text):
    """Converts lightweight markup to MAX plain text plus message elements."""
    return maxlib.formatting.render_message_content(text)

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

JSONDatabase = maxlib.storage.JsonDatabase
