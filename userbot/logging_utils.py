import logging
from collections import deque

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
memory_handler.setFormatter(logging.Formatter('[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s', '%H:%M:%S'))

# Configure root logger to output to our memory handler as well
root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)
# Avoid duplicate handlers if reloaded
if memory_handler not in root_logger.handlers:
    root_logger.addHandler(memory_handler)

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
