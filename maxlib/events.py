"""Reusable MAX event wrappers."""

import time
from typing import Any

import maxlib.messages
import maxlib.protocol


class UpdateEvent:
    """Generic wrapper around an incoming MAX server-pushed update."""

    def __init__(self, client: Any, raw_data: dict[str, Any]) -> None:
        self.client = client
        self.raw_data = raw_data
        self.payload = maxlib.messages.payload_from_update(raw_data)

    @property
    def opcode(self) -> int | None:
        """Returns the update opcode when present."""
        opcode = self.raw_data.get("opcode")
        return opcode if isinstance(opcode, int) else None

    @property
    def seq(self) -> int | None:
        """Returns the update sequence number when present."""
        seq = self.raw_data.get("seq")
        return seq if isinstance(seq, int) else None

    @property
    def command(self) -> Any:
        """Returns the raw websocket command id."""
        return self.raw_data.get("cmd")


class MessageUpdate(UpdateEvent):
    """Wraps an incoming MAX new-message update."""

    def __init__(self, client: Any, raw_data: dict[str, Any]) -> None:
        super().__init__(client, raw_data)
        self.payload = maxlib.messages.update_payload_from_update(raw_data)
        self.chat_id = self.payload.chat_id
        self.unread = self.payload.unread
        self.message = self.payload.message
        msg_data = self.message.raw
        self.message_id = self.message.id
        self.sender_id = self.message.sender
        self.text = self.message.text
        self.timestamp = self.message.timestamp
        self.reply_msg_id = self.message.reply_message_id
        self.replied_message = maxlib.messages.replied_message(raw_data)
        self.msg_data = msg_data

    @property
    def is_self(self) -> bool:
        """Returns whether the update was sent by the connected account."""
        if self.sender_id is None or self.client.viewer_id is None:
            return False
        return str(self.sender_id) == str(self.client.viewer_id)

    @property
    def args(self) -> list[str]:
        """Returns whitespace-split command arguments after the command token."""
        parts = self.text.strip().split()
        if len(parts) > 1:
            return parts[1:]
        return []

    @property
    def args_raw(self) -> str:
        """Returns raw text after the command token."""
        parts = self.text.strip().split(maxsplit=1)
        if len(parts) > 1:
            return parts[1]
        return ""

    async def edit(self, new_text: Any) -> tuple[Any, float]:
        """Edits the current message and returns response payload plus latency."""
        if not self.is_self:
            raise PermissionError("Cannot edit a message sent by another user.")

        start_time = time.perf_counter()
        response_payload = await self.client.edit_message(
            self.chat_id,
            self.message_id,
            new_text,
        )
        latency = time.perf_counter() - start_time

        self.text = str(new_text)
        return response_payload, latency

    async def reply(
        self,
        text: Any,
        *,
        cid: int | None = None,
        attaches: list[dict[str, Any]] | None = None,
        notify: bool = True,
    ) -> Any:
        """Sends a visible MAX reply to the current message when possible."""
        if self.message_id is None:
            return await self.client.send_message(
                self.chat_id,
                text,
                cid=cid,
                attaches=attaches,
                notify=notify,
            )
        return await self.client.reply_message(
            self.chat_id,
            self.message_id,
            text,
            cid=cid,
            attaches=attaches,
            notify=notify,
            reply_message=self.msg_data,
        )


class MessageEdit(UpdateEvent):
    """Wraps an incoming MAX message-edited update."""

    def __init__(self, client: Any, raw_data: dict[str, Any]) -> None:
        super().__init__(client, raw_data)
        payload = self.payload
        self.chat_id = payload.get("chatId")
        self.message_id = payload.get("messageId")
        self.text = payload.get("text", "")
        self.elements = payload.get("elements") or []
        self.attachments = payload.get("attachments") or []


class MessageDelete(UpdateEvent):
    """Wraps an incoming MAX message-deleted update."""

    def __init__(self, client: Any, raw_data: dict[str, Any]) -> None:
        super().__init__(client, raw_data)
        payload = self.payload
        self.chat_id = payload.get("chatId")
        self.message_ids = payload.get("messageIds") or []
        self.for_everyone = payload.get("forEveryone", False)


class UserTyping(UpdateEvent):
    """Wraps an incoming MAX typing update."""

    def __init__(self, client: Any, raw_data: dict[str, Any]) -> None:
        super().__init__(client, raw_data)
        payload = self.payload
        self.chat_id = payload.get("chatId")
        self.user_id = payload.get("userId")
        self.action = payload.get("action", "TYPING")


class UserPresence(UpdateEvent):
    """Wraps an incoming MAX user-presence update."""

    def __init__(self, client: Any, raw_data: dict[str, Any]) -> None:
        super().__init__(client, raw_data)
        payload = self.payload
        self.user_id = payload.get("userId")
        self.time = payload.get("time")
        self.online = payload.get("online", False)


def event_from_update(client: Any, raw_data: dict[str, Any]) -> UpdateEvent:
    """Builds the best typed event wrapper for an incoming MAX update frame."""
    opcode = raw_data.get("opcode")
    if opcode == maxlib.protocol.OPCODE_NEW_MESSAGE:
        return MessageUpdate(client, raw_data)
    if opcode == maxlib.protocol.OPCODE_EDIT_MESSAGE:
        return MessageEdit(client, raw_data)
    if opcode == maxlib.protocol.OPCODE_DELETE_MESSAGE:
        return MessageDelete(client, raw_data)
    if opcode == maxlib.protocol.OPCODE_TYPING:
        return UserTyping(client, raw_data)
    if opcode in (maxlib.protocol.OPCODE_UPDATE_PRESENCE, maxlib.protocol.OPCODE_PING):
        return UserPresence(client, raw_data)
    return UpdateEvent(client, raw_data)


def event_type_name(raw_data: dict[str, Any]) -> str:
    """Returns a stable event type name for a raw incoming update."""
    event = event_from_update(None, raw_data)
    return event.__class__.__name__
