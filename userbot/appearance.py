"""Easy-to-edit output templates for userbot status commands."""

# Ping supports: {title}, {ping}, {uptime}
PING_TEMPLATE = "{title}\n⚡️ Ping: {ping}\n🕒 Uptime: {uptime}"

# Fetch supports the keys listed in FETCH_FIELD_ORDER.
FETCH_TITLE = "⬡ {title}"
FETCH_SEPARATOR = "━━━━━━━━━━━━━━━━━━"
FETCH_ROW_TEMPLATE = "{label:<{label_width}}  ⟩  {value}"
FETCH_LOGO = None

# Use "__sep__" to insert FETCH_SEPARATOR.
FETCH_FIELD_ORDER = [
    "user_id",
    "device",
    "max_version",
    "git",
    "uptime",
    "__sep__",
    "modules",
    "commands",
    "prefix",
    "lang",
    "__sep__",
    "python",
    "platform",
    "memory",
    "db_size",
]

# Leave a label as None to use the current language file.
FETCH_LABELS = {
    "user_id": None,
    "device": None,
    "max_version": None,
    "git": "Git",
    "uptime": None,
    "modules": None,
    "commands": None,
    "prefix": None,
    "lang": None,
    "python": None,
    "platform": None,
    "memory": None,
    "db_size": None,
}
