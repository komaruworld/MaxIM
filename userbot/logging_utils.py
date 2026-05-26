import logging
import time
from collections import deque


LOG_BUFFER = deque(maxlen=500)


class MemoryLogHandler(logging.Handler):
    def emit(self, record):
        try:
            LOG_BUFFER.append(
                {
                    "created": record.created,
                    "level": record.levelname,
                    "name": record.name,
                    "message": self.format(record),
                }
            )
        except Exception:
            pass


def install_log_capture():
    root = logging.getLogger()
    if any(isinstance(handler, MemoryLogHandler) for handler in root.handlers):
        return

    handler = MemoryLogHandler()
    handler.setLevel(logging.DEBUG)
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    root.addHandler(handler)
    root.setLevel(min(root.level or logging.INFO, logging.DEBUG))


def get_logs(level="INFO", limit=60):
    threshold = getattr(logging, str(level).upper(), logging.INFO)
    selected = [
        item
        for item in LOG_BUFFER
        if getattr(logging, item["level"], logging.INFO) >= threshold
    ]
    return selected[-limit:]


def clear_logs():
    LOG_BUFFER.clear()


def format_logs(level="INFO", limit=60):
    items = get_logs(level, limit)
    if not items:
        return "No logs captured."

    lines = []
    for item in items:
        ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(item["created"]))
        lines.append(f"{ts} [{item['level']}] {item['name']}: {item['message']}")
    return "\n".join(lines)
