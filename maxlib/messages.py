"""MAX message update parsing helpers."""

import dataclasses
from typing import Any


_REPLY_KEYS = frozenset({
    "replyMessage",
    "repliedMessage",
    "reply",
    "quotedMessage",
    "quoted",
    "originalMessage",
    "linkedMessage",
})


@dataclasses.dataclass(frozen=True)
class Attachment:
    """Read-only wrapper around a MAX attachment descriptor."""

    raw: dict[str, Any]

    @property
    def type(self) -> str:
        """Returns the attachment type."""
        attach_type = self.raw.get("type")
        return attach_type if isinstance(attach_type, str) else ""

    @property
    def id(self) -> Any:
        """Returns the attachment id."""
        return self.raw.get("id")

    @property
    def token(self) -> str | None:
        """Returns the attachment token if present."""
        token = self.raw.get("token")
        return token if isinstance(token, str) else None

    @property
    def filename(self) -> str | None:
        """Returns the attachment filename if present."""
        filename = self.raw.get("filename")
        return filename if isinstance(filename, str) else None

    @property
    def is_media(self) -> bool:
        """Returns whether the attachment is a downloadable media type."""
        return self.type in {"FILE", "PHOTO", "VIDEO", "AUDIO"}


@dataclasses.dataclass(frozen=True)
class Reaction:
    """Read-only wrapper around a MAX reaction descriptor."""

    raw: dict[str, Any]

    @property
    def id(self) -> Any:
        """Returns the reaction id."""
        return self.raw.get("id") or self.raw.get("reactionId")

    @property
    def type(self) -> str:
        """Returns the reaction type."""
        reaction_type = self.raw.get("reactionType") or self.raw.get("type")
        return reaction_type if isinstance(reaction_type, str) else ""

    @property
    def count(self) -> int:
        """Returns reaction count, defaulting to zero."""
        count = self.raw.get("count")
        return count if isinstance(count, int) else 0

    @property
    def selected(self) -> bool:
        """Returns whether the current viewer selected this reaction."""
        return bool(self.raw.get("selected") or self.raw.get("own") or self.raw.get("chosen"))

    @property
    def is_selected(self) -> bool:
        """Returns whether the current viewer selected this reaction."""
        return self.selected


@dataclasses.dataclass(frozen=True)
class Poll:
    """Read-only wrapper around a MAX poll attachment or poll object."""

    raw: dict[str, Any]

    @property
    def id(self) -> Any:
        """Returns the poll id."""
        return self.raw.get("id") or self.raw.get("pollId")

    @property
    def question(self) -> str:
        """Returns the poll question/title."""
        question = self.raw.get("question") or self.raw.get("title") or self.raw.get("text")
        return question if isinstance(question, str) else ""

    @property
    def answers(self) -> list[dict[str, Any]]:
        """Returns poll answer descriptors."""
        answers = self.raw.get("answers") or self.raw.get("options")
        if not isinstance(answers, list):
            return []
        result = []
        for item in answers:
            if isinstance(item, dict):
                result.append(item)
        return result

    @property
    def multiple(self) -> bool:
        """Returns whether the poll allows multiple answers."""
        return bool(self.raw.get("multiple") or self.raw.get("multiAnswer"))

    @property
    def closed(self) -> bool:
        """Returns whether the poll is closed."""
        return bool(self.raw.get("closed") or self.raw.get("isClosed"))


