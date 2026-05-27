"""MAX websocket protocol payload helpers."""

import dataclasses
import json
import time
from typing import Any

import maxlib.formatting


PROTOCOL_VERSION = 11
COMMAND_REQUEST = 0
COMMAND_RESPONSE = 1
COMMAND_ACK = 1
COMMAND_ERROR = 3
OPCODE_HANDSHAKE = 6
OPCODE_UPDATE_PROFILE = 16
OPCODE_GET_USER_INFO = 32
OPCODE_AUTH = 19
OPCODE_LOGOUT = 20
OPCODE_SESSION_AUTH = 23
OPCODE_JOIN_CHAT = 57
OPCODE_SEND_MESSAGE = 64
OPCODE_GET_CHAT_HISTORY = 65
OPCODE_DELETE_MESSAGE = 66
OPCODE_EDIT_MESSAGE = 67
OPCODE_PIN_MESSAGE = 68
OPCODE_UPDATE_CALL_PERMISSIONS = 69
OPCODE_CREATE_CALL_LINK = 76
OPCODE_MEMBER_MGMT = 77
OPCODE_CALL_START = 78
OPCODE_UPDATE_CALL_SETTINGS = 78
OPCODE_REQUEST_PHOTO_UPLOAD = 80
OPCODE_REQUEST_VIDEO_UPLOAD = 82
OPCODE_GET_VIDEO_SOURCES = 83
OPCODE_RESOLVE_CALL_LINK = 84
OPCODE_GET_CALL_SETTINGS = 85
OPCODE_REQUEST_FILE_UPLOAD = 87
OPCODE_REQUEST_FILE_DOWNLOAD = 88
OPCODE_RESOLVE_LINK = 89
OPCODE_UPDATE_CALL_NAME = 102
OPCODE_NEW_MESSAGE = 128
OPCODE_TYPING = 175
OPCODE_UPDATE_DRAFT = 176
OPCODE_UPDATE_PRESENCE = 177
OPCODE_PING = 177

OPCODE_REFRESH_TOKEN = 158
OPCODE_BOT_START = 160
OPCODE_ADD_COMMENT = 161
OPCODE_SYNC_COMPLAINT_REASONS = 162
OPCODE_SYNC_CALL_HISTORY = 163
OPCODE_DELETE_CALL_HISTORY = 164
OPCODE_CALL_JOIN = 166
OPCODE_ADD_REACTION = 178
OPCODE_REMOVE_REACTION = 179
OPCODE_GET_MESSAGES_REACTIONS = 180
OPCODE_GET_DETAILED_REACTIONS = 181
OPCODE_GET_COMMON_CHATS = 198
OPCODE_REQUEST_ACCOUNT_DELETION = 199
OPCODE_GET_ACCOUNT_DELETION_TIME = 200
OPCODE_GET_MEDIA_STATS = 202
OPCODE_GET_ORGANIZATIONS = 256
OPCODE_SET_CHAT_REACTIONS_SETTINGS = 257
OPCODE_GET_CHAT_REACTIONS_SETTINGS = 258
OPCODE_MANAGE_FAVORITE_STICKER_SETS = 259
OPCODE_MANAGE_RECENT_STICKERS = 261
OPCODE_SYNC_FOLDERS = 272
OPCODE_GET_FOLDERS = 273
OPCODE_CREATE_UPDATE_FOLDER = 274
OPCODE_REORDER_FOLDERS = 275
OPCODE_DELETE_FOLDERS = 276
OPCODE_SYNC_FOLDER_CHATS = 300
OPCODE_GET_AUDIO_SOURCES = 301
OPCODE_SYNC_BANNERS = 302
OPCODE_VOTE_POLL = 304
OPCODE_GET_POLL_VOTERS = 305
OPCODE_SYNC_POLLS = 306


ATTACHMENT_TYPE_AUDIO = "AUDIO"
ATTACHMENT_TYPE_FILE = "FILE"
ATTACHMENT_TYPE_PHOTO = "PHOTO"
ATTACHMENT_TYPE_STICKER = "STICKER"
ATTACHMENT_TYPE_VIDEO = "VIDEO"
ATTACHMENT_TYPE_WIDGET = "WIDGET"
ATTACHMENT_TYPE_SHARE = "SHARE"
ATTACHMENT_TYPE_APP = "APP"
ATTACHMENT_TYPE_BOT_PAYLOAD = "BOT_PAYLOAD"
ATTACHMENT_TYPE_CALL = "CALL"
ATTACHMENT_TYPE_CONTROL = "CONTROL"
ATTACHMENT_TYPE_CONTACT = "CONTACT"
ATTACHMENT_TYPE_LOCATION = "LOCATION"
ATTACHMENT_TYPE_INLINE_KEYBOARD = "INLINE_KEYBOARD"
ATTACHMENT_TYPE_REPLY_KEYBOARD = "REPLY_KEYBOARD"
ATTACHMENT_TYPE_POLL = "POLL"

LINK_TYPE_REPLY = "REPLY"
CALL_MUTE_UNMUTED = 0
CALL_MUTE_MUTED = 1
CALL_MUTE_PERMANENT = 2
DEFAULT_APP_VERSION = "26.5.10"
DEFAULT_WS_URL = "wss://ws-api.oneme.ru/websocket"
REACTION_EMOJI_ALIASES = {
    "👊": "👊",
    "fist": "👊",
    "punch": "👊",
    "👍": "👍",
    "+1": "👍",
    "thumbsup": "👍",
    "like": "👍",
    "👎": "👎",
    "-1": "👎",
    "thumbsdown": "👎",
    "dislike": "👎",
    "❤️": "❤️",
    "❤": "❤️",
    "heart": "❤️",
    "love": "❤️",
    "😍": "😍",
    "heart_eyes": "😍",
    "😆": "😆",
    "laughing": "😆",
    "grin": "😆",
    "😁": "😁",
    "smile": "😁",
    "✅": "✅",
    "check": "✅",
    "ok": "✅",
    "👌": "👌",
    "ok_hand": "👌",
    "🤣": "🤣",
    "😂": "🤣",
    "joy": "🤣",
    "laugh": "🤣",
    "haha": "🤣",
    "🔥": "🔥",
    "fire": "🔥",
    "😭": "😭",
    "😢": "😭",
    "cry": "😭",
    "sad": "😭",
    "😠": "😠",
    "angry_face": "😠",
    "💯": "💯",
    "100": "💯",
    "hundred": "💯",
    "💩": "💩",
    "poop": "💩",
    "shit": "💩",
    "🎉": "🎉",
    "party": "🎉",
    "tada": "🎉",
    "😱": "😱",
    "scream": "😱",
    "😣": "😣",
    "persevere": "😣",
    "🤮": "🤮",
    "vomit": "🤮",
    "💔": "💔",
    "broken_heart": "💔",
    "🤩": "🤩",
    "star_struck": "🤩",
    "skull": "💀",
    "💀": "💀",
    "🤟": "🤟",
    "love_you": "🤟",
    "clown": "🤡",
    "🤡": "🤡",
    "😎": "😎",
    "cool": "😎",
    "😨": "😨",
    "fearful": "😨",
    "😐": "😐",
    "neutral": "😐",
    "🤯": "🤯",
    "mind_blown": "🤯",
    "🤪": "🤪",
    "zany": "🤪",
    "😉": "😉",
    "wink": "😉",
    "😪": "😪",
    "sleepy": "😪",
    "😇": "😇",
    "innocent": "😇",
    "😘": "😘",
    "kiss": "😘",
    "🥰": "🥰",
    "smiling_hearts": "🥰",
    "🥳": "🥳",
    "partying": "🥳",
    "🌚": "🌚",
    "new_moon": "🌚",
    "🌝": "🌝",
    "full_moon": "🌝",
    "😴": "😴",
    "sleep": "😴",
    "😈": "😈",
    "devil": "😈",
    "🤬": "🤬",
    "cursing": "🤬",
    "🤫": "🤫",
    "shush": "🤫",
    "🤔": "🤔",
    "thinking": "🤔",
    "🫵": "🫵",
    "you": "🫵",
    "😳": "😳",
    "flushed": "😳",
    "🤭": "🤭",
    "hand_over_mouth": "🤭",
    "🐱": "🐱",
    "cat": "🐱",
    "🐶": "🐶",
    "dog": "🐶",
    "💪": "💪",
    "muscle": "💪",
    "☝️": "☝️",
    "☝": "☝️",
    "point_up": "☝️",
    "👋": "👋",
    "wave": "👋",
    "👏": "👏",
    "clap": "👏",
    "🤝": "🤝",
    "handshake": "🤝",
    "🙏": "🙏",
    "pray": "🙏",
    "💋": "💋",
    "lips": "💋",
    "👑": "👑",
    "crown": "👑",
    "🍷": "🍷",
    "wine": "🍷",
    "🍑": "🍑",
    "peach": "🍑",
    "⚡": "⚡",
    "zap": "⚡",
    "🤷": "🤷",
    "shrug": "🤷",
    "🤷‍♀️": "🤷‍♀️",
    "woman_shrugging": "🤷‍♀️",
    "🤷‍♂️": "🤷‍♂️",
    "man_shrugging": "🤷‍♂️",
    "🤦": "🤦",
    "facepalm": "🤦",
    "🤦‍♀️": "🤦‍♀️",
    "woman_facepalming": "🤦‍♀️",
    "🦄": "🦄",
    "unicorn": "🦄",
    "👻": "👻",
    "ghost": "👻",
    "☃️": "☃️",
    "☃": "☃️",
    "snowman": "☃️",
    "🎄": "🎄",
    "christmas_tree": "🎄",
    "🎅": "🎅",
    "santa": "🎅",
    "🗿": "🗿",
    "moai": "🗿",
    "👀": "👀",
    "eyes": "👀",
    "👁️": "👁️",
    "👁": "👁️",
    "eye": "👁️",
    "🖤": "🖤",
    "black_heart": "🖤",
    "❤️‍🩹": "❤️‍🩹",
    "mending_heart": "❤️‍🩹",
    "🛑": "🛑",
    "stop": "🛑",
    "⁉️": "⁉️",
    "⁉": "⁉️",
    "interrobang": "⁉️",
    "❗": "❗",
    "!": "❗",
    "exclamation": "❗",
    "🚀": "🚀",
    "rocket": "🚀",
    "😡": "😡",
    "rage": "😡",
    "angry": "😡",
}


