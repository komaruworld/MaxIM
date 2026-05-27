"""Reusable wrappers for MAX users, chats, and organizations."""

import dataclasses
from typing import Any


@dataclasses.dataclass(frozen=True)
class User:
    """Read-only wrapper around a MAX user/profile object."""

    raw: dict[str, Any]

    @property
    def id(self) -> Any:
        """Returns the user id."""
        return self.raw.get("id") or self.raw.get("userId")

    @property
    def name(self) -> str:
        """Returns a display name assembled from common profile fields."""
        display_name = self.raw.get("name") or self.raw.get("displayName") or self.raw.get("title")
        if isinstance(display_name, str) and display_name:
            return display_name

        parts = []
        for value in (self.first_name, self.last_name):
            if isinstance(value, str) and value:
                parts.append(value)
        return " ".join(parts)

    @property
    def first_name(self) -> str:
        """Returns the first name if present."""
        first_name = self.raw.get("firstName") or self.raw.get("first_name")
        if not isinstance(first_name, str):
            name = _primary_name(self.raw)
            first_name = name.get("firstName") or name.get("first_name")
        return first_name if isinstance(first_name, str) else ""

    @property
    def last_name(self) -> str:
        """Returns the last name if present."""
        last_name = self.raw.get("lastName") or self.raw.get("last_name")
        if not isinstance(last_name, str):
            name = _primary_name(self.raw)
            last_name = name.get("lastName") or name.get("last_name")
        return last_name if isinstance(last_name, str) else ""

    @property
    def username(self) -> str | None:
        """Returns the username/login if present."""
        username = self.raw.get("username") or self.raw.get("login") or self.raw.get("nickname")
        return username if isinstance(username, str) else None

    @property
    def link(self) -> str | None:
        """Returns the public profile link slug if present."""
        link = self.raw.get("link") or self.username
        return link if isinstance(link, str) else None

    @property
    def bio(self) -> str:
        """Returns the profile bio/description if present."""
        bio = self.raw.get("description") or self.raw.get("bio") or self.raw.get("about")
        return bio if isinstance(bio, str) else ""

    @property
    def is_bot(self) -> bool:
        """Returns whether this profile is marked as a bot."""
        return bool(self.raw.get("bot") or self.raw.get("isBot"))


@dataclasses.dataclass(frozen=True)
class Chat:
    """Read-only wrapper around a MAX chat object."""

    raw: dict[str, Any]

    @property
    def id(self) -> Any:
        """Returns the chat id."""
        return self.raw.get("id") or self.raw.get("chatId")

    @property
    def title(self) -> str:
        """Returns the chat title/name."""
        title = self.raw.get("title") or self.raw.get("name") or self.raw.get("displayName")
        return title if isinstance(title, str) else ""

    @property
    def type(self) -> str:
        """Returns the chat type."""
        chat_type = self.raw.get("type") or self.raw.get("chatType")
        return chat_type if isinstance(chat_type, str) else ""

    @property
    def members_count(self) -> int | None:
        """Returns members count if present."""
        count = self.raw.get("membersCount") or self.raw.get("participantsCount")
        return count if isinstance(count, int) else None

    @property
    def is_channel(self) -> bool:
        """Returns whether the chat looks like a channel."""
        return self.type.upper() in {"CHANNEL", "PUBLIC_CHANNEL"}


@dataclasses.dataclass(frozen=True)
class Organization:
    """Read-only wrapper around a MAX organization object."""

    raw: dict[str, Any]

    @property
    def id(self) -> Any:
        """Returns the organization id."""
        return self.raw.get("id") or self.raw.get("organizationId")

    @property
    def title(self) -> str:
        """Returns the organization title/name."""
        title = self.raw.get("title") or self.raw.get("name")
        return title if isinstance(title, str) else ""

    @property
    def description(self) -> str:
        """Returns the organization description."""
        description = self.raw.get("description")
        return description if isinstance(description, str) else ""


