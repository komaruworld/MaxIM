from userbot.manager import Module, command, SETTINGS_NS


def _first_doc_line(value):
    if not value:
        return ""
    return value.strip().splitlines()[0].strip()


class HelpModule(Module):
    """Provides a dynamic help directory of all loaded modules and commands."""

    def _translated_description(self, key, fallback=""):
        lang = self.client.i18n.get_lang()
        packs = self.client.i18n._packs
        value = packs.get(lang, {}).get(key)
        if value is None and lang != "ru":
            value = packs.get("en", {}).get(key)
        if value is None:
            value = fallback
        return _first_doc_line(value) or self.t("common.no_description")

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
                desc_key = f"help.desc.{target}"
                doc = self._translated_description(desc_key, method.__doc__)

                response = (
                    self.t("help.command", command=prefix + target)
                    + "\n"
                    + f"📝 {self.t('help.details')}: {doc}"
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

            desc_key = f"help.desc.{mod_name.lower()}"
            mod_doc = self._translated_description(desc_key, mod.__doc__)

            response_lines.append(
                f"📦 {mod_name} — {mod_doc}"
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
