import logging
import sys
from collections import deque
from logging import handlers

import maxlib.paths


LOG_DIR = maxlib.paths.project_path("logs")
LOG_FILE = LOG_DIR / "userbot.log"
LOG_FORMAT = "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


class MemoryLoggingHandler(logging.Handler):
    """A standard logging Handler that stores log messages in a thread-safe deque buffer."""
    def __init__(self, capacity=500):
        super().__init__()
        self.capacity = capacity
        self.buffer = deque(maxlen=capacity)

    def emit(self, record):
        try:
            msg = self.format(record)
            self.buffer.append((record.levelname, msg))
        except Exception:
            self.handleError(record)


# Global logging handlers
memory_handler = MemoryLoggingHandler(capacity=300)
memory_handler.setFormatter(logging.Formatter(LOG_FORMAT, LOG_DATE_FORMAT))


def configure_logging(level=logging.INFO):
    """Configures console, file, and in-memory runtime logging."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(LOG_FORMAT, LOG_DATE_FORMAT)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    file_handler = handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=2 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(level)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(memory_handler)

    return LOG_FILE


def get_logs():
    """Returns a list of captured logs."""
    return list(memory_handler.buffer)

def clear_logs():
    """Clears all captured logs in the memory buffer."""
    memory_handler.buffer.clear()

def format_logs(level="INFO", limit=60):
    """Formats captured logs matching or exceeding the log level, up to limit."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    formatted = []

    # Process from newest to oldest up to limit, then reverse
    captured = list(memory_handler.buffer)
    for lvl_name, msg in reversed(captured):
        lvl_val = getattr(logging, lvl_name, logging.INFO)
        if lvl_val >= numeric_level:
            formatted.append(msg)
        if len(formatted) >= limit:
            break

    if not formatted:
        return "No logs captured."

    return "\n".join(reversed(formatted))

def install_log_capture():
    """Dummy handler for Hikka compatibility, standard logger handles it automatically."""
    pass
