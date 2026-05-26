import os
import platform
import sys
import time

from userbot.manager import Module, command
from userbot import utils


# Placeholder for ASCII logo — will be added later.
LOGO = None


class FetchModule(Module):
    """Neofetch-style information card about the userbot, account, and system."""

    name = "Fetch"

    @command(name="fetch")
    async def fetch_cmd(self, event):
        """Displays a neofetch-like info card with account and system details."""
        if not event.is_self:
            return

        client = self.client
        manager = client.plugin_manager
        db = client.db

        # --- Gather data ---
        viewer_id = client.viewer_id
        device_id = client.device_id
        uptime_str = utils.format_uptime(client.uptime)
        prefix = manager.get_prefix()
        lang = client.i18n.get_lang()
        modules_count = len(manager.modules)
        commands_count = len(manager.command_registry)
        py_version = platform.python_version()
        os_info = f"{platform.system()} {platform.release()}"
        max_version = "26.5.10"

        # Memory usage (Linux: /proc/self/status, fallback: resource)
        memory = self._get_memory()

        # Database file size
        try:
            db_path = getattr(db, "path", None) or getattr(db, "filepath", None)
            db_size = utils.format_bytes(os.path.getsize(db_path)) if db_path else self.t("common.unknown")
        except Exception:
            db_size = self.t("common.unknown")

        # --- Build output ---
        sep = "━━━━━━━━━━━━━━━━━━"

        rows = [
            (self.t("fetch.user_id"),  str(viewer_id)),
            (self.t("fetch.device"),   f"{device_id[:12]}…"),
            (self.t("fetch.max_ver"),  max_version),
            (self.t("fetch.uptime"),   uptime_str),
            None,  # separator
            (self.t("fetch.modules"),  str(modules_count)),
            (self.t("fetch.commands"), str(commands_count)),
            (self.t("fetch.prefix"),   prefix),
            (self.t("fetch.lang"),     lang),
            None,  # separator
            (self.t("fetch.python"),   py_version),
            (self.t("fetch.platform"), os_info),
            (self.t("fetch.memory"),   memory),
            (self.t("fetch.db_size"),  db_size),
        ]

        # Align values into two columns
        label_width = max(len(r[0]) for r in rows if r is not None)

        lines = [f"⬡ {self.t('fetch.title')}", sep]
        for row in rows:
            if row is None:
                lines.append(sep)
            else:
                label, value = row
                lines.append(f"{label.ljust(label_width)}  ⟩  {value}")

        text = "\n".join(lines)

        # If logo is defined, merge logo lines with info lines side-by-side
        if LOGO:
            text = self._merge_logo(LOGO, lines)

        await event.edit(text)

    # ------------------------------------------------------------------
    @staticmethod
    def _get_memory():
        """Best-effort RSS reading."""
        # Try Linux /proc first (most accurate, in bytes)
        try:
            with open("/proc/self/status", "r") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        kb = int(line.split()[1])
                        return utils.format_bytes(kb * 1024)
        except Exception:
            pass

        # Fallback: resource module (macOS reports bytes, Linux reports KB)
        try:
            import resource
            raw = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            if platform.system() == "Darwin":
                return utils.format_bytes(raw)
            return utils.format_bytes(raw * 1024)
        except Exception:
            return "N/A"

    @staticmethod
    def _merge_logo(logo_text, info_lines, gap=3):
        """Places logo on the left and info lines on the right, neofetch-style."""
        logo_lines = logo_text.splitlines()
        logo_width = max(len(l) for l in logo_lines) if logo_lines else 0
        height = max(len(logo_lines), len(info_lines))
        merged = []
        for i in range(height):
            left = logo_lines[i] if i < len(logo_lines) else ""
            right = info_lines[i] if i < len(info_lines) else ""
            merged.append(f"{left.ljust(logo_width)}{' ' * gap}{right}")
        return "\n".join(merged)
