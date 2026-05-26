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

    @command(name="settings", prefix=".")
    async def settings_cmd(self, event):
        """Lists all active userbot settings. Usage: .settings"""
        if not event.is_self:
            return

        prefix = self.client.plugin_manager.get_prefix()
        lang = self.client.i18n.get_lang()
        spam_delay = self.db.get(SETTINGS_NS, "spam_delay", 0.1)

        await event.edit(
            "⚙️ **Настройки Юзербота**\n\n"
            f"- **Префикс (prefix)**: `{prefix}`\n"
            f"- **Язык (lang)**: `{lang}`\n"
            f"- **Задержка спама (spam_delay)**: `{spam_delay}s`"
        )

    @command(name="set", prefix=".")
    async def set_cmd(self, event):
        """Sets a database setting. Usage: .set <key> <value>"""
        if not event.is_self:
            return

        parts = event.args
        if len(parts) < 2:
            await event.edit("❌ Использование: .set <spam_delay|prefix> <значение>")
            return

        key = parts[0].lower()
        val_str = parts[1]

        if key == "spam_delay":
            try:
                val = float(val_str)
                if val < 0:
                    raise ValueError
            except ValueError:
                await event.edit("❌ spam_delay должен быть положительным числом.")
                return
            self.db.set(SETTINGS_NS, "spam_delay", val)
            await event.edit(f"✅ Параметр `spam_delay` успешно установлен на {val} сек.")
        elif key == "prefix":
            if len(val_str) != 1:
                await event.edit("❌ Префикс должен состоять ровно из 1 символа.")
                return
            self.client.plugin_manager.set_prefix(val_str)
            self.client.plugin_manager.rebuild_registry()
            await event.edit(f"✅ Префикс команд успешно изменён на `{val_str}`")
        else:
            await event.edit(f"❌ Неизвестный параметр: `{key}`. Доступные: spam_delay, prefix")

    @command(name="folders", prefix=".")
    async def folders_cmd(self, event):
        """View or manage your MAX custom chat folders. Usage: .folders [create|delete] [title|id]"""
        if not event.is_self:
            return

        args = event.args
        if not args:
            await event.edit("⏳ Получаю список ваших папок в MAX...")
            try:
                folders = await self.client.sync_folder_entities(0)
                if not folders:
                    await event.edit("📁 **Папки MAX**\nУ вас нет настроенных папок чатов.")
                    return

                lines = ["📁 **Ваши папки в MAX**:\n"]
                for folder in folders:
                    folder_id = folder.id
                    title = folder.title or "Без названия"
                    include_count = len(folder.included_chat_ids)
                    lines.append(f"- **{title}** (ID: `{folder_id}`) — `{include_count}` чатов")
                await event.edit("\n".join(lines))
            except Exception as e:
                await event.edit(f"❌ Не удалось получить папки: {e}")
            return

        subcmd = args[0].lower()
        if subcmd == "create":
            if len(args) < 2:
                await event.edit("❌ Использование: .folders create <название>")
                return
            title = " ".join(args[1:])
            await event.edit(f"⏳ Создаю папку `{title}` в MAX...")
            try:
                import uuid
                folder_id = str(uuid.uuid4())[:8]
                await self.client.create_update_folder(folder_id, title)
                await event.edit(f"✅ Папка `{title}` (ID: `{folder_id}`) успешно создана в вашем приложении MAX!")
            except Exception as e:
                await event.edit(f"❌ Не удалось создать папку: {e}")
        elif subcmd == "delete":
            if len(args) < 2:
                await event.edit("❌ Использование: .folders delete <id_папки>")
                return
            folder_id = args[1]
            await event.edit(f"⏳ Удаляю папку `{folder_id}` из MAX...")
            try:
                await self.client.delete_folders([folder_id])
                await event.edit(f"✅ Папка `{folder_id}` успешно удалена из вашего приложения MAX!")
            except Exception as e:
                await event.edit(f"❌ Не удалось удалить папку: {e}")
        else:
            await event.edit("❌ Неизвестная подкоманда. Использование: .folders [create|delete] [название|id]")

    @command(name="maxdel", prefix=".")
    async def maxdel_cmd(self, event):
        """View or schedule MAX account deletion. Usage: .maxdel [schedule|cancel]"""
        if not event.is_self:
            return

        args = event.args
        if not args:
            await event.edit("⏳ Получаю информацию об удалении аккаунта MAX...")
            try:
                resp = await self.client.get_account_deletion_time()
                timer = resp.get("deleteTime")
                if timer:
                    await event.edit(f"⚠️ **Удаление аккаунта MAX**\nВаш аккаунт запланирован к удалению в: `{timer}`")
                else:
                    await event.edit("✅ **Удаление аккаунта MAX**\nАвтоматическое удаление аккаунта не запланировано.")
            except Exception as e:
                await event.edit(f"❌ Не удалось получить данные: {e}")
            return

        subcmd = args[0].lower()
        if subcmd == "schedule":
            await event.edit("⏳ Планирую автоматическое удаление аккаунта MAX...")
            try:
                await self.client.request_account_deletion(delete=True)
                await event.edit("⚠️ **Аккаунт MAX запланирован к удалению!**\nВы можете отменить это действие с помощью `.maxdel cancel`.")
            except Exception as e:
                await event.edit(f"❌ Не удалось запланировать удаление: {e}")
        elif subcmd == "cancel":
            await event.edit("⏳ Отменяю запланированное удаление аккаунта MAX...")
            try:
                await self.client.request_account_deletion(delete=False)
                await event.edit("✅ **Удаление аккаунта MAX успешно отменено!** ваш профиль в полной безопасности.")
            except Exception as e:
                await event.edit(f"❌ Не удалось отменить удаление: {e}")

    @command(name="profile", prefix=".")
    async def profile_cmd(self, event):
        """View or manage your MAX profile details.
        Usage:
          .profile - View current profile details.
          .profile name <first_name> [last_name] - Update first and last names.
          .profile bio <description> - Update profile bio/description.
          .profile username <username> - Update username/link.
          .profile avatar <url_or_path> - Update profile picture from url, local file path, or by replying to a photo message.
        """
        if not event.is_self:
            return

        import maxlib.media

        prefix = self.client.plugin_manager.get_prefix()
        args = event.args

        if not args:
            await event.edit(f"⏳ {self.t('profile.fetching')}")
            try:
                users = await self.client.get_user_entities([self.client.viewer_id])
                if not users:
                    await event.edit("❌ Profile not found.")
                    return
                user = users[0]
                first_name = user.first_name
                last_name = user.last_name
                username = user.link or ""
                bio = user.bio

                response = (
                    "👤 **Ваш профиль MAX**\n\n"
                    if self.client.i18n.get_lang() == "ru"
                    else "👤 **Your MAX Profile**\n\n"
                )
                response += f"- **Имя**: {first_name}\n" if self.client.i18n.get_lang() == "ru" else f"- **First Name**: {first_name}\n"
                response += f"- **Фамилия**: {last_name}\n" if self.client.i18n.get_lang() == "ru" else f"- **Last Name**: {last_name}\n"
                response += f"- **Имя пользователя**: @{username}\n" if self.client.i18n.get_lang() == "ru" else f"- **Username**: @{username}\n"
                response += f"- **О себе**: {bio}\n" if self.client.i18n.get_lang() == "ru" else f"- **Bio**: {bio}\n"

                await event.edit(response)
            except Exception as e:
                await event.edit(f"❌ Error: {e}")
            return

        subcmd = args[0].lower()

        if subcmd == "name":
            if len(args) < 2:
                usage = (
                    f"❌ Использование: {prefix}profile name <имя> [фамилия]"
                    if self.client.i18n.get_lang() == "ru"
                    else f"❌ Usage: {prefix}profile name <first_name> [last_name]"
                )
                await event.edit(usage)
                return
            first_name = args[1]
            last_name = " ".join(args[2:]) if len(args) > 2 else ""
            await event.edit(f"⏳ {self.t('profile.updating')}")
            try:
                await self.client.update_profile(first_name=first_name, last_name=last_name)
                await event.edit(f"✅ {self.t('profile.updated')}")
            except Exception as e:
                await event.edit(f"❌ Error: {e}")

        elif subcmd in {"bio", "desc", "description"}:
            parts = event.args_raw.split(maxsplit=1)
            bio_text = parts[1].strip() if len(parts) > 1 else ""
            await event.edit(f"⏳ {self.t('profile.updating')}")
            try:
                await self.client.update_profile(bio=bio_text)
                await event.edit(f"✅ {self.t('profile.updated')}")
            except Exception as e:
                await event.edit(f"❌ Error: {e}")

        elif subcmd in {"username", "link"}:
            if len(args) < 2:
                usage = (
                    f"❌ Использование: {prefix}profile username <юзернейм>"
                    if self.client.i18n.get_lang() == "ru"
                    else f"❌ Usage: {prefix}profile username <username>"
                )
                await event.edit(usage)
                return
            username = args[1].strip()
            await event.edit(f"⏳ {self.t('profile.updating')}")
            try:
                await self.client.update_profile(username=username)
                await event.edit(f"✅ {self.t('profile.updated')}")
            except Exception as e:
                await event.edit(f"❌ Error: {e}")

        elif subcmd in {"avatar", "photo", "pic"}:
            if len(args) > 1 and args[1].lower() in {"clear", "remove", "delete", "-"}:
                await event.edit(f"⏳ {self.t('profile.avatar_updating')}")
                try:
                    await self.client.update_profile(avatar_type="PRESET_AVATAR")
                    await event.edit(f"✅ {self.t('profile.avatar_updated')}")
                except Exception as e:
                    await event.edit(f"❌ Error: {e}")
                return

            file_bytes = None
            filename = "avatar.jpg"

            replied = event.replied_message
            if replied:
                attachment = maxlib.media.supported_download_attachment_from_message(replied)
                if attachment is not None:
                    await event.edit(f"⏳ {self.t('profile.avatar_updating')}")
                    try:
                        file_bytes, filename = await self.client.download_attachment_content(
                            attachment=attachment,
                            chat_id=event.chat_id,
                            message_id=event.reply_msg_id,
                        )
                    except Exception as e:
                        await event.edit(f"❌ Error downloading replied attachment: {e}")
                        return

            if file_bytes is None:
                if len(args) < 2:
                    usage = (
                        f"❌ Использование: {prefix}profile avatar <ссылка_или_путь>"
                        if self.client.i18n.get_lang() == "ru"
                        else f"❌ Usage: {prefix}profile avatar <url_or_filepath>"
                    )
                    await event.edit(usage)
                    return
                parts = event.args_raw.split(maxsplit=1)
                target = parts[1].strip() if len(parts) > 1 else ""
                if not target:
                    usage = (
                        f"❌ Использование: {prefix}profile avatar <ссылка_или_путь>"
                        if self.client.i18n.get_lang() == "ru"
                        else f"❌ Usage: {prefix}profile avatar <url_or_filepath>"
                    )
                    await event.edit(usage)
                    return
                await event.edit(f"⏳ {self.t('profile.avatar_updating')}")
                try:
                    file_bytes, filename = await maxlib.media.fetch_media_source(target)
                except Exception as e:
                    await event.edit(f"❌ Error fetching media source: {e}")
                    return

            try:
                await self.client.update_avatar(file_bytes, filename)
                await event.edit(f"✅ {self.t('profile.avatar_updated')}")
            except Exception as e:
                await event.edit(f"❌ Error: {e}")

        elif subcmd == "raw":
            await event.edit(f"⏳ {self.t('profile.fetching')}")
            try:
                users = await self.client.get_user_entities([self.client.viewer_id])
                if not users:
                    await event.edit("❌ Profile not found.")
                    return
                user = users[0]
                import json
                raw_json = json.dumps(user.raw, indent=2, ensure_ascii=False)
                await event.edit(f"👤 **Raw Profile JSON**:\n```json\n{raw_json}\n```")
            except Exception as e:
                await event.edit(f"❌ Error: {e}")

        else:
            usage = (
                f"ℹ️ **Доступные команды**:\n"
                f"- `{prefix}profile` — просмотр профиля\n"
                f"- `{prefix}profile name <имя> [фамилия]` — изменить имя\n"
                f"- `{prefix}profile bio <о себе>` — изменить описание\n"
                f"- `{prefix}profile username <юзернейм>` — изменить ссылку\n"
                f"- `{prefix}profile avatar <ссылка/путь>` (или ответ на фото) — обновить аватар\n"
                f"- `{prefix}profile avatar clear` — сбросить аватар\n"
                f"- `{prefix}profile raw` — просмотр сырых данных JSON"
                if self.client.i18n.get_lang() == "ru"
                else f"ℹ️ **Available commands**:\n"
                     f"- `{prefix}profile` — view profile\n"
                     f"- `{prefix}profile name <first> [last]` — change name\n"
                     f"- `{prefix}profile bio <text>` — change description\n"
                     f"- `{prefix}profile username <link>` — change username\n"
                     f"- `{prefix}profile avatar <url/path>` (or reply) — update avatar\n"
                     f"- `{prefix}profile avatar clear` — reset avatar\n"
                     f"- `{prefix}profile raw` — view raw JSON data"
            )
            await event.edit(usage)
