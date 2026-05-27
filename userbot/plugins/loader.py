import asyncio
import os
import shutil
import urllib.request
from pathlib import Path

from userbot import utils
from userbot.manager import Module, command


class LoaderModule(Module):
    """Load and unload extra modules at runtime."""

    def _module_path(self, name):
        safe_name = utils.normalize_module_name(name)
        if not safe_name.endswith(".py"):
            safe_name += ".py"
        return self.client.plugin_manager.loaded_modules_dir / safe_name

    def _custom_module_path(self, name):
        safe_name = utils.normalize_module_name(name)
        if not safe_name.endswith(".py"):
            safe_name += ".py"
        return self.client.plugin_manager.custom_plugins_dir / safe_name

    async def _download(self, url):
        def fetch():
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "MAX-userbot"},
            )
            with urllib.request.urlopen(request, timeout=15) as response:
                return response.read().decode("utf-8")

        return await asyncio.to_thread(fetch)

    @command(name="loadmod", prefix=".", aliases=["lm"])
    async def loadmod_cmd(self, event):
        """path or url - load a Python module."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit(
                self.t(
                    "loader.usage_load",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return

        source = event.args_raw.strip()
        manager = self.client.plugin_manager

        try:
            if source.startswith(("http://", "https://")):
                await event.edit(self.t("loader.downloading"))
                code = await self._download(source)
                name = Path(source.split("?", 1)[0]).name or "remote_module.py"
                target = self._module_path(name)
                target.write_text(code, encoding="utf-8")
            else:
                source_path = Path(source).expanduser()
                if not source_path.is_absolute():
                    source_path = Path(os.getcwd()) / source_path
                if not source_path.exists():
                    await event.edit(self.t("loader.file_not_found", path=utils.escape_html(source)))
                    return
                target = self._module_path(source_path.name)
                shutil.copyfile(source_path, target)

            loaded = manager.load_plugin_file(target)
            if not loaded:
                await event.edit(self.t("loader.no_classes"))
                return

            await event.edit(
                self.t(
                    "loader.loaded",
                    modules=", ".join(utils.escape_html(item.__class__.__name__) for item in loaded),
                )
            )
        except Exception as exc:
            await event.edit(self.t("loader.load_failed", error=utils.escape_html(exc)))

    @command(name="mload", prefix=".")
    async def mload_cmd(self, event):
        """path or url - permanently load a Python module into custom_plugins."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit(
                self.t(
                    "loader.usage_mload",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return

        source = event.args_raw.strip()
        manager = self.client.plugin_manager

        try:
            if source.startswith(("http://", "https://")):
                await event.edit(self.t("loader.downloading"))
                code = await self._download(source)
                name = Path(source.split("?", 1)[0]).name or "remote_module.py"
                target = self._custom_module_path(name)
                target.write_text(code, encoding="utf-8")
            else:
                source_path = Path(source).expanduser()
                if not source_path.is_absolute():
                    source_path = Path(os.getcwd()) / source_path
                if not source_path.exists():
                    await event.edit(self.t("loader.file_not_found", path=utils.escape_html(source)))
                    return
                target = self._custom_module_path(source_path.name)
                shutil.copyfile(source_path, target)

            loaded = manager.load_plugin_file(target)
            if not loaded:
                await event.edit(self.t("loader.no_classes"))
                return

            await event.edit(
                self.t(
                    "loader.mloaded",
                    modules=", ".join(utils.escape_html(item.__class__.__name__) for item in loaded),
                )
            )
        except Exception as exc:
            await event.edit(self.t("loader.load_failed", error=utils.escape_html(exc)))

    @command(name="unloadmod", prefix=".", aliases=["ulm"])
    async def unloadmod_cmd(self, event):
        """module [-d] - unload a module. Use -d to delete its file."""
        if not event.is_self:
            return

        if not event.args:
            await event.edit(
                self.t(
                    "loader.usage_unload",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return

        delete_file = "-d" in event.args or "--delete" in event.args
        target = next((arg for arg in event.args if not arg.startswith("-")), "")
        ok, result = self.client.plugin_manager.unload_module(target, delete_file=delete_file)
        if not ok:
            await event.edit(self.t("common.command_not_found"))
            return

        suffix = self.t("loader.and_deleted") if delete_file else ""
        await event.edit(self.t("loader.unloaded", module=utils.escape_html(result), suffix=suffix))

    @command(name="ml", prefix=".")
    async def ml_cmd(self, event):
        """Show loaded module origins."""
        if not event.is_self:
            return

        manager = self.client.plugin_manager
        lines = [self.t("loader.loaded_modules")]
        for module in manager.modules:
            origin = getattr(module, "__origin__", "") or self.t("common.unknown")
            lines.append(
                f"{module.__class__.__name__} - {origin}"
            )
        await event.edit("\n".join(lines))
