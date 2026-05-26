"""MAX websocket protocol payload helpers."""

import time
from typing import Any

import maxlib.formatting


PROTOCOL_VERSION = 11
COMMAND_REQUEST = 0
COMMAND_RESPONSE = 1
OPCODE_HANDSHAKE = 6
OPCODE_AUTH = 19
OPCODE_SEND_MESSAGE = 64
OPCODE_EDIT_MESSAGE = 67
OPCODE_NEW_MESSAGE = 128
OPCODE_PING = 177
DEFAULT_APP_VERSION = "26.5.10"
DEFAULT_WS_URL = "wss://ws-api.oneme.ru/websocket"


def websocket_frame(seq: int, opcode: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Builds a MAX websocket request frame."""
    return {
        "ver": PROTOCOL_VERSION,
        "cmd": COMMAND_REQUEST,
        "seq": seq,
        "opcode": opcode,
        "payload": payload,
    }


def handshake_payload(
    device_id: str,
    user_agent: str,
    app_version: str = DEFAULT_APP_VERSION,
    locale: str = "en",
    timezone: str = "Europe/Moscow",
) -> dict[str, Any]:
    """Builds the device handshake payload."""
    return {
        "userAgent": {
            "deviceType": "WEB",
            "locale": locale,
            "deviceLocale": locale,
            "osVersion": "Linux",
            "deviceName": "Chrome",
            "headerUserAgent": user_agent,
            "appVersion": app_version,
            "screen": "1080x1920 1.0x",
            "timezone": timezone,
        },
        "deviceId": device_id,
    }


def auth_payload(token: str) -> dict[str, Any]:
    """Builds the session authentication payload."""
    return {
        "token": token,
        "chatsCount": 40,
        "interactive": True,
        "chatsSync": 0,
        "contactsSync": 0,
        "presenceSync": -1,
        "draftsSync": 0,
    }


def send_message_payload(chat_id: int | str, text: Any) -> dict[str, Any]:
    """Builds an opcode 64 send-message payload."""
    rendered_text, elements = maxlib.formatting.render_message_content(text)
    return {
        "chatId": chat_id,
        "message": {
            "text": rendered_text,
            "cid": -int(time.time() * 1000),
            "elements": elements,
            "attaches": [],
        },
        "notify": True,
    }


def edit_message_payload(
    chat_id: int | str,
    message_id: int | str,
    text: Any,
) -> dict[str, Any]:
    """Builds an opcode 67 edit-message payload."""
    rendered_text, elements = maxlib.formatting.render_message_content(text)
    return {
        "chatId": chat_id,
        "messageId": message_id,
        "text": rendered_text,
        "elements": elements,
        "attachments": [],
    }


def is_response_frame(frame: dict[str, Any]) -> bool:
    """Returns whether a websocket frame is a response frame."""
    return frame.get("cmd") == COMMAND_RESPONSE


def is_new_message_frame(frame: dict[str, Any]) -> bool:
    """Returns whether a websocket frame is a new-message update."""
    return frame.get("cmd") == COMMAND_REQUEST and frame.get("opcode") == OPCODE_NEW_MESSAGE