@dataclasses.dataclass(frozen=True)
class Message:
    """Read-only wrapper around a raw MAX message object."""

    raw: dict[str, Any]

    @property
    def id(self) -> Any:
        """Returns the MAX message id."""
        return message_id(self.raw)

    @property
    def sender(self) -> Any:
        """Returns the MAX sender id."""
        return sender_id(self.raw)

    @property
    def text(self) -> str:
        """Returns the message text, or an empty string for non-text messages."""
        return message_text(self.raw)

    @property
    def timestamp(self) -> Any:
        """Returns the MAX message timestamp."""
        return message_timestamp(self.raw)

    @property
    def elements(self) -> list[dict[str, Any]]:
        """Returns MAX formatting elements from the message."""
        return message_elements(self.raw)

    @property
    def attaches(self) -> list[dict[str, Any]]:
        """Returns MAX attachment descriptors from the message."""
        return message_attaches(self.raw)

    @property
    def attachments(self) -> list[Attachment]:
        """Returns MAX attachments wrapped as helper objects."""
        return message_attachment_objects(self.raw)

    @property
    def reactions(self) -> list[Reaction]:
        """Returns MAX reactions wrapped as helper objects."""
        return message_reactions(self.raw)

    @property
    def poll(self) -> Poll | None:
        """Returns the poll attached to this message, if present."""
        return message_poll(self.raw)

    @property
    def link(self) -> dict[str, Any]:
        """Returns the message link object, if present."""
        return message_link(self.raw)

    @property
    def reply_message_id(self) -> Any:
        """Returns the replied message id, if the message is a reply."""
        return reply_message_id(self.raw)

    @property
    def linked_message(self) -> "Message | None":
        """Returns the embedded linked message wrapper, if MAX included it."""
        linked = linked_message(self.raw)
        if linked is None:
            return None
        return Message(linked)


@dataclasses.dataclass(frozen=True)
class UpdatePayload:
    """Read-only wrapper around a MAX update payload object."""

    raw: dict[str, Any]

    @property
    def chat_id(self) -> Any:
        """Returns the chat id from the update payload."""
        return self.raw.get("chatId")

    @property
    def unread(self) -> Any:
        """Returns the unread counter from the update payload."""
        return self.raw.get("unread")

    @property
    def message_raw(self) -> dict[str, Any]:
        """Returns the nested raw message object."""
        message = self.raw.get("message")
        return message if isinstance(message, dict) else {}

    @property
    def message(self) -> Message:
        """Returns the nested message as a `Message` wrapper."""
        return Message(self.message_raw)


def message_from_update(raw_data: dict[str, Any]) -> dict[str, Any]:
    """Returns the nested message object from a MAX update frame."""
    return update_payload_from_update(raw_data).message_raw


def message_object_from_update(raw_data: dict[str, Any]) -> Message:
    """Returns the incoming message wrapped as a read-only helper object."""
    return update_payload_from_update(raw_data).message


def payload_from_update(raw_data: dict[str, Any]) -> dict[str, Any]:
    """Returns the payload object from a MAX update frame."""
    payload = raw_data.get("payload")
    return payload if isinstance(payload, dict) else {}


def update_payload_from_update(raw_data: dict[str, Any]) -> UpdatePayload:
    """Returns the update payload wrapped as a read-only helper object."""
    return UpdatePayload(payload_from_update(raw_data))


def chat_id_from_update(raw_data: dict[str, Any]) -> Any:
    """Returns the chat id from a MAX update frame."""
    return update_payload_from_update(raw_data).chat_id


def unread_from_update(raw_data: dict[str, Any]) -> Any:
    """Returns the unread counter from a MAX update frame."""
    return update_payload_from_update(raw_data).unread


def message_id(message: dict[str, Any]) -> Any:
    """Returns a message id from a MAX message object."""
    return message.get("id")


def sender_id(message: dict[str, Any]) -> Any:
    """Returns a sender id from a MAX message object."""
    return message.get("sender")


def message_text(message: dict[str, Any], default: str = "") -> str:
    """Returns message text from a MAX message object."""
    text = message.get("text", default)
    return text if isinstance(text, str) else default


def message_timestamp(message: dict[str, Any]) -> Any:
    """Returns a message timestamp from a MAX message object."""
    return message.get("time")


def message_elements(message: dict[str, Any]) -> list[dict[str, Any]]:
    """Returns MAX formatting elements from a message object."""
    elements = message.get("elements")
    if not isinstance(elements, list):
        return []
    result = []
    for item in elements:
        if isinstance(item, dict):
            result.append(item)
    return result


