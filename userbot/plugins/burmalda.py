"""Burmalda hidden-message reveal plugin."""

from typing import Any

from userbot.manager import Module, command


NAMESPACE = "burmalda"
MESSAGES_KEY = "messages"
TRIGGER_WORD = "бурмалда"
HIDDEN_TEXT = '⚠️ Вы не видите сообщение собеседника. Чтобы увидеть,  ответьте на это сообщение словом "бурмалда".'


class BurmaldaModule(Module):
    """Hide a message until another user replies with the trigger word."""

    name = "Burmalda"

    @command(name="bm", aliases=["burmalda"], prefix=".")
    async def bm_cmd(self, event: Any) -> None:
        """text - hide text until another user replies with бурмалда."""
        if not event.is_self:
            return

        hidden_text = event.args_raw.strip()
        if not hidden_text:
            prefix = self.client.plugin_manager.get_prefix()
            await event.edit(self.t("burmalda.usage", prefix=prefix))
            return

        await event.edit(HIDDEN_TEXT)
        messages = self._messages()
        messages[self._key(event.chat_id, event.message_id)] = {
            "text": hidden_text,
            "sender_id": str(event.sender_id),
        }
        self.db.set(NAMESPACE, MESSAGES_KEY, messages)

    async def watcher(self, event: Any) -> None:
        """Reveals a hidden message when another user replies with бурмалда."""
        if event.is_self:
            return
        if event.text.strip().casefold() != TRIGGER_WORD:
            return

        reply_msg_id = self._reply_message_id(event)
        if reply_msg_id is None:
            return

        key = self._key(event.chat_id, reply_msg_id)
        messages = self._messages()
        record = messages.get(key)
        if not isinstance(record, dict):
            return

        text = record.get("text")
        if not isinstance(text, str) or not text:
            return

        await self.client.edit_message(event.chat_id, reply_msg_id, text)
        messages.pop(key, None)
        self.db.set(NAMESPACE, MESSAGES_KEY, messages)

    def _messages(self) -> dict[str, dict[str, Any]]:
        messages = self.db.get(NAMESPACE, MESSAGES_KEY, {})
        if isinstance(messages, dict):
            return dict(messages)
        return {}

    @staticmethod
    def _key(chat_id: Any, message_id: Any) -> str:
        return f"{chat_id}:{message_id}"

    @staticmethod
    def _reply_message_id(event: Any) -> Any:
        if event.reply_msg_id is not None:
            return event.reply_msg_id

        replied = event.replied_message
        if isinstance(replied, dict):
            return replied.get("id")
        return None
