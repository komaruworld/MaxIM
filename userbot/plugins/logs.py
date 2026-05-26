from userbot import utils
from userbot.logging_utils import clear_logs, format_logs
from userbot.manager import Module, command


class LogsModule(Module):
    """Inspect in-memory runtime logs."""

    @command(name="logs", prefix=".")
    async def logs_cmd(self, event):
        """[level] [limit] - show captured logs."""
        if not event.is_self:
            return

        level = event.args[0] if event.args else "INFO"
        try:
            limit = int(event.args[1]) if len(event.args) > 1 else 60
        except ValueError:
            limit = 60

        text = format_logs(level=level, limit=max(1, min(limit, 200)))
        if text == "No logs captured.":
            text = self.t("logs.empty")
        await event.edit(self.t("logs.title") + "\n<code>" + utils.escape_html(utils.truncate(text, 3500)) + "</code>")

    @command(name="clearlogs", prefix=".")
    async def clearlogs_cmd(self, event):
        """Clear captured logs."""
        if not event.is_self:
            return

        clear_logs()
        await event.edit(self.t("logs.cleared"))
