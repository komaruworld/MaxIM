from userbot.manager import Module, command, SETTINGS_NS


HELP_GROUP_ORDER = ("system", "utils", "funny", "other")
HELP_GROUPS = {
    "system": {
        "title": "Системные",
        "description": "Команды управления юзерботом, модулями, настройками и диагностикой.",
        "aliases": {"system", "systems", "sys", "системные", "система"},
    },
    "utils": {
        "title": "Утилиты",
        "description": "Практичные команды для медиа, профилей, вычислений, статуса и проверки связи.",
        "aliases": {"utils", "util", "утилиты", "утилита"},
    },
    "funny": {
        "title": "Приколы",
        "description": "Развлекательные и быстрые команды для сообщений.",
        "aliases": {"funny", "fun", "фанни", "фан", "приколы", "прикол"},
    },
    "other": {
        "title": "Другое",
        "description": "Команды, которые не попали в основные модули help.",
        "aliases": {"other", "другое"},
    },
}
MODULE_CATEGORIES = {
    "HelpModule": "system",
    "SettingsModule": "system",
    "LoaderModule": "system",
    "LogsModule": "system",
    "EvalModule": "system",
    "FetchModule": "utils",
    "PingModule": "utils",
    "CalcModule": "utils",
    "MediaModule": "utils",
    "ReactionsModule": "funny",
    "SpamModule": "funny",
    "BurmaldaModule": "funny",
    "ReactBoomModule": "funny",
}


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

    def _module_name(self, module):
        return (
            getattr(module, "module_name", None)
            or getattr(module, "name", None)
            or module.__class__.__name__.replace("Module", "")
        )

    def _module_description(self, module):
        description = getattr(module, "module_description", None)
        if description:
            return _first_doc_line(description)

        mod_key = getattr(module, "module_key", None) or module.__class__.__name__.replace("Module", "").lower()
        return self._translated_description(f"help.desc.{mod_key}", module.__doc__)

    def _command_description(self, command_name, method):
        description = getattr(method, "command_description", None)
        if description:
            return _first_doc_line(description)
        return self._translated_description(f"help.desc.{command_name}", method.__doc__)

    def _module_category(self, module):
        return MODULE_CATEGORIES.get(module.__class__.__name__, "other")

    def _group_commands(self, group):
        manager = self.client.plugin_manager
        commands = []
        for module in manager.modules:
            if self._module_category(module) != group:
                continue
            for cmd_key, method in manager.command_registry.items():
                if method.__self__ == module:
                    commands.append(cmd_key)
        return sorted(commands)

    def _find_group(self, target):
        normalized_target = target.lower()
        for group, metadata in HELP_GROUPS.items():
            if normalized_target == metadata["title"].lower() or normalized_target in metadata["aliases"]:
                return group
        return None

    @command(name="help", prefix=".")
    async def help_cmd(self, event):
        if not event.is_self:
            return

        args = event.text.strip().split()
        manager = self.client.plugin_manager
        prefix = manager.get_prefix()

        # If a specific command help is requested, e.g. .help ping
        if len(args) > 1:
            target = " ".join(args[1:]).lower()
            if target.startswith(prefix):
                target = target[len(prefix):]

            full_cmd = f"{prefix}{target}"
            method = manager.command_registry.get(full_cmd)
            if method:
                doc = self._command_description(target, method)
                usage = getattr(method, "command_usage", None)

                response = (
                    self.t("help.command", command=prefix + target)
                    + "\n"
                    + f"📝 {self.t('help.details')}: {doc}"
                )
                if usage:
                    response += "\n" + f"💡 {usage}"
                await event.edit(response)
                return
            else:
                group = self._find_group(target)
                if group is not None:
                    metadata = HELP_GROUPS[group]
                    commands = self._group_commands(group)
                    response = f"📦 {metadata['title']}\n📝 {self.t('help.details')}: {metadata['description']}"
                    if commands:
                        response += "\n" + "Команды: " + ", ".join(commands)
                    await event.edit(response)
                    return

                module = self._find_module(target)
                if module is not None:
                    module_name = self._module_name(module)
                    module_doc = self._module_description(module)
                    mod_cmds = []
                    for cmd_key, command_method in manager.command_registry.items():
                        if command_method.__self__ == module:
                            mod_cmds.append(cmd_key)
                    response = f"📦 {module_name}\n📝 {self.t('help.details')}: {module_doc}"
                    if mod_cmds:
                        response += "\n" + "Команды: " + ", ".join(sorted(mod_cmds))
                    await event.edit(response)
                    return
                await event.edit(self.t("help.not_found", command=target))
                return

        # Standard .help: list all modules and their commands
        disabled_modules = self.db.get(SETTINGS_NS, "disabled_modules", [])

        response_lines = [self.t("help.title")]
        grouped_modules = {group: [] for group in HELP_GROUP_ORDER}

        for mod in manager.modules:
            mod_class = mod.__class__.__name__
            if mod_class in disabled_modules:
                continue
            category = self._module_category(mod)
            mod_cmds = []
            for cmd_key, method in manager.command_registry.items():
                if method.__self__ == mod:
                    mod_cmds.append(cmd_key)
            grouped_modules.setdefault(category, []).append((mod, sorted(mod_cmds)))

        for group in HELP_GROUP_ORDER:
            modules = grouped_modules.get(group) or []
            if not modules:
                continue
            response_lines.append("")
            response_lines.append(f"📦 {HELP_GROUPS[group]['title']}")
            category_cmds = []
            for _, mod_cmds in modules:
                category_cmds.extend(mod_cmds)
            if category_cmds:
                response_lines.append("  • " + ", ".join(sorted(category_cmds)))

        await event.edit("\n".join(response_lines).strip())

    def _find_module(self, target):
        normalized_target = target.lower()
        for module in self.client.plugin_manager.modules:
            names = {
                self._module_name(module).lower(),
                module.__class__.__name__.lower(),
                module.__class__.__name__.lower().removesuffix("module"),
            }
            if normalized_target in names:
                return module
        return None
