import secrets

from userbot import appearance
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

    @command(name="settings", prefix=".", aliases=["cfg", "config"])
    async def settings_cmd(self, event):
        """Shows the settings menu. Reply with a number to select a section."""
        if not event.is_self:
            return

        args = event.args
        if args and args[0].lower() in {"list", "show", "status"}:
            await self._show_settings_status(event)
            return

        await self._show_settings_menu(event)

    async def handle_message(self, event):
        """Handles numeric replies by updating the active settings menu."""
        if not event.is_self:
            return False

        if await self._handle_ping_template_command(event):
            return True

        if not event.reply_msg_id:
            return False

        menu = self.db.get(SETTINGS_NS, "settings_menu", {})
        if not isinstance(menu, dict):
            return False
        if str(menu.get("chat_id")) != str(event.chat_id):
            return False
        if str(menu.get("message_id")) != str(event.reply_msg_id):
            return False

        choice = event.text.strip()
        if choice not in self._settings_menu_sections():
            return False

        await self.client.edit_message(
            event.chat_id,
            menu["message_id"],
            self._settings_menu_sections()[choice](),
        )
        try:
            await self.client.delete_messages(event.chat_id, [event.message_id])
        except Exception:
            pass
        return True

    async def _show_settings_menu(self, event):
        prefix = self.client.plugin_manager.get_prefix()
        await event.edit(
            "⚙️ **Настройки юзербота**\n\n"
            "Ответь на это сообщение номером раздела:\n\n"
            "1. Основные настройки\n"
            "2. Язык\n"
            "3. Префикс команд\n"
            "4. Спам/задержки\n"
            "5. Кастомизация .fetch\n"
            "6. Кастомизация .ping\n"
            "7. Алиасы\n"
            "8. Текущий статус\n\n"
            f"Например: reply `5`\n"
            f"Быстрый статус: `{prefix}settings list`"
        )
        self.db.set(
            SETTINGS_NS,
            "settings_menu",
            {"chat_id": str(event.chat_id), "message_id": str(event.message_id)},
        )

    async def _show_settings_status(self, event):
        prefix = self.client.plugin_manager.get_prefix()
        lang = self.client.i18n.get_lang()
        spam_delay = self.db.get(SETTINGS_NS, "spam_delay", 0.1)

        await event.edit(
            "⚙️ **Настройки Юзербота**\n\n"
            f"- **Префикс (prefix)**: `{prefix}`\n"
            f"- **Язык (lang)**: `{lang}`\n"
            f"- **Задержка спама (spam_delay)**: `{spam_delay}s`"
        )

    def _settings_menu_sections(self):
        return {
            "1": self._settings_section_general,
            "2": self._settings_section_language,
            "3": self._settings_section_prefix,
            "4": self._settings_section_spam,
            "5": self._settings_section_fetch,
            "6": self._settings_section_ping,
            "7": self._settings_section_aliases,
            "8": self._settings_section_status,
        }

    def _settings_section_general(self):
        prefix = self.client.plugin_manager.get_prefix()
        return (
            "⚙️ **Основные настройки**\n\n"
            f"- Статус: `{prefix}settings list`\n"
            f"- Инфо: `{prefix}info`\n"
            f"- Fetch: `{prefix}fetch`\n"
            f"- Ping: `{prefix}ping`\n"
            f"- Помощь: `{prefix}help`"
        )

    def _settings_section_language(self):
        prefix = self.client.plugin_manager.get_prefix()
        available = ", ".join(self.client.i18n.available())
        return (
            "🌐 **Язык**\n\n"
            f"Текущий: `{self.client.i18n.get_lang()}`\n"
            f"Доступно: `{available}`\n\n"
            f"Изменить:\n`{prefix}lang ru`\n`{prefix}lang en`"
        )

    def _settings_section_prefix(self):
        prefix = self.client.plugin_manager.get_prefix()
        return (
            "🔧 **Префикс команд**\n\n"
            f"Текущий: `{prefix}`\n\n"
            f"Изменить:\n`{prefix}set prefix !`\n\n"
            "Префикс должен быть ровно 1 символ."
        )

    def _settings_section_spam(self):
        prefix = self.client.plugin_manager.get_prefix()
        spam_delay = self.db.get(SETTINGS_NS, "spam_delay", 0.1)
        return (
            "⏱ **Спам/задержки**\n\n"
            f"spam_delay: `{spam_delay}` сек.\n\n"
            f"Изменить:\n`{prefix}set spam_delay 0.25`"
        )

    def _settings_section_fetch(self):
        return (
            "⬡ **Кастомизация .fetch**\n\n"
            "Файл: `userbot/appearance.py`\n\n"
            "Менять там:\n"
            "- `FETCH_FIELD_ORDER` — порядок/скрытие строк\n"
            "- `FETCH_LABELS` — подписи строк\n"
            "- `FETCH_ROW_TEMPLATE` — вид строки\n"
            "- `FETCH_TITLE` — заголовок\n"
            "- `FETCH_LOGO` — ASCII-логотип"
        )

    def _settings_section_ping(self):
        prefix = self.client.plugin_manager.get_prefix()
        template = self.db.get(SETTINGS_NS, "ping_template", appearance.PING_TEMPLATE)
        command_name = f"p_{secrets.token_hex(5)}"
        self.db.set(SETTINGS_NS, "ping_template_command", command_name)
        return (
            "🏓 **Кастомизация .ping**\n\n"
            f"Текущий шаблон:\n`{template}`\n\n"
            "Сгенерированная команда для изменения:\n"
            f"`{prefix}{command_name} 🏓 Pong\\n⚡ Отклик: {{ping}}\\n⏱ Аптайм: {{uptime}}`\n\n"
            f"Сбросить:\n`{prefix}{command_name} reset`\n\n"
            "Доступные переменные: `{title}`, `{ping}`, `{uptime}`.\n"
            "Для новой строки пиши `\\n`."
        )

    async def _handle_ping_template_command(self, event):
        prefix = self.client.plugin_manager.get_prefix()
        command_name = self.db.get(SETTINGS_NS, "ping_template_command")
        if not command_name:
            return False

        text = event.text.strip()
        command = f"{prefix}{command_name}"
        if text != command and not text.startswith(f"{command} "):
            return False

        template = text[len(command):].strip()
        if not template:
            await event.edit(
                "❌ Напиши шаблон после команды.\n\n"
                f"Пример:\n`{command} 🏓 Pong\\n⚡ Отклик: {{ping}}\\n⏱ Аптайм: {{uptime}}`"
            )
            return True

        await self._save_ping_template(event, template)
        return True

    async def _save_ping_template(self, event, template):
        if template.lower() in {"reset", "default", "-r", "--reset"}:
            self.db.delete(SETTINGS_NS, "ping_template")
            await event.edit("✅ Шаблон `.ping` сброшен.")
            return

        template = template.replace("\\n", "\n")
        try:
            preview = template.format(title=self.t("ping.title"), ping="123 ms", uptime="1h 23m")
        except KeyError as exc:
            await event.edit(
                f"❌ Неизвестная переменная: `{exc.args[0]}`\n"
                "Можно использовать только: `{title}`, `{ping}`, `{uptime}`."
            )
            return
        except ValueError as exc:
            await event.edit(f"❌ Ошибка шаблона: {exc}")
            return

        self.db.set(SETTINGS_NS, "ping_template", template)
        await event.edit("✅ Шаблон `.ping` сохранён.\n\nПревью:\n" + preview)

    def _settings_section_aliases(self):
        prefix = self.client.plugin_manager.get_prefix()
        return (
            "🔁 **Алиасы**\n\n"
            f"Показать: `{prefix}aliases`\n"
            f"Добавить: `{prefix}addalias p ping`\n"
            f"Удалить: `{prefix}delalias p`\n"
            f"Очистить: `{prefix}delalias -c`"
        )

    def _settings_section_status(self):
        prefix = self.client.plugin_manager.get_prefix()
        lang = self.client.i18n.get_lang()
        spam_delay = self.db.get(SETTINGS_NS, "spam_delay", 0.1)
        return (
            "📌 **Текущий статус**\n\n"
            f"- Префикс: `{prefix}`\n"
            f"- Язык: `{lang}`\n"
            f"- spam_delay: `{spam_delay}`\n"
            f"- Модулей: `{len(self.client.plugin_manager.modules)}`\n"
            f"- Команд: `{len(self.client.plugin_manager.command_registry)}`"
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

    @command(name="setping", prefix=".")
    async def setping_cmd(self, event):
        """Sets the .ping output template. Usage: .setping <template|reset>"""
        if not event.is_self:
            return

        template = event.args_raw.strip()
        prefix = self.client.plugin_manager.get_prefix()
        if not template:
            current = self.db.get(SETTINGS_NS, "ping_template", appearance.PING_TEMPLATE)
            await event.edit(
                "🏓 **Шаблон .ping**\n\n"
                f"Текущий:\n`{current}`\n\n"
                f"Изменить:\n`{prefix}setping 🏓 Pong\\n⚡ {{ping}}\\n⏱ {{uptime}}`\n\n"
                f"Сбросить:\n`{prefix}setping reset`"
            )
            return

        if template.lower() in {"reset", "default", "-r", "--reset"}:
            self.db.delete(SETTINGS_NS, "ping_template")
            await event.edit("✅ Шаблон `.ping` сброшен.")
            return

        await self._save_ping_template(event, template)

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
        import maxlib.entities
        import maxlib.links

        prefix = self.client.plugin_manager.get_prefix()
        args = event.args
        raw_requested = len(args) > 1 and args[1].lower() == "raw"

        def format_user_profile(user, requested_id, extra_lines=None):
            raw = user.raw
            lines = [
                "👤 **Профиль MAX**",
            ]
            if extra_lines:
                lines.extend(extra_lines)
            lines.extend([
                f"- **Requested**: `{requested_id}`",
                f"- **ID**: `{user.id or requested_id}`",
                f"- **Имя**: {user.name or '—'}",
                f"- **First name**: {user.first_name or '—'}",
                f"- **Last name**: {user.last_name or '—'}",
                f"- **Username/link**: @{user.link}" if user.link else "- **Username/link**: —",
                f"- **Bio**: {user.bio or '—'}",
                f"- **Bot**: {user.is_bot}",
            ])

            for key in (
                "status",
                "accountStatus",
                "country",
                "lastSeen",
                "online",
                "verified",
                "phone",
                "photoId",
                "avatarUrl",
                "photo",
                "baseUrl",
                "baseRawUrl",
            ):
                value = raw.get(key)
                if value not in (None, "", [], {}):
                    lines.append(f"- **{key}**: `{utils.truncate(value, 500)}`")
            return "\n".join(lines)

        async def send_raw_profile(title, requested_id, raw):
            import json
            raw_json = json.dumps(raw, indent=2, ensure_ascii=False, default=str)
            await event.edit(
                f"👤 **{title}**\n"
                f"ID: `{requested_id}`\n"
                f"```json\n{utils.truncate(raw_json, 3200)}\n```"
            )

        def contact_from_resolve_payload(payload):
            for key in ("contact", "profile"):
                value = payload.get(key)
                if isinstance(value, dict):
                    return value
            user = payload.get("user")
            if isinstance(user, dict):
                contact = user.get("contact")
                if isinstance(contact, dict):
                    return contact
                return user
            if isinstance(payload.get("id"), (int, str)) and isinstance(payload.get("names"), list):
                return payload
            return None

        async def show_profile_by_id(user_id, requested_id=None, extra_lines=None):
            await event.edit(f"⏳ Получаю профиль `{user_id}`...")
            try:
                users = await self.client.get_user_entities([user_id])
                if not users:
                    await event.edit(f"❌ Профиль `{user_id}` не найден.")
                    return
                user = users[0]
                if raw_requested:
                    await send_raw_profile("Raw Profile JSON", user_id, user.raw)
                    return

                await event.edit(format_user_profile(user, requested_id or user_id, extra_lines))
            except Exception as e:
                await event.edit(f"❌ Error: {e}")

        async def show_profile_by_link(link):
            await event.edit(f"⏳ Резолвлю ссылку `{link}`...")
            try:
                normalized = maxlib.links.normalize_link(link)
                parsed = maxlib.links.parse_link(normalized)
                chat_id = parsed.chat_id
                if chat_id and chat_id.isdigit():
                    viewer_id = int(self.client.viewer_id)
                    contact_id = viewer_id ^ int(chat_id)
                    await show_profile_by_id(
                        str(contact_id),
                        requested_id=normalized,
                        extra_lines=[
                            f"- **URL chatId**: `{chat_id}`",
                            f"- **viewerId**: `{viewer_id}`",
                            f"- **resolved contactId**: `{contact_id}`",
                        ],
                    )
                    return

                response = await self.client.resolve_link(normalized)
                if not isinstance(response, dict):
                    await event.edit(f"❌ MAX вернул пустой ответ для `{normalized}`.")
                    return
                payload = maxlib.links.link_payload_from_resolve_response(response)
                if raw_requested:
                    await send_raw_profile("Raw Link Resolve JSON", normalized, response)
                    return

                contact = contact_from_resolve_payload(payload)
                if contact is not None:
                    user = maxlib.entities.User(contact)
                    await event.edit(
                        f"🔗 **Ссылка**: `{normalized}`\n"
                        f"{format_user_profile(user, normalized)}"
                    )
                    return

                chat = payload.get("chat")
                if isinstance(chat, dict):
                    import json
                    raw_json = json.dumps(chat, indent=2, ensure_ascii=False, default=str)
                    await event.edit(
                        "💬 **Ссылка ведет на чат, не напрямую на contactId**\n"
                        f"- **URL**: `{normalized}`\n"
                        f"- **chatId**: `{chat.get('id') or chat.get('chatId') or '—'}`\n"
                        f"- **title**: {chat.get('title') or chat.get('name') or '—'}\n"
                        f"```json\n{utils.truncate(raw_json, 3200)}\n```"
                    )
                    return

                import json
                raw_json = json.dumps(response, indent=2, ensure_ascii=False, default=str)
                await event.edit(
                    f"❌ В resolve-ответе нет contact/chat для `{normalized}`.\n"
                    f"```json\n{utils.truncate(raw_json, 3200)}\n```"
                )
            except Exception as e:
                await event.edit(f"❌ Error: {e}")

        if args and maxlib.links.is_max_web_link(args[0]):
            await show_profile_by_link(args[0])
            return

        if args and args[0].isdigit():
            await show_profile_by_id(args[0])
            return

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
                f"- `{prefix}profile <id>` — посмотреть профиль пользователя по ID\n"
                f"- `{prefix}profile <id> raw` — сырые данные профиля по ID\n"
                f"- `{prefix}profile <url>` — посмотреть, куда ведет ссылка MAX\n"
                f"- `{prefix}profile <url> raw` — сырые данные resolve ссылки\n"
                f"- `{prefix}profile name <имя> [фамилия]` — изменить имя\n"
                f"- `{prefix}profile bio <о себе>` — изменить описание\n"
                f"- `{prefix}profile username <юзернейм>` — изменить ссылку\n"
                f"- `{prefix}profile avatar <ссылка/путь>` (или ответ на фото) — обновить аватар\n"
                f"- `{prefix}profile avatar clear` — сбросить аватар\n"
                f"- `{prefix}profile raw` — просмотр сырых данных JSON"
                if self.client.i18n.get_lang() == "ru"
                else f"ℹ️ **Available commands**:\n"
                     f"- `{prefix}profile` — view profile\n"
                     f"- `{prefix}profile <id>` — view a user profile by ID\n"
                     f"- `{prefix}profile <id> raw` — view raw profile data by ID\n"
                     f"- `{prefix}profile <url>` — resolve a MAX link\n"
                     f"- `{prefix}profile <url> raw` — view raw link resolve data\n"
                     f"- `{prefix}profile name <first> [last]` — change name\n"
                     f"- `{prefix}profile bio <text>` — change description\n"
                     f"- `{prefix}profile username <link>` — change username\n"
                     f"- `{prefix}profile avatar <url/path>` (or reply) — update avatar\n"
                     f"- `{prefix}profile avatar clear` — reset avatar\n"
                     f"- `{prefix}profile raw` — view raw JSON data"
            )
            await event.edit(usage)