@dataclasses.dataclass(frozen=True)
class WebSocketRequest:
    """Reusable descriptor for a MAX websocket request."""

    opcode: int
    payload: dict[str, Any]
    timeout: float = 10.0

    def frame(self, seq: int) -> dict[str, Any]:
        """Builds the websocket frame for this request and sequence number."""
        return websocket_frame(seq, self.opcode, self.payload)


@dataclasses.dataclass(frozen=True)
class WebSocketFrame:
    """Read-only wrapper around a raw MAX websocket frame."""

    raw: dict[str, Any]

    @property
    def command(self) -> Any:
        """Returns the raw command id."""
        return self.raw.get("cmd")

    @property
    def seq(self) -> int | None:
        """Returns the frame sequence number when it is an integer."""
        seq = self.raw.get("seq")
        return seq if isinstance(seq, int) else None

    @property
    def opcode(self) -> int | None:
        """Returns the frame opcode when it is an integer."""
        opcode = self.raw.get("opcode")
        return opcode if isinstance(opcode, int) else None

    @property
    def payload(self) -> Any:
        """Returns the raw frame payload."""
        return self.raw.get("payload")

    @property
    def payload_dict(self) -> dict[str, Any]:
        """Returns the frame payload as a dict, or an empty dict."""
        payload = self.payload
        return payload if isinstance(payload, dict) else {}

    @property
    def is_response(self) -> bool:
        """Returns whether this frame is a response frame."""
        return is_response_frame(self.raw)

    @property
    def is_error(self) -> bool:
        """Returns whether this frame is an error frame."""
        return is_error_frame(self.raw)

    @property
    def is_new_message(self) -> bool:
        """Returns whether this frame is a pushed new-message update."""
        return is_new_message_frame(self.raw)


def parse_websocket_frame(raw_frame: str | bytes | bytearray) -> WebSocketFrame:
    """Parses a JSON websocket frame string into a `WebSocketFrame` wrapper."""
    data = json.loads(raw_frame)
    if not isinstance(data, dict):
        raise ValueError("MAX websocket frame must be a JSON object.")
    return WebSocketFrame(data)