@dataclasses.dataclass(frozen=True)
class Folder:
    """Read-only wrapper around a MAX custom chat folder object."""

    raw: dict[str, Any]

    @property
    def id(self) -> Any:
        """Returns the folder id."""
        return self.raw.get("id") or self.raw.get("folderId")

    @property
    def title(self) -> str:
        """Returns the folder title."""
        title = self.raw.get("title") or self.raw.get("name")
        return title if isinstance(title, str) else ""

    @property
    def included_chat_ids(self) -> list[Any]:
        """Returns chat ids included in the folder."""
        return _as_scalar_list(self.raw.get("include") or self.raw.get("includedChatIds"))

    @property
    def favorite_chat_ids(self) -> list[Any]:
        """Returns chat ids marked as favorite in the folder."""
        return _as_scalar_list(self.raw.get("favorites") or self.raw.get("favoriteChatIds"))

    @property
    def filters(self) -> list[Any]:
        """Returns folder filters."""
        return _as_scalar_list(self.raw.get("filters"))

    @property
    def options(self) -> list[Any]:
        """Returns folder options."""
        return _as_scalar_list(self.raw.get("options"))


def users_from_response(response: dict[str, Any]) -> list[User]:
    """Extracts user wrappers from common MAX user-info response shapes."""
    return [User(item) for item in _objects_from_response(response, ("users", "profiles", "contacts", "items"))]


def chats_from_response(response: dict[str, Any]) -> list[Chat]:
    """Extracts chat wrappers from common MAX chat response shapes."""
    return [Chat(item) for item in _objects_from_response(response, ("chats", "chatList", "items"))]


def organizations_from_response(response: dict[str, Any]) -> list[Organization]:
    """Extracts organization wrappers from common MAX organization response shapes."""
    return [
        Organization(item)
        for item in _objects_from_response(response, ("organizations", "orgs", "items"))
    ]


def folders_from_response(response: dict[str, Any]) -> list[Folder]:
    """Extracts folder wrappers from common MAX folder response shapes."""
    return [Folder(item) for item in _objects_from_response(response, ("folders", "folderList", "items"))]


def chat_from_response(response: dict[str, Any]) -> Chat | None:
    """Extracts a single chat object from common MAX response shapes."""
    chat = _object_from_response(response, ("chat", "conversation", "payload", "result"))
    return Chat(chat) if chat is not None else None


def user_from_response(response: dict[str, Any]) -> User | None:
    """Extracts a single user object from common MAX response shapes."""
    user = _object_from_response(response, ("user", "profile", "payload", "result"))
    return User(user) if user is not None else None


def _objects_from_response(response: dict[str, Any], keys: tuple[str, ...]) -> list[dict[str, Any]]:
    for key in keys:
        value = response.get(key)
        items = _as_object_list(value)
        if items:
            return items

    for wrapper_key in ("payload", "result", "data"):
        wrapped = response.get(wrapper_key)
        if isinstance(wrapped, dict):
            items = _objects_from_response(wrapped, keys)
            if items:
                return items
    return []


def _object_from_response(response: dict[str, Any], keys: tuple[str, ...]) -> dict[str, Any] | None:
    for key in keys:
        value = response.get(key)
        if isinstance(value, dict):
            return value
    return None


def _as_object_list(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        return [item for item in value.values() if isinstance(item, dict)]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def _primary_name(raw: dict[str, Any]) -> dict[str, Any]:
    names = raw.get("names")
    if not isinstance(names, list):
        return {}
    for item in names:
        if isinstance(item, dict) and item.get("type") == "ONEME":
            return item
    for item in names:
        if isinstance(item, dict):
            return item
    return {}


def _as_scalar_list(value: Any) -> list[Any]:
    if not isinstance(value, list):
        return []
    return [item for item in value if item is not None and not isinstance(item, (dict, list))]
