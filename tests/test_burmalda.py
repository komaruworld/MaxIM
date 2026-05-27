import pathlib
import tempfile
import unittest

import maxlib.storage
from userbot.plugins.burmalda import HIDDEN_TEXT, MESSAGES_KEY, NAMESPACE, BurmaldaModule


class FakePluginManager:
    def get_prefix(self):
        return "."


class FakeI18n:
    def t(self, key, **kwargs):
        if key == "burmalda.usage":
            return f"Usage: {kwargs['prefix']}bm text"
        return key


class FakeClient:
    def __init__(self, database):
        self.db = database
        self.i18n = FakeI18n()
        self.plugin_manager = FakePluginManager()
        self.edits = []

    async def edit_message(self, chat_id, message_id, text):
        self.edits.append((chat_id, message_id, text))
        return {"ok": True}


class FakeEvent:
    def __init__(
        self,
        *,
        text,
        is_self,
        chat_id="chat",
        message_id="message",
        sender_id="sender",
        reply_msg_id=None,
        replied_message=None,
    ):
        self.text = text
        self.is_self = is_self
        self.chat_id = chat_id
        self.message_id = message_id
        self.sender_id = sender_id
        self.reply_msg_id = reply_msg_id
        self.replied_message = replied_message
        self.edited_text = None

    @property
    def args_raw(self):
        parts = self.text.strip().split(maxsplit=1)
        if len(parts) > 1:
            return parts[1]
        return ""

    async def edit(self, text):
        self.edited_text = text


class BurmaldaModuleTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addAsyncCleanup(self._cleanup_tmpdir)
        database_file = pathlib.Path(self.tmpdir.name) / "database.json"
        self.database = maxlib.storage.JsonDatabase(database_file)
        self.client = FakeClient(self.database)
        self.module = BurmaldaModule(self.client)

    async def _cleanup_tmpdir(self):
        self.tmpdir.cleanup()

    async def test_bm_command_hides_message_and_stores_original_text(self):
        event = FakeEvent(text=".bm secret text", is_self=True, sender_id="viewer")

        await self.module.bm_cmd(event)

        self.assertEqual(event.edited_text, HIDDEN_TEXT)
        stored = self.database.get(NAMESPACE, MESSAGES_KEY, {})
        self.assertEqual(stored["chat:message"]["text"], "secret text")
        self.assertEqual(stored["chat:message"]["sender_id"], "viewer")

    async def test_watcher_reveals_on_case_insensitive_reply(self):
        self.database.set(
            NAMESPACE,
            MESSAGES_KEY,
            {"chat:hidden": {"text": "open text", "sender_id": "viewer"}},
        )
        event = FakeEvent(
            text="БуРмАлДа",
            is_self=False,
            message_id="reply",
            reply_msg_id="hidden",
        )

        await self.module.watcher(event)

        self.assertEqual(self.client.edits, [("chat", "hidden", "open text")])
        self.assertEqual(self.database.get(NAMESPACE, MESSAGES_KEY, {}), {})

    async def test_watcher_ignores_non_reply_trigger(self):
        self.database.set(
            NAMESPACE,
            MESSAGES_KEY,
            {"chat:hidden": {"text": "open text", "sender_id": "viewer"}},
        )
        event = FakeEvent(text="бурмалда", is_self=False)

        await self.module.watcher(event)

        self.assertEqual(self.client.edits, [])
        self.assertIn("chat:hidden", self.database.get(NAMESPACE, MESSAGES_KEY, {}))


if __name__ == "__main__":
    unittest.main()
