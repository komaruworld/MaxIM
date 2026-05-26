"""MAX message update parsing helpers."""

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


def message_from_update(raw_data: dict[str, Any]) -> dict[str, Any]:
    """Returns the nested message object from a MAX update frame."""
    payload = raw_data.get("payload")
    if not isinstance(payload, dict):
        return {}
    message = payload.get("message")
    return message if isinstance(message, dict) else {}


def reply_message_id(message: dict[str, Any]) -> Any:
    """Returns the replied message id when the message is a reply."""
    link = message.get("link")
    link_data = link if isinstance(link, dict) else {}
    linked_message = link_data.get("message")
    linked_data = linked_message if isinstance(linked_message, dict) else {}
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
