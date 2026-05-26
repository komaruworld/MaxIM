import pathlib
import tempfile
import unittest
from unittest import mock

import userbot.client
import userbot.manager


class FakeEvent:
    def __init__(self, text: str) -> None:
        self.is_self = True
        self.text = text
        self.edited_text = ""

    async def edit(self, text: str) -> None:
        self.edited_text = text


class HelpModuleTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.addAsyncCleanup(self._cleanup_tmpdir)
        database_file = pathlib.Path(self.tmpdir.name) / "database.json"
        self.env_patch = mock.patch.dict(
            "os.environ",
            {"MAXIM_DATABASE_FILE": str(database_file)},
        )
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)

        self.client = userbot.client.UserbotClient("token", "viewer", "device")
        self.client.i18n.set_lang("ru")
        self.manager = userbot.manager.PluginManager(self.client)
        self.client.plugin_manager = self.manager
        self.manager.load_plugins()

    async def _cleanup_tmpdir(self) -> None:
        self.tmpdir.cleanup()

    async def test_help_command_uses_russian_i18n_description(self) -> None:
        event = FakeEvent(".help e")

        await self.manager.command_registry[".help"](event)

        self.assertIn("Команда: .e", event.edited_text)
        self.assertIn("Описание: Выполнить Python-код", event.edited_text)
        self.assertNotIn("Нет описания", event.edited_text)
        self.assertNotIn("Run Python code", event.edited_text)

    async def test_all_registered_commands_and_modules_have_russian_descriptions(self) -> None:
        ru_pack = self.client.i18n._packs["ru"]
        commands = sorted({command.lstrip(".") for command in self.manager.command_registry})
        modules = sorted({module.__class__.__name__.replace("Module", "").lower() for module in self.manager.modules})

        missing_commands = [command for command in commands if f"help.desc.{command}" not in ru_pack]
        missing_modules = [module for module in modules if f"help.desc.{module}" not in ru_pack]

        self.assertEqual(missing_commands, [])
        self.assertEqual(missing_modules, [])


if __name__ == "__main__":
    unittest.main()
