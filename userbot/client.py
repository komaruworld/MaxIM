"""Userbot application adapter for the reusable MAX client."""

import asyncio
import os
from typing import Any

import maxlib.client
import maxlib.paths
import maxlib.storage
import userbot.events
import userbot.i18n


class I18nHelper:
    """Compatibility helper for language preferences."""

    def __init__(self, client: "UserbotClient") -> None:
        self.client = client

    def get_lang(self) -> str:
        """Returns the active language."""
        return self.client.db.get("settings", "lang", "ru")

    def set_lang(self, lang: str) -> bool:
        """Stores the active language if supported."""
        if lang not in {"ru", "en"}:
            return False
        self.client.db.set("settings", "lang", lang)
        return True

    def available(self) -> list[str]:
        """Returns supported language codes."""
        return ["ru", "en"]


class UserbotClient(maxlib.client.MaxClient):
    """MAX client adapter that dispatches updates into the plugin manager."""

    def __init__(self, token: str, viewer_id: str, device_id: str) -> None:
        super().__init__(token=token, viewer_id=viewer_id, device_id=device_id)
        database_file = os.getenv(
            "MAXIM_DATABASE_FILE",
            str(maxlib.paths.project_path("database.json")),
        )
        self.db = maxlib.storage.JsonDatabase(database_file)
        self.i18n = userbot.i18n.I18n(self.db)
        self.plugin_manager: Any = None

    async def handle_message_update(self, raw_data: dict[str, Any]) -> None:
        """Schedules plugin dispatch for a MAX new-message update."""
        if self.plugin_manager is None:
            return
        event = userbot.events.MessageEvent(self, raw_data)
        asyncio.create_task(self.plugin_manager.dispatch(event))
