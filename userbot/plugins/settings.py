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
            "<b>Userbot</b>\n"
            f"Prefix: <code>{utils.escape_html(manager.get_prefix())}</code>\n"
            f"Modules: <code>{len(manager.modules)}</code>\n"
            f"Commands: <code>{len(manager.command_registry)}</code>\n"
            f"Uptime: <code>{utils.format_uptime(self.client.uptime)}</code>"
        )

    @command(name="setprefix", prefix=".")
    async def setprefix_cmd(self, event):
        """<prefix> - change command prefix."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit("Specify a new prefix.")
            return

        manager = self.client.plugin_manager
        old_prefix = manager.get_prefix()
        new_prefix = event.args[0]
        manager.set_prefix(new_prefix)
        await event.edit(
            "<b>Prefix updated</b>\n"
            f"Old: <code>{utils.escape_html(old_prefix)}</code>\n"
            f"New: <code>{utils.escape_html(new_prefix)}</code>"
        )

    @command(name="aliases", prefix=".")
    async def aliases_cmd(self, event):
        """Show command aliases."""
        if not event.is_self:
            return

        aliases = self.client.plugin_manager.aliases
        if not aliases:
            await event.edit("<b>Aliases</b>\nNo aliases configured.")
            return

        lines = ["<b>Aliases</b>"]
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
        if not raw:
            await event.edit("Usage: <code>.addalias p ping</code>")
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

        response = ["<b>Aliases</b>"]
        if added:
            response.append(
                "Added:\n"
                + "\n".join(
                    f"- <code>{utils.escape_html(alias)}</code> -> <code>{utils.escape_html(target)}</code>"
                    for alias, target in added
                )
            )
        if failed:
            response.append(
                "Failed:\n"
                + "\n".join(f"- <code>{utils.escape_html(item)}</code>" for item in failed)
            )
        await event.edit("\n\n".join(response))

    @command(name="delalias", prefix=".")
    async def delalias_cmd(self, event):
        """<alias> or -c - remove aliases."""
        if not event.is_self:
            return

        raw = event.args_raw.strip()
        if not raw:
            await event.edit("Usage: <code>.delalias p</code>")
            return

        if raw in {"-c", "--clear"}:
            self.client.plugin_manager.aliases.clear()
            self.db.set(SETTINGS_NS, "aliases", {})
            self.client.plugin_manager.rebuild_registry()
            await event.edit("All aliases cleared.")
            return

        removed = []
        missed = []
        for item in raw.replace(",", " ").split():
            if self.client.plugin_manager.remove_alias(item):
                removed.append(item)
            else:
                missed.append(item)

        lines = ["<b>Aliases</b>"]
        if removed:
            lines.append("Removed: <code>" + ", ".join(map(utils.escape_html, removed)) + "</code>")
        if missed:
            lines.append("Not found: <code>" + ", ".join(map(utils.escape_html, missed)) + "</code>")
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
        await event.edit(f"Chat <code>{utils.escape_html(target)}</code> blacklisted.")

    @command(name="unblacklist", prefix=".")
    async def unblacklist_cmd(self, event):
        """[chat_id] - stop ignoring commands in a chat."""
        if not event.is_self:
            return

        target = event.args[0] if event.args else str(event.chat_id)
        current = [str(item) for item in self.db.get(SETTINGS_NS, "blacklist_chats", [])]
        self.db.set(SETTINGS_NS, "blacklist_chats", [item for item in current if item != target])
        await event.edit(f"Chat <code>{utils.escape_html(target)}</code> unblacklisted.")

    @command(name="blacklistuser", prefix=".")
    async def blacklistuser_cmd(self, event):
        """<user_id> - ignore commands from a user."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit("Usage: <code>.blacklistuser &lt;user_id&gt;</code>")
            return
        target = event.args[0]
        current = [str(item) for item in self.db.get(SETTINGS_NS, "blacklist_users", [])]
        if target not in current:
            current.append(target)
            self.db.set(SETTINGS_NS, "blacklist_users", current)
        await event.edit(f"User <code>{utils.escape_html(target)}</code> blacklisted.")

    @command(name="unblacklistuser", prefix=".")
    async def unblacklistuser_cmd(self, event):
        """<user_id> - stop ignoring commands from a user."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit("Usage: <code>.unblacklistuser &lt;user_id&gt;</code>")
            return
        target = event.args[0]
        current = [str(item) for item in self.db.get(SETTINGS_NS, "blacklist_users", [])]
        self.db.set(SETTINGS_NS, "blacklist_users", [item for item in current if item != target])
        await event.edit(f"User <code>{utils.escape_html(target)}</code> unblacklisted.")

    @command(name="togglemod", prefix=".")
    async def togglemod_cmd(self, event):
        """<module> - enable or disable a module."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit("Usage: <code>.togglemod &lt;module&gt;</code>")
            return
        state, target = self.client.plugin_manager.toggle_module(event.args[0])
        if state is None:
            await event.edit(utils.escape_html(target))
            return
        await event.edit(
            f"{'Disabled' if state else 'Enabled'} module <code>{utils.escape_html(target)}</code>."
        )

    @command(name="togglecmd", prefix=".")
    async def togglecmd_cmd(self, event):
        """<command> or <module> <command> - enable or disable a command."""
        if not event.is_self:
            return

        args = event.args
        if not args:
            await event.edit("Usage: <code>.togglecmd ping</code>")
            return

        if len(args) == 1:
            state, target = self.client.plugin_manager.toggle_command(args[0])
        else:
            state, target = self.client.plugin_manager.toggle_command(args[0], args[1])

        if state is None:
            await event.edit(utils.escape_html(target))
            return
        await event.edit(
            f"{'Disabled' if state else 'Enabled'} command <code>{utils.escape_html(target)}</code>."
        )

    @command(name="clearmodule", prefix=".")
    async def clearmodule_cmd(self, event):
        """<module> - clear DB entries and disabled flags for a module."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit("Usage: <code>.clearmodule &lt;module&gt;</code>")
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
        await event.edit(f"Cleared module <code>{utils.escape_html(module_key)}</code>.")

    @command(name="cleardb", prefix=".")
    async def cleardb_cmd(self, event):
        """Clear userbot database. Use --confirm."""
        if not event.is_self:
            return

        if "--confirm" not in event.args:
            await event.edit("Use <code>.cleardb --confirm</code> to clear the DB.")
            return

        self.db.clear()
        self.client.plugin_manager.aliases = {}
        self.client.plugin_manager.rebuild_registry()
        await event.edit("Database cleared.")