def message_attaches(message: dict[str, Any]) -> list[dict[str, Any]]:
    """Returns MAX attaches from a message object."""
    attaches = message.get("attaches")
    if not isinstance(attaches, list):
        return []
    result = []
    for item in attaches:
        if isinstance(item, dict):
            result.append(item)
    return result


def message_attachment_objects(message: dict[str, Any]) -> list[Attachment]:
    """Returns MAX attachments wrapped as helper objects."""
    return [Attachment(item) for item in message_attaches(message)]


def first_attachment(
    message: dict[str, Any],
    attachment_type: str | None = None,
) -> dict[str, Any] | None:
    """Returns the first attachment, optionally filtered by type."""
    expected_type = attachment_type.upper() if isinstance(attachment_type, str) else None
    for item in message_attaches(message):
        item_type = item.get("type")
        if expected_type is None or item_type == expected_type:
            return item
    return None


def attachments_by_type(message: dict[str, Any], attachment_type: str) -> list[dict[str, Any]]:
    """Returns attachments with the requested type."""
    expected_type = attachment_type.upper()
    result = []
    for item in message_attaches(message):
        if item.get("type") == expected_type:
            result.append(item)
    return result


def message_reactions(message: dict[str, Any]) -> list[Reaction]:
    """Returns reactions from common MAX message reaction shapes."""
    raw_reactions = (
        message.get("reactions")
        or message.get("messageReactions")
        or message.get("reactionStats")
    )
    if isinstance(raw_reactions, dict):
        raw_reactions = raw_reactions.get("items") or raw_reactions.get("reactions")
    if not isinstance(raw_reactions, list):
        return []

    result = []
    for item in raw_reactions:
        if isinstance(item, dict):
            reaction = item.get("reaction")
            if isinstance(reaction, dict):
                merged = dict(reaction)
                for key in ("count", "selected", "own", "chosen"):
                    if key in item:
                        merged[key] = item[key]
                result.append(Reaction(merged))
            else:
                result.append(Reaction(item))
    return result


def message_poll(message: dict[str, Any]) -> Poll | None:
    """Returns a poll from a MAX message, if one is present."""
    poll = message.get("poll")
    if isinstance(poll, dict):
        return Poll(poll)

    for attach in message_attaches(message):
        if attach.get("type") == "POLL":
            nested_poll = attach.get("poll")
            if isinstance(nested_poll, dict):
                return Poll(nested_poll)
            return Poll(attach)
    return None


def message_link(message: dict[str, Any]) -> dict[str, Any]:
    """Returns the message link object."""
    link = message.get("link")
    return link if isinstance(link, dict) else {}


def linked_message(message: dict[str, Any]) -> dict[str, Any] | None:
    """Returns the embedded linked message from a MAX message object."""
    link = message_link(message)
    linked = link.get("message")
    return linked if isinstance(linked, dict) else None


def reply_message_id(message: dict[str, Any]) -> Any:
    """Returns the replied message id when the message is a reply."""
    link_data = message_link(message)
    linked_data = linked_message(message) or {}
    return (
        message.get("replyMsgId")
        or link_data.get("messageId")
        or linked_data.get("id")
    )


def replied_message(raw_data: dict[str, Any]) -> dict[str, Any] | None:
    """Returns embedded replied message JSON if MAX included it."""
    return _walk_for_reply(raw_data)


def _walk_for_reply(value: Any) -> dict[str, Any] | None:
    if isinstance(value, dict):
        link = value.get("link")
        if isinstance(link, dict) and link.get("type") == "REPLY":
            message = link.get("message")
            if isinstance(message, dict):
                return message
        for key in _REPLY_KEYS:
            item = value.get(key)
            if isinstance(item, dict):
                return item
        for item in value.values():
            found = _walk_for_reply(item)
            if found is not None:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _walk_for_reply(item)
            if found is not None:
                return found
    return None
