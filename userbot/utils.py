import html
import json
import os
import re
import time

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

def escape_html(value):
    """Escapes a value for MAX/HTML-formatted bot responses."""
    return html.escape(str(value), quote=False)

def render_message_text(value):
    """Converts our lightweight HTML-ish templates to plain MAX text."""
    text = str(value)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(
        r"</?(?:b|strong|i|em|code|pre|u|s|strike|blockquote)(?:\s+[^>]*)?>",
        "",
        text,
        flags=re.IGNORECASE,
    )
    return html.unescape(text)

def get_args_raw(text):
    parts = (text or "").strip().split(maxsplit=1)
    return parts[1] if len(parts) > 1 else ""

def get_args(text):
    raw = get_args_raw(text)
    return raw.split() if raw else []

def truncate(text, limit=3500):
    text = str(text)
    if len(text) <= limit:
        return text
    return "..." + text[-(limit - 3):]

def normalize_module_name(name):
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", str(name)).strip("_")
    return cleaned or "module"

def format_bytes(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "0 B"

    units = ["B", "KB", "MB", "GB", "TB"]
    unit = 0
    while value >= 1024 and unit < len(units) - 1:
        value /= 1024
        unit += 1
    return f"{value:.1f} {units[unit]}" if unit else f"{int(value)} {units[unit]}"
