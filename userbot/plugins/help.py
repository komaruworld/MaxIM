from userbot import utils
from userbot.manager import Module, command, SETTINGS_NS

class HelpModule(Module):
    """Provides a dynamic help directory of all loaded modules and commands."""
    @command(name="help", prefix=".")
    async def help_cmd(self, event):
        if not event.is_self:
            return

        args = event.text.strip().split()
        manager = self.client.plugin_manager
        prefix = manager.get_prefix()

        # If a specific command help is requested, e.g. .help ping
        if len(args) > 1:
            target = args[1].lower()
            if target.startswith(prefix):
                target = target[len(prefix):]

            full_cmd = f"{prefix}{target}"
            method = manager.command_registry.get(full_cmd)
            if method:
                doc = method.__doc__ or self.t("common.no_description")
                response = (
                    self.t("help.command", command=prefix + target)
                    + "\n"
                    + f"📝 {self.t('help.details')}: {doc.strip()}"
                )
                await event.edit(response)
                return
            else:
                await event.edit(self.t("help.not_found", command=target))
                return

        # Standard .help: list all modules and their commands
        disabled_modules = self.db.get(SETTINGS_NS, "disabled_modules", [])

        response_lines = [self.t("help.title") + "\n"]

        for mod in manager.modules:
            mod_class = mod.__class__.__name__
            if mod_class in disabled_modules:
                continue
            mod_name = mod_class.replace("Module", "")
            mod_doc = mod.__doc__ or self.t("common.no_description")
            response_lines.append(
                f"📦 {mod_name} — {mod_doc.strip()}"
            )

            # Find commands registered by this module
            mod_cmds = []
            for cmd_key, method in manager.command_registry.items():
                if method.__self__ == mod:
                    mod_cmds.append(cmd_key)

            if mod_cmds:
                response_lines.append("  • " + ", ".join(sorted(mod_cmds)))
            response_lines.append("") # Spacer

        await event.edit("\n".join(response_lines).strip())
