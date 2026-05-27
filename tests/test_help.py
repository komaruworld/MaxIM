import pathlib
import tempfile
import unittest
from unittest import mock

import userbot.client
import userbot.manager
import userbot.modulekit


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

    async def test_help_uses_modulekit_metadata(self) -> None:
        @userbot.modulekit.module(name="Custom Tools", description="Описание из модуля.")
        class CustomToolsModule(userbot.modulekit.Module):
            @userbot.modulekit.command(
                name="hello",
                description="Описание команды из декоратора.",
                usage=".hello",
            )
            async def hello_cmd(self, event):
                await event.edit("hello")

        self.manager.register_module(CustomToolsModule)

        event = FakeEvent(".help")
        await self.manager.command_registry[".help"](event)

        self.assertIn("📦 Системные", event.edited_text)
        self.assertIn("📦 Утилиты", event.edited_text)
        self.assertIn("📦 Приколы", event.edited_text)
        self.assertIn("📦 Другое", event.edited_text)
        self.assertNotIn("Описание из модуля.", event.edited_text)
        self.assertIn(".hello", event.edited_text)
        self.assertIn(".contact", event.edited_text)

        module_event = FakeEvent(".help custom tools")
        await self.manager.command_registry[".help"](module_event)

        self.assertIn("📦 Custom Tools", module_event.edited_text)
        self.assertIn("Описание из модуля.", module_event.edited_text)

        group_event = FakeEvent(".help утилиты")
        await self.manager.command_registry[".help"](group_event)

        self.assertIn("📦 Утилиты", group_event.edited_text)
        self.assertIn(".contact", group_event.edited_text)

        command_event = FakeEvent(".help hello")
        await self.manager.command_registry[".help"](command_event)

        self.assertIn("Описание команды из декоратора.", command_event.edited_text)
        self.assertIn(".hello", command_event.edited_text)


if __name__ == "__main__":
    unittest.main()
