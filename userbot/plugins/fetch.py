import os
import platform
import subprocess

import maxlib.protocol
from userbot.manager import Module, command
from userbot import appearance
from userbot import utils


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
        max_version = maxlib.protocol.DEFAULT_APP_VERSION
        git_version = self._get_git_version()

        # Memory usage (Linux: /proc/self/status, fallback: resource)
        memory = self._get_memory()

        # Database file size
        try:
            db_path = getattr(db, "path", None) or getattr(db, "filepath", None)
            db_size = utils.format_bytes(os.path.getsize(db_path)) if db_path else self.t("common.unknown")
        except Exception:
            db_size = self.t("common.unknown")

        values = {
            "user_id": str(viewer_id),
            "device": f"{device_id[:12]}…",
            "max_version": max_version,
            "git": git_version,
            "uptime": uptime_str,
            "modules": str(modules_count),
            "commands": str(commands_count),
            "prefix": prefix,
            "lang": lang,
            "python": py_version,
            "platform": os_info,
            "memory": memory,
            "db_size": db_size,
        }
        rows = self._build_rows(values)
        label_width = max((len(label) for label, _ in rows if label is not None), default=0)

        lines = [
            appearance.FETCH_TITLE.format(title=self.t("fetch.title")),
            appearance.FETCH_SEPARATOR,
        ]
        for label, value in rows:
            if label is None:
                lines.append(appearance.FETCH_SEPARATOR)
                continue
            lines.append(
                appearance.FETCH_ROW_TEMPLATE.format(
                    label=label,
                    value=value,
                    label_width=label_width,
                )
            )

        text = "\n".join(lines)

        # If logo is defined, merge logo lines with info lines side-by-side
        if appearance.FETCH_LOGO:
            text = self._merge_logo(appearance.FETCH_LOGO, lines)

        await event.edit(text)

    # ------------------------------------------------------------------
    def _build_rows(self, values):
        """Builds fetch rows from the editable appearance config."""
        rows = []
        for key in appearance.FETCH_FIELD_ORDER:
            if key == "__sep__":
                rows.append((None, None))
                continue
            if key not in values:
                continue
            label = appearance.FETCH_LABELS.get(key)
            if label is None:
                label = self._default_fetch_label(key)
            rows.append((label, values[key]))
        return rows

    def _default_fetch_label(self, key):
        """Returns the localized default label for a fetch field."""
        i18n_keys = {
            "user_id": "fetch.user_id",
            "device": "fetch.device",
            "max_version": "fetch.max_ver",
            "uptime": "fetch.uptime",
            "modules": "fetch.modules",
            "commands": "fetch.commands",
            "prefix": "fetch.prefix",
            "lang": "fetch.lang",
            "python": "fetch.python",
            "platform": "fetch.platform",
            "memory": "fetch.memory",
            "db_size": "fetch.db_size",
        }
        return self.t(i18n_keys.get(key, key))

    # ------------------------------------------------------------------
    @staticmethod
    def _get_git_version():
        """Returns a compact branch@commit version string from git."""
        try:
            branch = subprocess.check_output(
                ["git", "branch", "--show-current"],
                cwd=utils.PROJECT_ROOT,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=2,
            ).strip()
            commit = subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=utils.PROJECT_ROOT,
                stderr=subprocess.DEVNULL,
                text=True,
                timeout=2,
            ).strip()
            dirty = subprocess.run(
                ["git", "diff", "--quiet"],
                cwd=utils.PROJECT_ROOT,
                stderr=subprocess.DEVNULL,
                timeout=2,
                check=False,
            ).returncode != 0
            if not branch:
                branch = "detached"
            suffix = " dirty" if dirty else ""
            return f"{branch}@{commit}{suffix}"
        except Exception:
            return "N/A"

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
