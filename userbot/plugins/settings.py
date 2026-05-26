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
            f"{self.t('info.title')}\n"
            f"{self.t('info.prefix')}: {manager.get_prefix()}\n"
            f"{self.t('info.lang')}: {self.client.i18n.get_lang()}\n"
            f"{self.t('info.modules')}: {len(manager.modules)}\n"
            f"{self.t('info.commands')}: {len(manager.command_registry)}\n"
            f"{self.t('info.uptime')}: {utils.format_uptime(self.client.uptime)}"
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
                    lang=self.client.i18n.get_lang(),
                    available=available,
                )
                + "\n"
                + self.t("lang.usage", prefix=prefix)
            )
            return

        lang = event.args[0].lower()
        if not self.client.i18n.set_lang(lang):
            await event.edit(
                self.t(
                    "lang.unsupported",
                    lang=lang,
                    available=available,
                )
            )
            return

        await event.edit(self.t("lang.saved", lang=lang))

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
            lines.append(f"{alias} -> {target}")
        await event.edit("\n".join(lines))

    @command(name="addalias", prefix=".")
    async def addalias_cmd(self, event):
        """alias command - create an alias."""
        if not event.is_self:
            return

        raw = event.args_raw
        prefix = self.client.plugin_manager.get_prefix()
        if not raw:
            await event.edit(self.t("aliases.usage_add", prefix=prefix))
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
                + "\n".join(f"- {alias} -> {target}" for alias, target in added)
            )
        if failed:
            response.append(
                self.t("aliases.failed")
                + "\n"
                + "\n".join(f"- {item}" for item in failed)
            )
        await event.edit("\n\n".join(response))

    @command(name="delalias", prefix=".")
    async def delalias_cmd(self, event):
        """alias or -c - remove aliases."""
        if not event.is_self:
            return

        raw = event.args_raw.strip()
        prefix = self.client.plugin_manager.get_prefix()
        if not raw:
            await event.edit(self.t("aliases.usage_del", prefix=prefix))
            return

        if raw in {"-c", "--clear"}:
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
            lines.append(self.t("aliases.removed", items=", ".join(removed)))
        if missed:
            lines.append(self.t("aliases.not_found", items=", ".join(missed)))
        await event.edit("\n".join(lines))
