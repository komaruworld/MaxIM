from userbot import utils
from userbot.manager import Module, SETTINGS_NS, command


class SettingsModule(Module):
    """Minimal runtime controls."""

    @command(name="info", prefix=".")
    async def info_cmd(self, event):
        """Show compact userbot runtime info."""
        if not event.is_self:
            return

        manager = self.client.plugin_manager
        await event.edit(
            f"<b>{self.t('info.title')}</b>\n"
            f"{self.t('info.prefix')}: <code>{utils.escape_html(manager.get_prefix())}</code>\n"
            f"{self.t('info.lang')}: <code>{utils.escape_html(self.client.i18n.get_lang())}</code>\n"
            f"{self.t('info.modules')}: <code>{len(manager.modules)}</code>\n"
            f"{self.t('info.commands')}: <code>{len(manager.command_registry)}</code>\n"
            f"{self.t('info.uptime')}: <code>{utils.format_uptime(self.client.uptime)}</code>"
        )

    @command(name="lang", prefix=".")
    async def lang_cmd(self, event):
        """ru|en - switch interface language."""
        if not event.is_self:
            return

        manager = self.client.plugin_manager
        prefix = manager.get_prefix()
        available = ", ".join(self.client.i18n.available())

        if not event.args:
            await event.edit(
                self.t(
                    "lang.current",
                    lang=utils.escape_html(self.client.i18n.get_lang()),
                    available=utils.escape_html(available),
                )
                + "\n"
                + self.t("lang.usage", prefix=utils.escape_html(prefix))
            )
            return

        lang = event.args[0].lower()
        if not self.client.i18n.set_lang(lang):
            await event.edit(
                self.t(
                    "lang.unsupported",
                    lang=utils.escape_html(lang),
                    available=utils.escape_html(available),
                )
            )
            return

        await event.edit(self.t("lang.saved", lang=utils.escape_html(lang)))

    @command(name="setprefix", prefix=".")
    async def setprefix_cmd(self, event):
        """<prefix> - change command prefix."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit(self.t("settings.prefix_specify"))
            return

        manager = self.client.plugin_manager
        old_prefix = manager.get_prefix()
        new_prefix = event.args[0]
        manager.set_prefix(new_prefix)
        await event.edit(
            self.t("settings.prefix_updated")
            + "\n"
            + f"{self.t('settings.prefix_old')}: <code>{utils.escape_html(old_prefix)}</code>\n"
            + f"{self.t('settings.prefix_new')}: <code>{utils.escape_html(new_prefix)}</code>"
        )

    @command(name="aliases", prefix=".")
    async def aliases_cmd(self, event):
        """Show command aliases."""
        if not event.is_self:
            return

        aliases = self.client.plugin_manager.aliases
        if not aliases:
            await event.edit(self.t("aliases.empty"))
            return

        lines = [self.t("aliases.title")]
        for alias, target in sorted(aliases.items()):
            lines.append(
                f"<code>{utils.escape_html(alias)}</code> -> <code>{utils.escape_html(target)}</code>"
            )
        await event.edit("\n".join(lines))

    @command(name="addalias", prefix=".")
    async def addalias_cmd(self, event):
        """<alias> <command> - create an alias."""
        if not event.is_self:
            return

        raw = event.args_raw
        prefix = self.client.plugin_manager.get_prefix()
        if not raw:
            await event.edit(self.t("aliases.usage_add", prefix=utils.escape_html(prefix)))
            return

        added = []
        failed = []
        for line in raw.splitlines():
            parts = line.strip().split(maxsplit=1)
            if len(parts) < 2:
                failed.append(line)
                continue
            alias, target = parts
            if self.client.plugin_manager.add_alias(alias, target):
                added.append((alias, target))
            else:
                failed.append(line)

        response = [self.t("aliases.title")]
        if added:
            response.append(
                self.t("aliases.added")
                + "\n"
                + "\n".join(
                    f"- <code>{utils.escape_html(alias)}</code> -> <code>{utils.escape_html(target)}</code>"
                    for alias, target in added
                )
            )
        if failed:
            response.append(
                self.t("aliases.failed")
                + "\n"
                + "\n".join(f"- <code>{utils.escape_html(item)}</code>" for item in failed)
            )
        await event.edit("\n\n".join(response))

    @command(name="delalias", prefix=".")
    async def delalias_cmd(self, event):
        """<alias> or -c - remove aliases."""
        if not event.is_self:
            return

        raw = event.args_raw.strip()
        prefix = self.client.plugin_manager.get_prefix()
        if not raw:
            await event.edit(self.t("aliases.usage_del", prefix=utils.escape_html(prefix)))
            return

        if raw in {"-c", "--clear"}:
            self.client.plugin_manager.aliases.clear()
            self.db.set(SETTINGS_NS, "aliases", {})
            self.client.plugin_manager.rebuild_registry()
            await event.edit(self.t("aliases.cleared"))
            return

        removed = []
        missed = []
        for item in raw.replace(",", " ").split():
            if self.client.plugin_manager.remove_alias(item):
                removed.append(item)
            else:
                missed.append(item)

        lines = [self.t("aliases.title")]
        if removed:
            lines.append(self.t("aliases.removed", items=", ".join(map(utils.escape_html, removed))))
        if missed:
            lines.append(self.t("aliases.not_found", items=", ".join(map(utils.escape_html, missed))))
        await event.edit("\n".join(lines))

    @command(name="blacklist", prefix=".")
    async def blacklist_cmd(self, event):
        """[chat_id] - ignore commands in a chat."""
        if not event.is_self:
            return

        target = event.args[0] if event.args else str(event.chat_id)
        current = [str(item) for item in self.db.get(SETTINGS_NS, "blacklist_chats", [])]
        if target not in current:
            current.append(target)
            self.db.set(SETTINGS_NS, "blacklist_chats", current)
        await event.edit(self.t("settings.blacklist_chat", target=utils.escape_html(target)))

    @command(name="unblacklist", prefix=".")
    async def unblacklist_cmd(self, event):
        """[chat_id] - stop ignoring commands in a chat."""
        if not event.is_self:
            return

        target = event.args[0] if event.args else str(event.chat_id)
        current = [str(item) for item in self.db.get(SETTINGS_NS, "blacklist_chats", [])]
        self.db.set(SETTINGS_NS, "blacklist_chats", [item for item in current if item != target])
        await event.edit(self.t("settings.unblacklist_chat", target=utils.escape_html(target)))

    @command(name="blacklistuser", prefix=".")
    async def blacklistuser_cmd(self, event):
        """<user_id> - ignore commands from a user."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit(
                self.t(
                    "settings.usage_blacklist_user",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return
        target = event.args[0]
        current = [str(item) for item in self.db.get(SETTINGS_NS, "blacklist_users", [])]
        if target not in current:
            current.append(target)
            self.db.set(SETTINGS_NS, "blacklist_users", current)
        await event.edit(self.t("settings.blacklist_user", target=utils.escape_html(target)))

    @command(name="unblacklistuser", prefix=".")
    async def unblacklistuser_cmd(self, event):
        """<user_id> - stop ignoring commands from a user."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit(
                self.t(
                    "settings.usage_unblacklist_user",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return
        target = event.args[0]
        current = [str(item) for item in self.db.get(SETTINGS_NS, "blacklist_users", [])]
        self.db.set(SETTINGS_NS, "blacklist_users", [item for item in current if item != target])
        await event.edit(self.t("settings.unblacklist_user", target=utils.escape_html(target)))

    @command(name="togglemod", prefix=".")
    async def togglemod_cmd(self, event):
        """<module> - enable or disable a module."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit(
                self.t(
                    "settings.usage_togglemod",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return
        state, target = self.client.plugin_manager.toggle_module(event.args[0])
        if state is None:
            await event.edit(self.t("common.command_not_found"))
            return
        await event.edit(
            self.t(
                "settings.module_toggled",
                state=self.t("common.disabled" if state else "common.enabled"),
                target=utils.escape_html(target),
            )
        )

    @command(name="togglecmd", prefix=".")
    async def togglecmd_cmd(self, event):
        """<command> or <module> <command> - enable or disable a command."""
        if not event.is_self:
            return

        args = event.args
        if not args:
            await event.edit(
                self.t(
                    "settings.usage_togglecmd",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return

        if len(args) == 1:
            state, target = self.client.plugin_manager.toggle_command(args[0])
        else:
            state, target = self.client.plugin_manager.toggle_command(args[0], args[1])

        if state is None:
            key = (
                "common.command_not_in_module"
                if target == "Command not found in module."
                else "common.command_not_found"
            )
            await event.edit(self.t(key))
            return
        await event.edit(
            self.t(
                "settings.command_toggled",
                state=self.t("common.disabled" if state else "common.enabled"),
                target=utils.escape_html(target),
            )
        )

    @command(name="clearmodule", prefix=".")
    async def clearmodule_cmd(self, event):
        """<module> - clear DB entries and disabled flags for a module."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit(
                self.t(
                    "settings.usage_clearmodule",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return

        module = self.client.plugin_manager.lookup(event.args[0])
        module_key = module.__class__.__name__ if module else event.args[0]
        self.db.delete(module_key)

        disabled_commands = self.db.get(SETTINGS_NS, "disabled_commands", {})
        disabled_commands.pop(module_key, None)
        self.db.set(SETTINGS_NS, "disabled_commands", disabled_commands)

        disabled_modules = self.db.get(SETTINGS_NS, "disabled_modules", [])
        self.db.set(
            SETTINGS_NS,
            "disabled_modules",
            [item for item in disabled_modules if item != module_key],
        )

        self.client.plugin_manager.rebuild_registry()
        await event.edit(self.t("settings.module_cleared", module=utils.escape_html(module_key)))

    @command(name="cleardb", prefix=".")
    async def cleardb_cmd(self, event):
        """Clear userbot database. Use --confirm."""
        if not event.is_self:
            return

        if "--confirm" not in event.args:
            await event.edit(
                self.t(
                    "settings.cleardb_confirm",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return

        self.db.clear()
        self.client.plugin_manager.aliases = {}
        self.client.plugin_manager.rebuild_registry()
        await event.edit(self.t("settings.database_cleared"))