def websocket_frame(seq: int, opcode: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Builds a MAX websocket request frame."""
    return {
        "ver": PROTOCOL_VERSION,
        "cmd": COMMAND_REQUEST,
        "seq": seq,
        "opcode": opcode,
        "payload": payload,
    }


def websocket_request(
    opcode: int,
    payload: dict[str, Any],
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a reusable MAX websocket request descriptor."""
    return WebSocketRequest(opcode=opcode, payload=payload, timeout=timeout)


def request_from_payload_builder(
    opcode: int,
    payload_builder: Any,
    *args: Any,
    timeout: float = 10.0,
    **kwargs: Any,
) -> WebSocketRequest:
    """Builds a websocket request using one of this module's payload builders."""
    return websocket_request(opcode, payload_builder(*args, **kwargs), timeout=timeout)


def ping_request(
    user_id: int | str,
    request_time: int | float = 0,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a ping websocket request."""
    return request_from_payload_builder(
        OPCODE_PING,
        ping_payload,
        user_id,
        request_time,
        timeout=timeout,
    )


def websocket_ack_frame(
    seq: int,
    opcode: int,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds an acknowledgement frame for server-pushed MAX commands."""
    frame: dict[str, Any] = {
        "ver": PROTOCOL_VERSION,
        "cmd": COMMAND_ACK,
        "seq": seq,
        "opcode": opcode,
    }
    if payload is not None:
        frame["payload"] = payload
    return frame


def new_message_ack_payload(chat_id: int | str, message_id: int | str) -> dict[str, Any]:
    """Builds the acknowledgement payload for an incoming new-message update."""
    return {
        "chatId": chat_id,
        "messageId": message_id,
    }


def new_message_ack_frame(
    seq: int,
    chat_id: int | str,
    message_id: int | str,
) -> dict[str, Any]:
    """Builds the acknowledgement frame for an incoming opcode 128 update."""
    return websocket_ack_frame(
        seq=seq,
        opcode=OPCODE_NEW_MESSAGE,
        payload=new_message_ack_payload(chat_id, message_id),
    )


def new_message_ack_frame_from_update(raw_data: dict[str, Any]) -> dict[str, Any] | None:
    """Builds an acknowledgement frame from a pushed new-message update."""
    frame = WebSocketFrame(raw_data)
    if frame.seq is None:
        return None

    payload = frame.payload_dict
    message = payload.get("message")
    if not isinstance(message, dict):
        return None

    chat_id = payload.get("chatId")
    message_id = message.get("id")
    if chat_id is None or message_id is None:
        return None

    return new_message_ack_frame(frame.seq, chat_id, message_id)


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


def handshake_request(
    device_id: str,
    user_agent: str,
    app_version: str = DEFAULT_APP_VERSION,
    locale: str = "en",
    timezone: str = "Europe/Moscow",
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a device-handshake websocket request."""
    return request_from_payload_builder(
        OPCODE_HANDSHAKE,
        handshake_payload,
        device_id,
        user_agent,
        app_version,
        locale,
        timezone,
        timeout=timeout,
    )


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


def auth_request(token: str, timeout: float = 10.0) -> WebSocketRequest:
    """Builds a token-authentication websocket request."""
    return request_from_payload_builder(OPCODE_AUTH, auth_payload, token, timeout=timeout)


def ping_payload(user_id: int | str, request_time: int | float = 0) -> dict[str, Any]:
    """Builds the lightweight ping payload used for websocket latency checks."""
    return {
        "userId": user_id,
        "time": request_time,
    }


def attachment(attachment_type: str, **fields: Any) -> dict[str, Any]:
    """Builds a generic MAX attachment descriptor."""
    if not attachment_type:
        raise ValueError("attachment_type must not be empty.")
    result = {"type": attachment_type}
    result.update(fields)
    return result


def photo_attachment(
    token: str | None = None,
    *,
    photo_id: int | str | None = None,
    **fields: Any,
) -> dict[str, Any]:
    """Builds a MAX photo attachment descriptor."""
    return _media_attachment(ATTACHMENT_TYPE_PHOTO, token, photo_id, fields)


def video_attachment(
    token: str | None = None,
    *,
    video_id: int | str | None = None,
    **fields: Any,
) -> dict[str, Any]:
    """Builds a MAX video attachment descriptor."""
    return _media_attachment(ATTACHMENT_TYPE_VIDEO, token, video_id, fields)


def audio_attachment(
    token: str | None = None,
    *,
    audio_id: int | str | None = None,
    **fields: Any,
) -> dict[str, Any]:
    """Builds a MAX audio attachment descriptor."""
    return _media_attachment(ATTACHMENT_TYPE_AUDIO, token, audio_id, fields)


def file_attachment(
    token: str | None = None,
    *,
    file_id: int | str | None = None,
    filename: str | None = None,
    size: int | None = None,
    **fields: Any,
) -> dict[str, Any]:
    """Builds a MAX file attachment descriptor."""
    extra_fields = dict(fields)
    if filename is not None:
        extra_fields["filename"] = filename
    if size is not None:
        extra_fields["size"] = size
    return _media_attachment(ATTACHMENT_TYPE_FILE, token, file_id, extra_fields)


def sticker_attachment(sticker_id: int | str, **fields: Any) -> dict[str, Any]:
    """Builds a MAX sticker attachment descriptor."""
    return attachment(ATTACHMENT_TYPE_STICKER, id=sticker_id, **fields)


def widget_attachment(widget_id: int | str, **fields: Any) -> dict[str, Any]:
    """Builds a MAX widget attachment descriptor."""
    return attachment(ATTACHMENT_TYPE_WIDGET, id=widget_id, **fields)


def share_attachment(share_id: int | str, **fields: Any) -> dict[str, Any]:
    """Builds a MAX share attachment descriptor."""
    return attachment(ATTACHMENT_TYPE_SHARE, id=share_id, **fields)


def app_attachment(app_id: int | str, **fields: Any) -> dict[str, Any]:
    """Builds a MAX app attachment descriptor."""
    return attachment(ATTACHMENT_TYPE_APP, id=app_id, **fields)


def bot_payload_attachment(bot_payload_id: int | str, **fields: Any) -> dict[str, Any]:
    """Builds a MAX bot payload attachment descriptor."""
    return attachment(ATTACHMENT_TYPE_BOT_PAYLOAD, id=bot_payload_id, **fields)


def call_attachment(call_id: int | str, **fields: Any) -> dict[str, Any]:
    """Builds a MAX call attachment descriptor."""
    return attachment(ATTACHMENT_TYPE_CALL, id=call_id, **fields)


def control_attachment(control_id: int | str, **fields: Any) -> dict[str, Any]:
    """Builds a MAX control attachment descriptor."""
    return attachment(ATTACHMENT_TYPE_CONTROL, id=control_id, **fields)


def contact_attachment(contact_id: int | str, **fields: Any) -> dict[str, Any]:
    """Builds a MAX contact attachment descriptor."""
    try:
        normalized_contact_id = int(contact_id)
    except (TypeError, ValueError) as exc:
        raise ValueError("contact_id must be numeric") from exc

    result = {"_type": ATTACHMENT_TYPE_CONTACT, "contactId": normalized_contact_id}
    result.update(fields)
    return result


def location_attachment(latitude: float, longitude: float, **fields: Any) -> dict[str, Any]:
    """Builds a MAX location attachment descriptor."""
    return attachment(ATTACHMENT_TYPE_LOCATION, latitude=latitude, longitude=longitude, **fields)


def inline_keyboard_attachment(buttons: list[list[dict[str, Any]]], **fields: Any) -> dict[str, Any]:
    """Builds a MAX inline keyboard attachment descriptor."""
    return attachment(ATTACHMENT_TYPE_INLINE_KEYBOARD, buttons=buttons, **fields)


def reply_keyboard_attachment(buttons: list[list[dict[str, Any]]], **fields: Any) -> dict[str, Any]:
    """Builds a MAX reply keyboard attachment descriptor."""
    return attachment(ATTACHMENT_TYPE_REPLY_KEYBOARD, buttons=buttons, **fields)


def poll_attachment(poll_id: int | str, **fields: Any) -> dict[str, Any]:
    """Builds a MAX poll attachment descriptor."""
    return attachment(ATTACHMENT_TYPE_POLL, id=poll_id, **fields)


def message_body(
    text: Any,
    cid: int | None = None,
    attaches: list[dict[str, Any]] | None = None,
    link: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds a reusable MAX message body with rendered text elements."""
    rendered_text, elements = maxlib.formatting.render_message_content(text)
    body: dict[str, Any] = {
        "text": rendered_text,
        "cid": cid if cid is not None else -int(time.time() * 1000),
        "elements": elements,
        "attaches": attaches or [],
    }
    if link is not None:
        body["link"] = link
    return body


def _media_attachment(
    attachment_type: str,
    token: str | None,
    media_id: int | str | None,
    fields: dict[str, Any],
) -> dict[str, Any]:
    if token is None and media_id is None:
        raise ValueError("Either token or id must be provided.")
    result = attachment(attachment_type, **fields)
    if token is not None:
        result["token"] = token
    if media_id is not None:
        result["id"] = media_id
    return result


def reply_link(
    message_id: int | str,
    message: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds a MAX reply link for attaching one message to another."""
    link: dict[str, Any] = {
        "type": LINK_TYPE_REPLY,
        "messageId": message_id,
    }
    if message is not None:
        link["message"] = message
    return link


def send_message_payload(
    chat_id: int | str,
    text: Any,
    *,
    cid: int | None = None,
    attaches: list[dict[str, Any]] | None = None,
    link: dict[str, Any] | None = None,
    notify: bool = True,
) -> dict[str, Any]:
    """Builds an opcode 64 send-message payload."""
    return {
        "chatId": chat_id,
        "message": message_body(text, cid=cid, attaches=attaches, link=link),
        "notify": notify,
    }


def send_message_request(
    chat_id: int | str,
    text: Any,
    *,
    cid: int | None = None,
    attaches: list[dict[str, Any]] | None = None,
    link: dict[str, Any] | None = None,
    notify: bool = True,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a send-message websocket request."""
    return websocket_request(
        OPCODE_SEND_MESSAGE,
        send_message_payload(
            chat_id,
            text,
            cid=cid,
            attaches=attaches,
            link=link,
            notify=notify,
        ),
        timeout=timeout,
    )


def reply_message_payload(
    chat_id: int | str,
    reply_to_message_id: int | str,
    text: Any,
    *,
    cid: int | None = None,
    attaches: list[dict[str, Any]] | None = None,
    notify: bool = True,
    reply_message: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds an opcode 64 send-message payload linked as a reply."""
    return send_message_payload(
        chat_id,
        text,
        cid=cid,
        attaches=attaches,
        link=reply_link(reply_to_message_id, message=reply_message),
        notify=notify,
    )


def reply_message_request(
    chat_id: int | str,
    reply_to_message_id: int | str,
    text: Any,
    *,
    cid: int | None = None,
    attaches: list[dict[str, Any]] | None = None,
    notify: bool = True,
    reply_message: dict[str, Any] | None = None,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a visible-reply websocket request."""
    return websocket_request(
        OPCODE_SEND_MESSAGE,
        reply_message_payload(
            chat_id,
            reply_to_message_id,
            text,
            cid=cid,
            attaches=attaches,
            notify=notify,
            reply_message=reply_message,
        ),
        timeout=timeout,
    )


def edit_message_payload(
    chat_id: int | str,
    message_id: int | str,
    text: Any,
    *,
    attachments: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Builds an opcode 67 edit-message payload."""
    rendered_text, elements = maxlib.formatting.render_message_content(text)
    return {
        "chatId": chat_id,
        "messageId": message_id,
        "text": rendered_text,
        "elements": elements,
        "attachments": attachments or [],
    }


def edit_message_request(
    chat_id: int | str,
    message_id: int | str,
    text: Any,
    *,
    attachments: list[dict[str, Any]] | None = None,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds an edit-message websocket request."""
    return websocket_request(
        OPCODE_EDIT_MESSAGE,
        edit_message_payload(chat_id, message_id, text, attachments=attachments),
        timeout=timeout,
    )


def photo_upload_payload(count: int = 1, profile: bool = False) -> dict[str, Any]:
    """Builds the payload to request a photo upload URL."""
    return {
        "count": count,
        "profile": profile,
    }


def photo_upload_request(
    count: int = 1,
    profile: bool = False,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a photo-upload-url websocket request."""
    return request_from_payload_builder(
        OPCODE_REQUEST_PHOTO_UPLOAD,
        photo_upload_payload,
        count,
        profile,
        timeout=timeout,
    )


def video_upload_payload(count: int = 1) -> dict[str, Any]:
    """Builds the payload to request a video upload URL."""
    return {
        "count": count,
    }


def video_upload_request(count: int = 1, timeout: float = 10.0) -> WebSocketRequest:
    """Builds a video-upload-url websocket request."""
    return request_from_payload_builder(
        OPCODE_REQUEST_VIDEO_UPLOAD,
        video_upload_payload,
        count,
        timeout=timeout,
    )


def file_upload_payload(count: int = 1) -> dict[str, Any]:
    """Builds the payload to request a file upload URL."""
    return {
        "count": count,
    }


def file_upload_request(count: int = 1, timeout: float = 10.0) -> WebSocketRequest:
    """Builds a file-upload-url websocket request."""
    return request_from_payload_builder(
        OPCODE_REQUEST_FILE_UPLOAD,
        file_upload_payload,
        count,
        timeout=timeout,
    )


def video_sources_payload(
    video_id: int | str,
    token: str,
    chat_id: int | str,
    message_id: int | str,
) -> dict[str, Any]:
    """Builds the payload to request direct video source links."""
    return {
        "videoId": video_id,
        "token": token,
        "chatId": chat_id,
        "messageId": message_id,
    }


def video_sources_request(
    video_id: int | str,
    token: str,
    chat_id: int | str,
    message_id: int | str,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a video-sources websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_VIDEO_SOURCES,
        video_sources_payload,
        video_id,
        token,
        chat_id,
        message_id,
        timeout=timeout,
    )


def file_download_payload(
    file_id: int | str,
    chat_id: int | str,
    message_id: int | str,
) -> dict[str, Any]:
    """Builds the payload to request direct file download links."""
    return {
        "fileId": file_id,
        "chatId": chat_id,
        "messageId": message_id,
    }


def file_download_request(
    file_id: int | str,
    chat_id: int | str,
    message_id: int | str,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a file-download-url websocket request."""
    return request_from_payload_builder(
        OPCODE_REQUEST_FILE_DOWNLOAD,
        file_download_payload,
        file_id,
        chat_id,
        message_id,
        timeout=timeout,
    )


def resolve_link_payload(link: str) -> dict[str, Any]:
    """Builds the payload to resolve an invitation or deep link."""
    return {
        "link": link,
    }


def resolve_link_request(link: str, timeout: float = 10.0) -> WebSocketRequest:
    """Builds a resolve-link websocket request."""
    return request_from_payload_builder(
        OPCODE_RESOLVE_LINK,
        resolve_link_payload,
        link,
        timeout=timeout,
    )


def update_draft_payload(
    chat_id: int | str | None = None,
    user_id: int | str | None = None,
    text: Any = None,
    reply_to: int | str | None = None,
) -> dict[str, Any]:
    """Builds the draft message update payload."""
    payload: dict[str, Any] = {}
    if chat_id is not None:
        payload["chatId"] = chat_id
    if user_id is not None:
        payload["userId"] = user_id

    draft: dict[str, Any] = {}
    if text is not None:
        rendered_text, elements = maxlib.formatting.render_message_content(text)
        if rendered_text or elements:
            draft["text"] = rendered_text
            draft["elements"] = elements
    if reply_to is not None:
        draft["replyTo"] = reply_to

    payload["draft"] = draft
    return payload


def update_draft_request(
    chat_id: int | str | None = None,
    user_id: int | str | None = None,
    text: Any = None,
    reply_to: int | str | None = None,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a draft-update websocket request."""
    return request_from_payload_builder(
        OPCODE_UPDATE_DRAFT,
        update_draft_payload,
        chat_id,
        user_id,
        text,
        reply_to,
        timeout=timeout,
    )


def update_presence_payload(
    chat_id: int | str | None = None,
    user_id: int | str | None = None,
    update_time: int | float | None = None,
) -> dict[str, Any]:
    """Builds the presence and read marker status payload."""
    payload: dict[str, Any] = {}
    if chat_id is not None:
        payload["chatId"] = chat_id
    if user_id is not None:
        payload["userId"] = user_id
    if update_time is not None:
        payload["time"] = update_time
    return payload


def update_presence_request(
    chat_id: int | str | None = None,
    user_id: int | str | None = None,
    update_time: int | float | None = None,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a presence-update websocket request."""
    return request_from_payload_builder(
        OPCODE_UPDATE_PRESENCE,
        update_presence_payload,
        chat_id,
        user_id,
        update_time,
        timeout=timeout,
    )


def member_mgmt_payload(
    chat_id: int | str,
    user_ids: list[int | str],
    operation: str,
    type_str: str | None = None,
    show_history: bool | None = None,
    clean_msg_period: int | None = None,
    permissions: int | None = None,
) -> dict[str, Any]:
    """Builds the chat participant/admin management payload."""
    payload: dict[str, Any] = {
        "chatId": chat_id,
        "userIds": user_ids,
        "operation": operation,
    }
    if type_str is not None:
        payload["type"] = type_str
    if show_history is not None:
        payload["showHistory"] = show_history
    if clean_msg_period is not None:
        payload["cleanMsgPeriod"] = clean_msg_period
    if permissions is not None:
        payload["permissions"] = permissions
    return payload


def member_mgmt_request(
    chat_id: int | str,
    user_ids: list[int | str],
    operation: str,
    type_str: str | None = None,
    show_history: bool | None = None,
    clean_msg_period: int | None = None,
    permissions: int | None = None,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a member-management websocket request."""
    return request_from_payload_builder(
        OPCODE_MEMBER_MGMT,
        member_mgmt_payload,
        chat_id,
        user_ids,
        operation,
        type_str,
        show_history,
        clean_msg_period,
        permissions,
        timeout=timeout,
    )


def bot_start_payload(
    bot_id: int | str,
    chat_id: int | str,
    start_param: str | None = None,
) -> dict[str, Any]:
    """Builds the payload to start a bot or send a start parameter."""
    payload = {
        "botId": bot_id,
        "chatId": chat_id,
    }
    if start_param is not None:
        payload["startParam"] = start_param
    return payload


def refresh_token_request(timeout: float = 10.0) -> WebSocketRequest:
    """Builds a dynamic-session-token refresh websocket request."""
    return websocket_request(OPCODE_REFRESH_TOKEN, {}, timeout=timeout)


def bot_start_request(
    bot_id: int | str,
    chat_id: int | str,
    start_param: str | None = None,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a bot-start websocket request."""
    return request_from_payload_builder(
        OPCODE_BOT_START,
        bot_start_payload,
        bot_id,
        chat_id,
        start_param,
        timeout=timeout,
    )


def add_comment_payload(
    parent_id: int | str,
    post_id: int | str,
    **fields: Any,
) -> dict[str, Any]:
    """Builds the payload to add a comment to a channel post."""
    payload = {
        "parentId": parent_id,
        "postId": post_id,
    }
    payload.update(fields)
    return payload


def add_comment_request(
    parent_id: int | str,
    post_id: int | str,
    timeout: float = 10.0,
    **fields: Any,
) -> WebSocketRequest:
    """Builds an add-comment websocket request."""
    return websocket_request(
        OPCODE_ADD_COMMENT,
        add_comment_payload(parent_id, post_id, **fields),
        timeout=timeout,
    )


def sync_complaints_payload(sync_time: int | float) -> dict[str, Any]:
    """Builds the payload to sync complaint reasons."""
    return {
        "complainSync": sync_time,
    }


def sync_complaints_request(sync_time: int | float, timeout: float = 10.0) -> WebSocketRequest:
    """Builds a complaint-reasons sync websocket request."""
    return request_from_payload_builder(
        OPCODE_SYNC_COMPLAINT_REASONS,
        sync_complaints_payload,
        sync_time,
        timeout=timeout,
    )


def sync_call_history_payload(sync_time: int | float) -> dict[str, Any]:
    """Builds the payload to sync call history."""
    return {
        "callHistorySync": sync_time,
    }


def sync_call_history_request(sync_time: int | float, timeout: float = 10.0) -> WebSocketRequest:
    """Builds a call-history sync websocket request."""
    return request_from_payload_builder(
        OPCODE_SYNC_CALL_HISTORY,
        sync_call_history_payload,
        sync_time,
        timeout=timeout,
    )


def delete_call_history_payload(history_ids: list[int | str]) -> dict[str, Any]:
    """Builds the payload to delete specific call history items."""
    return {
        "historyIds": history_ids,
    }


def delete_call_history_request(history_ids: list[int | str], timeout: float = 10.0) -> WebSocketRequest:
    """Builds a delete-call-history websocket request."""
    return request_from_payload_builder(
        OPCODE_DELETE_CALL_HISTORY,
        delete_call_history_payload,
        history_ids,
        timeout=timeout,
    )


def call_mute_state(enabled: bool, permanent: bool = True) -> int:
    """Returns the MAX call mute state for an enabled/disabled permission."""
    if enabled:
        return CALL_MUTE_UNMUTED
    if permanent:
        return CALL_MUTE_PERMANENT
    return CALL_MUTE_MUTED


def create_call_link_payload(conversation_id: int | str) -> dict[str, Any]:
    """Builds the payload to create or fetch a group-call join link."""
    return {
        "conversationId": conversation_id,
    }


def create_call_link_request(conversation_id: int | str, timeout: float = 10.0) -> WebSocketRequest:
    """Builds a create-call-link websocket request."""
    return request_from_payload_builder(
        OPCODE_CREATE_CALL_LINK,
        create_call_link_payload,
        conversation_id,
        timeout=timeout,
    )


def update_call_permissions_payload(
    conversation_id: int | str,
    *,
    audio_enabled: bool | None = None,
    video_enabled: bool | None = None,
    screen_share_enabled: bool | None = None,
    record_allowed: bool | None = None,
    waiting_hall: bool | None = None,
    mute_audio: int | None = None,
    mute_video: int | None = None,
    mute_screen_sharing: int | None = None,
    permanent_mute: bool = True,
    **fields: Any,
) -> dict[str, Any]:
    """Builds the payload to update group-call permission toggles."""
    payload = {
        "conversationId": conversation_id,
    }
    if audio_enabled is not None:
        payload["muteAudio"] = call_mute_state(audio_enabled, permanent=permanent_mute)
    if video_enabled is not None:
        payload["muteVideo"] = call_mute_state(video_enabled, permanent=permanent_mute)
    if screen_share_enabled is not None:
        payload["muteScreenSharing"] = call_mute_state(screen_share_enabled, permanent=permanent_mute)
    if record_allowed is not None:
        payload["onlyAdminCanRecord"] = not record_allowed
    if waiting_hall is not None:
        payload["waitingHall"] = waiting_hall
    if mute_audio is not None:
        payload["muteAudio"] = mute_audio
    if mute_video is not None:
        payload["muteVideo"] = mute_video
    if mute_screen_sharing is not None:
        payload["muteScreenSharing"] = mute_screen_sharing
    payload.update(fields)
    return payload


def update_call_permissions_request(
    conversation_id: int | str,
    *,
    audio_enabled: bool | None = None,
    video_enabled: bool | None = None,
    screen_share_enabled: bool | None = None,
    record_allowed: bool | None = None,
    waiting_hall: bool | None = None,
    mute_audio: int | None = None,
    mute_video: int | None = None,
    mute_screen_sharing: int | None = None,
    permanent_mute: bool = True,
    timeout: float = 10.0,
    **fields: Any,
) -> WebSocketRequest:
    """Builds an update-call-permissions websocket request."""
    return websocket_request(
        OPCODE_UPDATE_CALL_PERMISSIONS,
        update_call_permissions_payload(
            conversation_id,
            audio_enabled=audio_enabled,
            video_enabled=video_enabled,
            screen_share_enabled=screen_share_enabled,
            record_allowed=record_allowed,
            waiting_hall=waiting_hall,
            mute_audio=mute_audio,
            mute_video=mute_video,
            mute_screen_sharing=mute_screen_sharing,
            permanent_mute=permanent_mute,
            **fields,
        ),
        timeout=timeout,
    )


def update_call_name_payload(conversation_id: int | str, call_name: str) -> dict[str, Any]:
    """Builds the payload to update a group-call display name."""
    return {
        "conversationId": conversation_id,
        "callName": call_name,
    }


def update_call_name_request(
    conversation_id: int | str,
    call_name: str,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds an update-call-name websocket request."""
    return request_from_payload_builder(
        OPCODE_UPDATE_CALL_NAME,
        update_call_name_payload,
        conversation_id,
        call_name,
        timeout=timeout,
    )


def update_call_settings_payload(
    conversation_id: int | str,
    *,
    chat_id: int | str | None = None,
    call_name: str | None = None,
    mute_audio: int | None = None,
    mute_video: int | None = None,
    mute_screen_sharing: int | None = None,
    only_admin_can_record: bool | None = None,
    waiting_hall: bool | None = None,
    **fields: Any,
) -> dict[str, Any]:
    """Builds the payload to update group-call settings."""
    payload = {
        "conversationId": conversation_id,
    }
    if chat_id is not None:
        payload["chatId"] = chat_id
    if call_name is not None:
        payload["callName"] = call_name
    if mute_audio is not None:
        payload["muteAudio"] = mute_audio
    if mute_video is not None:
        payload["muteVideo"] = mute_video
    if mute_screen_sharing is not None:
        payload["muteScreenSharing"] = mute_screen_sharing
    if only_admin_can_record is not None:
        payload["onlyAdminCanRecord"] = only_admin_can_record
    if waiting_hall is not None:
        payload["waitingHall"] = waiting_hall
    payload.update(fields)
    return payload


def update_call_settings_request(
    conversation_id: int | str,
    *,
    chat_id: int | str | None = None,
    call_name: str | None = None,
    mute_audio: int | None = None,
    mute_video: int | None = None,
    mute_screen_sharing: int | None = None,
    only_admin_can_record: bool | None = None,
    waiting_hall: bool | None = None,
    timeout: float = 10.0,
    **fields: Any,
) -> WebSocketRequest:
    """Builds an update-call-settings websocket request."""
    return websocket_request(
        OPCODE_UPDATE_CALL_SETTINGS,
        update_call_settings_payload(
            conversation_id,
            chat_id=chat_id,
            call_name=call_name,
            mute_audio=mute_audio,
            mute_video=mute_video,
            mute_screen_sharing=mute_screen_sharing,
            only_admin_can_record=only_admin_can_record,
            waiting_hall=waiting_hall,
            **fields,
        ),
        timeout=timeout,
    )


def call_start_payload(
    conversation_id: int | str,
    callee_ids: list[int | str],
    internal_params: str,
    *,
    is_video: bool = False,
    **fields: Any,
) -> dict[str, Any]:
    """Builds the MAX Web fast-start payload for an outgoing call."""
    payload = {
        "conversationId": conversation_id,
        "calleeIds": callee_ids,
        "internalParams": internal_params,
        "isVideo": is_video,
    }
    payload.update(fields)
    return payload


def call_start_request(
    conversation_id: int | str,
    callee_ids: list[int | str],
    internal_params: str,
    *,
    is_video: bool = False,
    timeout: float = 10.0,
    **fields: Any,
) -> WebSocketRequest:
    """Builds a MAX Web fast-start outgoing-call websocket request."""
    return websocket_request(
        OPCODE_CALL_START,
        call_start_payload(
            conversation_id,
            callee_ids,
            internal_params,
            is_video=is_video,
            **fields,
        ),
        timeout=timeout,
    )


def resolve_call_link_payload(link: str) -> dict[str, Any]:
    """Builds the payload to resolve a call join link."""
    return {
        "link": link,
    }


def resolve_call_link_request(link: str, timeout: float = 10.0) -> WebSocketRequest:
    """Builds a resolve-call-link websocket request."""
    return request_from_payload_builder(
        OPCODE_RESOLVE_CALL_LINK,
        resolve_call_link_payload,
        link,
        timeout=timeout,
    )


def get_call_settings_payload(conversation_id: int | str) -> dict[str, Any]:
    """Builds the payload to retrieve group-call settings."""
    return {
        "conversationId": conversation_id,
    }


def get_call_settings_request(conversation_id: int | str, timeout: float = 10.0) -> WebSocketRequest:
    """Builds a get-call-settings websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_CALL_SETTINGS,
        get_call_settings_payload,
        conversation_id,
        timeout=timeout,
    )


def call_join_payload(call_id: int | str | None = None, **fields: Any) -> dict[str, Any]:
    """Builds the payload to join a call."""
    payload: dict[str, Any] = {}
    if call_id is not None:
        payload["callId"] = call_id
    payload.update(fields)
    return payload


def call_join_request(
    call_id: int | str | None = None,
    timeout: float = 10.0,
    **fields: Any,
) -> WebSocketRequest:
    """Builds a call-join websocket request."""
    return websocket_request(
        OPCODE_CALL_JOIN,
        call_join_payload(call_id, **fields),
        timeout=timeout,
    )


def normalize_reaction_id(reaction_id: str) -> str:
    """Normalizes common emoji/text aliases to MAX emoji reaction ids."""
    value = str(reaction_id).strip()
    return REACTION_EMOJI_ALIASES.get(value.lower(), REACTION_EMOJI_ALIASES.get(value, value))


def add_reaction_payload(
    chat_id: int | str,
    message_id: int | str,
    reaction_id: str,
) -> dict[str, Any]:
    """Builds the payload to add an emoji reaction to a message."""
    return {
        "chatId": chat_id,
        "messageId": message_id,
        "reaction": {
            "reactionType": "EMOJI",
            "id": normalize_reaction_id(reaction_id),
        },
    }


def add_reaction_request(
    chat_id: int | str,
    message_id: int | str,
    reaction_id: str,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds an add-reaction websocket request."""
    return request_from_payload_builder(
        OPCODE_ADD_REACTION,
        add_reaction_payload,
        chat_id,
        message_id,
        reaction_id,
        timeout=timeout,
    )


def remove_reaction_payload(chat_id: int | str, message_id: int | str) -> dict[str, Any]:
    """Builds the payload to remove a reaction from a message."""
    return {
        "chatId": chat_id,
        "messageId": message_id,
    }


def remove_reaction_request(
    chat_id: int | str,
    message_id: int | str,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a remove-reaction websocket request."""
    return request_from_payload_builder(
        OPCODE_REMOVE_REACTION,
        remove_reaction_payload,
        chat_id,
        message_id,
        timeout=timeout,
    )


def get_messages_reactions_payload(chat_id: int | str, message_ids: list[int | str]) -> dict[str, Any]:
    """Builds the payload to batch retrieve message reactions."""
    return {
        "chatId": chat_id,
        "messageIds": message_ids,
    }


def get_messages_reactions_request(
    chat_id: int | str,
    message_ids: list[int | str],
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a batch-message-reactions websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_MESSAGES_REACTIONS,
        get_messages_reactions_payload,
        chat_id,
        message_ids,
        timeout=timeout,
    )


def get_detailed_reactions_payload(
    chat_id: int | str,
    message_id: int | str,
    count: int = 100,
) -> dict[str, Any]:
    """Builds the payload to retrieve detailed reactions with user info."""
    return {
        "chatId": chat_id,
        "messageId": message_id,
        "count": count,
    }


def get_detailed_reactions_request(
    chat_id: int | str,
    message_id: int | str,
    count: int = 100,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a detailed-reactions websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_DETAILED_REACTIONS,
        get_detailed_reactions_payload,
        chat_id,
        message_id,
        count,
        timeout=timeout,
    )


def get_common_chats_payload(
    user_ids: list[int | str],
    marker: str | None = None,
    count: int = 50,
) -> dict[str, Any]:
    """Builds the payload to get shared/common chats with users."""
    payload = {
        "userIds": user_ids,
        "count": count,
    }
    if marker is not None:
        payload["marker"] = marker
    return payload


def get_common_chats_request(
    user_ids: list[int | str],
    marker: str | None = None,
    count: int = 50,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a common-chats websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_COMMON_CHATS,
        get_common_chats_payload,
        user_ids,
        marker,
        count,
        timeout=timeout,
    )


def request_account_deletion_payload(delete: bool, two_factor_type: int = 0) -> dict[str, Any]:
    """Builds the payload to schedule or cancel account deletion."""
    return {
        "delete": delete,
        "type": two_factor_type,
    }


def request_account_deletion_request(
    delete: bool,
    two_factor_type: int = 0,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds an account-deletion scheduling websocket request."""
    return request_from_payload_builder(
        OPCODE_REQUEST_ACCOUNT_DELETION,
        request_account_deletion_payload,
        delete,
        two_factor_type,
        timeout=timeout,
    )


def get_account_deletion_time_request(timeout: float = 10.0) -> WebSocketRequest:
    """Builds an account-deletion-time websocket request."""
    return websocket_request(OPCODE_GET_ACCOUNT_DELETION_TIME, {}, timeout=timeout)


def get_media_stats_payload(chat_id: int | str, message_id: int | str, media_id: int | str) -> dict[str, Any]:
    """Builds the payload to get file/media stats."""
    return {
        "chatId": chat_id,
        "messageId": message_id,
        "mediaId": media_id,
    }


def get_media_stats_request(
    chat_id: int | str,
    message_id: int | str,
    media_id: int | str,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a media-stats websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_MEDIA_STATS,
        get_media_stats_payload,
        chat_id,
        message_id,
        media_id,
        timeout=timeout,
    )


def get_organizations_payload(organization_ids: list[int | str]) -> dict[str, Any]:
    """Builds the payload to retrieve organization details."""
    return {
        "organizationIds": organization_ids,
    }


def get_organizations_request(
    organization_ids: list[int | str],
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds an organizations lookup websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_ORGANIZATIONS,
        get_organizations_payload,
        organization_ids,
        timeout=timeout,
    )


def set_chat_reactions_payload(
    chat_id: int | str,
    value: bool,
    count: int,
    reaction_ids: list[str],
    included: bool = True,
) -> dict[str, Any]:
    """Builds the payload to configure allowed emojis and reaction settings for a chat."""
    return {
        "chatId": chat_id,
        "value": value,
        "count": count,
        "reactionIds": [normalize_reaction_id(reaction_id) for reaction_id in reaction_ids],
        "included": included,
    }


def set_chat_reactions_request(
    chat_id: int | str,
    value: bool,
    count: int,
    reaction_ids: list[str],
    included: bool = True,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a set-chat-reactions websocket request."""
    return request_from_payload_builder(
        OPCODE_SET_CHAT_REACTIONS_SETTINGS,
        set_chat_reactions_payload,
        chat_id,
        value,
        count,
        reaction_ids,
        included,
        timeout=timeout,
    )


def get_chat_reactions_payload(chat_ids: list[int | str]) -> dict[str, Any]:
    """Builds the payload to retrieve reaction settings for chats."""
    return {
        "chatIds": chat_ids,
    }


def get_chat_reactions_request(chat_ids: list[int | str], timeout: float = 10.0) -> WebSocketRequest:
    """Builds a get-chat-reactions websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_CHAT_REACTIONS_SETTINGS,
        get_chat_reactions_payload,
        chat_ids,
        timeout=timeout,
    )


def manage_sticker_sets_payload(sticker_type: str, ids: list[int | str]) -> dict[str, Any]:
    """Builds the payload to manage sticker sets."""
    return {
        "type": sticker_type,
        "ids": ids,
    }


def manage_sticker_sets_request(
    opcode: int,
    sticker_type: str,
    ids: list[int | str],
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a sticker-set management websocket request."""
    return request_from_payload_builder(
        opcode,
        manage_sticker_sets_payload,
        sticker_type,
        ids,
        timeout=timeout,
    )


def manage_favorite_sticker_sets_request(ids: list[int | str], timeout: float = 10.0) -> WebSocketRequest:
    """Builds a favorite-sticker-sets websocket request."""
    return manage_sticker_sets_request(
        OPCODE_MANAGE_FAVORITE_STICKER_SETS,
        "FAVORITE_STICKER_SET",
        ids,
        timeout=timeout,
    )


def manage_recent_stickers_request(ids: list[int | str], timeout: float = 10.0) -> WebSocketRequest:
    """Builds a recent-stickers websocket request."""
    return manage_sticker_sets_request(OPCODE_MANAGE_RECENT_STICKERS, "RECENT", ids, timeout=timeout)


def sync_folders_payload(sync_time: int | float) -> dict[str, Any]:
    """Builds the payload to sync folders configurations."""
    return {
        "folderSync": sync_time,
    }


def sync_folders_request(sync_time: int | float, timeout: float = 10.0) -> WebSocketRequest:
    """Builds a folders-sync websocket request."""
    return request_from_payload_builder(OPCODE_SYNC_FOLDERS, sync_folders_payload, sync_time, timeout=timeout)


def get_folders_payload(folder_ids: list[str]) -> dict[str, Any]:
    """Builds the payload to get custom folders."""
    return {
        "folderIds": folder_ids,
    }


def get_folders_request(folder_ids: list[str], timeout: float = 10.0) -> WebSocketRequest:
    """Builds a get-folders websocket request."""
    return request_from_payload_builder(OPCODE_GET_FOLDERS, get_folders_payload, folder_ids, timeout=timeout)


def create_update_folder_payload(
    folder_id: str,
    title: str,
    include_chat_ids: list[int | str] | None = None,
    favorite_chat_ids: list[int | str] | None = None,
    filters: list[str] | None = None,
    options: list[str] | None = None,
) -> dict[str, Any]:
    """Builds the payload to create or update a custom chat folder."""
    payload = {
        "id": folder_id,
        "title": title,
    }
    if include_chat_ids is not None:
        payload["include"] = include_chat_ids
    if favorite_chat_ids is not None:
        payload["favorites"] = favorite_chat_ids
    if filters is not None:
        payload["filters"] = filters
    if options is not None:
        payload["options"] = options
    return payload


def create_update_folder_request(
    folder_id: str,
    title: str,
    include_chat_ids: list[int | str] | None = None,
    favorite_chat_ids: list[int | str] | None = None,
    filters: list[str] | None = None,
    options: list[str] | None = None,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a create-or-update-folder websocket request."""
    return request_from_payload_builder(
        OPCODE_CREATE_UPDATE_FOLDER,
        create_update_folder_payload,
        folder_id,
        title,
        include_chat_ids,
        favorite_chat_ids,
        filters,
        options,
        timeout=timeout,
    )


def reorder_folders_payload(folders_order: list[str]) -> dict[str, Any]:
    """Builds the payload to reorder custom chat folders."""
    return {
        "foldersOrder": folders_order,
    }


def reorder_folders_request(folders_order: list[str], timeout: float = 10.0) -> WebSocketRequest:
    """Builds a reorder-folders websocket request."""
    return request_from_payload_builder(
        OPCODE_REORDER_FOLDERS,
        reorder_folders_payload,
        folders_order,
        timeout=timeout,
    )


def delete_folders_payload(folder_ids: list[str]) -> dict[str, Any]:
    """Builds the payload to delete custom chat folders."""
    return {
        "folderIds": folder_ids,
    }


def delete_folders_request(folder_ids: list[str], timeout: float = 10.0) -> WebSocketRequest:
    """Builds a delete-folders websocket request."""
    return request_from_payload_builder(OPCODE_DELETE_FOLDERS, delete_folders_payload, folder_ids, timeout=timeout)


def sync_folder_chats_payload(folder_id: str, user_chat_ids: list[int | str]) -> dict[str, Any]:
    """Builds the payload to sync folder chats."""
    return {
        "folderId": folder_id,
        "userChatIds": user_chat_ids,
    }


def sync_folder_chats_request(
    folder_id: str,
    user_chat_ids: list[int | str],
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a sync-folder-chats websocket request."""
    return request_from_payload_builder(
        OPCODE_SYNC_FOLDER_CHATS,
        sync_folder_chats_payload,
        folder_id,
        user_chat_ids,
        timeout=timeout,
    )


def get_audio_sources_payload(
    audio_id: int | str,
    chat_id: int | str | None,
    message_id: int | str | None,
    token: str | None = None,
) -> dict[str, Any]:
    """Builds the payload to request voice message direct audio URLs."""
    payload = {
        "audioId": audio_id,
    }
    if chat_id is not None:
        payload["chatId"] = chat_id
    if message_id is not None:
        payload["messageId"] = message_id
    if token is not None:
        payload["token"] = token
    return payload


def get_audio_sources_request(
    audio_id: int | str,
    chat_id: int | str | None = None,
    message_id: int | str | None = None,
    token: str | None = None,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds an audio-sources websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_AUDIO_SOURCES,
        get_audio_sources_payload,
        audio_id,
        chat_id,
        message_id,
        token,
        timeout=timeout,
    )


def sync_banners_payload(sync_time: int | float) -> dict[str, Any]:
    """Builds the payload to sync display banners."""
    return {
        "bannersSync": sync_time,
    }


def sync_banners_request(sync_time: int | float, timeout: float = 10.0) -> WebSocketRequest:
    """Builds a banners-sync websocket request."""
    return request_from_payload_builder(OPCODE_SYNC_BANNERS, sync_banners_payload, sync_time, timeout=timeout)


def vote_poll_payload(
    chat_id: int | str,
    message_id: int | str,
    poll_id: int | str,
    answers_ids: list[int | str],
) -> dict[str, Any]:
    """Builds the payload to vote in a group chat poll."""
    return {
        "chatId": chat_id,
        "messageId": message_id,
        "pollId": poll_id,
        "answersIds": answers_ids,
    }


def vote_poll_request(
    chat_id: int | str,
    message_id: int | str,
    poll_id: int | str,
    answers_ids: list[int | str],
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a vote-poll websocket request."""
    return request_from_payload_builder(
        OPCODE_VOTE_POLL,
        vote_poll_payload,
        chat_id,
        message_id,
        poll_id,
        answers_ids,
        timeout=timeout,
    )


def get_poll_voters_payload(
    chat_id: int | str,
    message_id: int | str,
    poll_id: int | str,
    answer_id: int | str,
    marker: str | None = None,
    count: int = 30,
) -> dict[str, Any]:
    """Builds the payload to get voters list for a poll option."""
    payload = {
        "chatId": chat_id,
        "messageId": message_id,
        "pollId": poll_id,
        "answerId": answer_id,
        "count": count,
    }
    if marker is not None:
        payload["marker"] = marker
    return payload


def get_poll_voters_request(
    chat_id: int | str,
    message_id: int | str,
    poll_id: int | str,
    answer_id: int | str,
    marker: str | None = None,
    count: int = 30,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a poll-voters websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_POLL_VOTERS,
        get_poll_voters_payload,
        chat_id,
        message_id,
        poll_id,
        answer_id,
        marker,
        count,
        timeout=timeout,
    )


def sync_polls_payload(chat_id: int | str, polls: list[dict[str, Any]]) -> dict[str, Any]:
    """Builds the payload to sync multiple polls."""
    return {
        "chatId": chat_id,
        "polls": polls,
    }


def sync_polls_request(
    chat_id: int | str,
    polls: list[dict[str, Any]],
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a polls-sync websocket request."""
    return request_from_payload_builder(
        OPCODE_SYNC_POLLS,
        sync_polls_payload,
        chat_id,
        polls,
        timeout=timeout,
    )


def user_info_payload(user_ids: list[int | str]) -> dict[str, Any]:
    """Builds the payload to retrieve detailed contact profiles."""
    return {
        "contactIds": user_ids,
    }


def user_info_request(
    user_ids: list[int | str],
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a get-user-info websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_USER_INFO,
        user_info_payload,
        user_ids,
        timeout=timeout,
    )


def join_chat_payload(chat_id: int | str, invite_link: str | None = None) -> dict[str, Any]:
    """Builds the payload to join a chat via invite link or direct join."""
    payload: dict[str, Any] = {
        "chatId": chat_id,
    }
    if invite_link is not None:
        payload["inviteLink"] = invite_link
    return payload


def join_chat_request(
    chat_id: int | str,
    invite_link: str | None = None,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a join-chat websocket request."""
    return request_from_payload_builder(
        OPCODE_JOIN_CHAT,
        join_chat_payload,
        chat_id,
        invite_link,
        timeout=timeout,
    )


def chat_history_payload(
    chat_id: int | str,
    count: int = 50,
    offset: int = 0,
    from_message_id: int | str | None = None,
) -> dict[str, Any]:
    """Builds the payload to fetch paginated chat history."""
    payload: dict[str, Any] = {
        "chatId": chat_id,
        "count": count,
        "offset": offset,
    }
    if from_message_id is not None:
        payload["fromMessageId"] = from_message_id
    return payload


def chat_history_request(
    chat_id: int | str,
    count: int = 50,
    offset: int = 0,
    from_message_id: int | str | None = None,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a chat-history-fetch websocket request."""
    return request_from_payload_builder(
        OPCODE_GET_CHAT_HISTORY,
        chat_history_payload,
        chat_id,
        count,
        offset,
        from_message_id,
        timeout=timeout,
    )


def delete_messages_payload(
    chat_id: int | str,
    message_ids: list[int | str],
    for_everyone: bool = True,
) -> dict[str, Any]:
    """Builds the payload to delete messages."""
    return {
        "chatId": chat_id,
        "messageIds": message_ids,
        "forEveryone": for_everyone,
    }


def delete_messages_request(
    chat_id: int | str,
    message_ids: list[int | str],
    for_everyone: bool = True,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a delete-messages websocket request."""
    return request_from_payload_builder(
        OPCODE_DELETE_MESSAGE,
        delete_messages_payload,
        chat_id,
        message_ids,
        for_everyone,
        timeout=timeout,
    )


def pin_message_payload(
    chat_id: int | str,
    message_id: int | str,
    pin: bool = True,
    notify: bool = True,
) -> dict[str, Any]:
    """Builds the payload to pin or unpin a message."""
    return {
        "chatId": chat_id,
        "messageId": message_id,
        "pin": pin,
        "notify": notify,
    }


def pin_message_request(
    chat_id: int | str,
    message_id: int | str,
    pin: bool = True,
    notify: bool = True,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds a pin-message websocket request."""
    return request_from_payload_builder(
        OPCODE_PIN_MESSAGE,
        pin_message_payload,
        chat_id,
        message_id,
        pin,
        notify,
        timeout=timeout,
    )


def typing_payload(chat_id: int | str, action: str = "TYPING") -> dict[str, Any]:
    """Builds the typing broadcast payload."""
    return {
        "chatId": chat_id,
        "action": action,
    }


def typing_request(
    chat_id: int | str,
    action: str = "TYPING",
    timeout: float = 5.0,
) -> WebSocketRequest:
    """Builds a typing-status websocket request."""
    return request_from_payload_builder(
        OPCODE_TYPING,
        typing_payload,
        chat_id,
        action,
        timeout=timeout,
    )


def update_profile_payload(
    *,
    first_name: str | None = None,
    last_name: str | None = None,
    link: str | None = None,
    description: str | None = None,
    photo_id: int | str | None = None,
    photo_token: str | None = None,
    avatar_type: str | None = None,
) -> dict[str, Any]:
    """Builds the payload to update profile details (name, bio, username, avatar)."""
    payload: dict[str, Any] = {}
    if first_name is not None:
        payload["firstName"] = first_name
    if last_name is not None:
        payload["lastName"] = last_name
    if link is not None:
        payload["link"] = link
    if description is not None:
        payload["description"] = description
    if photo_id is not None:
        payload["photoId"] = photo_id
    if photo_token is not None:
        payload["photoToken"] = photo_token
    if avatar_type is not None:
        payload["avatarType"] = avatar_type
    return payload


def update_profile_request(
    *,
    first_name: str | None = None,
    last_name: str | None = None,
    link: str | None = None,
    description: str | None = None,
    photo_id: int | str | None = None,
    photo_token: str | None = None,
    avatar_type: str | None = None,
    timeout: float = 10.0,
) -> WebSocketRequest:
    """Builds an update-profile websocket request."""
    return request_from_payload_builder(
        OPCODE_UPDATE_PROFILE,
        update_profile_payload,
        first_name=first_name,
        last_name=last_name,
        link=link,
        description=description,
        photo_id=photo_id,
        photo_token=photo_token,
        avatar_type=avatar_type,
        timeout=timeout,
    )


def is_response_frame(frame: dict[str, Any]) -> bool:
    """Returns whether a websocket frame is a response frame."""
    return frame.get("cmd") == COMMAND_RESPONSE


def is_error_frame(frame: dict[str, Any]) -> bool:
    """Returns whether a websocket frame is an error response."""
    return frame.get("cmd") == COMMAND_ERROR


def is_new_message_frame(frame: dict[str, Any]) -> bool:
    """Returns whether a websocket frame is a new-message update."""
    return frame.get("cmd") == COMMAND_REQUEST and frame.get("opcode") == OPCODE_NEW_MESSAGE
