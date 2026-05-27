import os
import sys
import inspect
import importlib.util
import logging
from pathlib import Path
import maxlib.paths

SETTINGS_NS = "settings"
logger = logging.getLogger(__name__)

def command(name=None, prefix=".", aliases=None, description=None, usage=None):
    """Decorator to mark a Module method as a userbot command."""
    def decorator(func):
        func.is_command = True
        func.command_name = name or func.__name__
        func.prefix = prefix
        func.aliases = aliases or []
        func.command_description = description
        func.command_usage = usage
        return func
    return decorator

class Module:
    """Base class for all userbot plugins/modules."""
    def __init__(self, client):
        self.client = client
        self.db = client.db
        self.commands = {}

        # Scan methods for command tags
        for name, method in inspect.getmembers(self, predicate=inspect.ismethod):
            if hasattr(method, 'is_command'):
                cmd_name = method.command_name
                prefix = method.prefix
                full_cmd = f"{prefix}{cmd_name}"
                self.commands[full_cmd] = method

                # Register aliases as well
                for alias in method.aliases:
                    self.commands[f"{prefix}{alias}"] = method

    def t(self, key, **kwargs):
        """Translates a key based on the client's current language configuration."""
        return self.client.i18n.t(key, **kwargs)

class PluginManager:
    """Manages dynamic loading of userbot plugins and routes message commands."""
    def __init__(self, client):
        self.client = client
        self.modules = []
        self.command_registry = {}  # prefix+command -> bound method

        # Paths
        self.loaded_modules_dir = maxlib.paths.project_path("userbot", "plugins")
        self.loaded_modules_dir.mkdir(parents=True, exist_ok=True)
        self.custom_plugins_dir = maxlib.paths.project_path("userbot", "custom_plugins")
        self.custom_plugins_dir.mkdir(parents=True, exist_ok=True)

    @property
    def prefix(self):
        return self.client.db.get(SETTINGS_NS, "prefix", ".")

    @property
    def aliases(self):
        return self.client.db.get(SETTINGS_NS, "aliases", {})

    def get_prefix(self):
        return self.prefix

    def set_prefix(self, new_prefix):
        self.client.db.set(SETTINGS_NS, "prefix", new_prefix)
        self.rebuild_registry()

    def add_alias(self, alias, target):
        aliases = self.aliases
        # Strip prefixes
        alias = alias.lstrip(".")
        target = target.lstrip(".")
        aliases[alias] = target
        self.client.db.set(SETTINGS_NS, "aliases", aliases)
        self.rebuild_registry()
        return True

    def remove_alias(self, alias):
        aliases = self.aliases
        alias = alias.lstrip(".")
        if alias in aliases:
            del aliases[alias]
            self.client.db.set(SETTINGS_NS, "aliases", aliases)
            self.rebuild_registry()
            return True
        return False

    def register_module(self, module_class):
        """Instantiates and registers a Module class, adding its commands to the registry."""
        # Check if already registered
        for existing in self.modules:
            if existing.__class__.__name__ == module_class.__name__:
                self.modules.remove(existing)

        module_instance = module_class(self.client)
        self.modules.append(module_instance)
        self.rebuild_registry()
        logger.info("Registered module: %s", module_class.__name__)

    def unload_module(self, module_name, delete_file=False):
        """Unloads a module and optionally deletes its file."""
        target_mod = None
        for mod in self.modules:
            name = mod.__class__.__name__
            if name.lower() == module_name.lower() or name.lower().replace("module", "") == module_name.lower():
                target_mod = mod
                break

        if not target_mod:
            return False, "Module not found"

        self.modules.remove(target_mod)
        self.rebuild_registry()

        mod_name = target_mod.__class__.__name__

        if delete_file:
            # Try to delete the python file
            file_stem = mod_name.lower().replace("module", "")
            for file in self.loaded_modules_dir.listdir() if hasattr(self.loaded_modules_dir, 'listdir') else os.listdir(self.loaded_modules_dir):
                if file.lower().startswith(file_stem) and file.endswith(".py"):
                    try:
                        os.remove(self.loaded_modules_dir / file)
                    except:
                        pass
            if hasattr(self, "custom_plugins_dir") and self.custom_plugins_dir.exists():
                for file in os.listdir(self.custom_plugins_dir):
                    if file.lower().startswith(file_stem) and file.endswith(".py"):
                        try:
                            os.remove(self.custom_plugins_dir / file)
                        except:
                            pass

        return True, mod_name

    def toggle_module(self, name):
        """Disables or enables a module."""
        # Find matching module key
        module_key = None
        for mod in self.modules:
            m_name = mod.__class__.__name__
            if m_name.lower() == name.lower() or m_name.lower().replace("module", "") == name.lower():
                module_key = m_name
                break

        if not module_key:
            return None, "Module not found"

        disabled_modules = self.client.db.get(SETTINGS_NS, "disabled_modules", [])
        if module_key in disabled_modules:
            # Enable it
            disabled_modules = [x for x in disabled_modules if x != module_key]
            state = False # False = disabled is False (enabled)
        else:
            # Disable it
            disabled_modules.append(module_key)
            state = True # True = disabled is True (disabled)

        self.client.db.set(SETTINGS_NS, "disabled_modules", disabled_modules)
        self.rebuild_registry()
        return state, module_key

    def toggle_command(self, mod_or_cmd, cmd_name=None):
        """Disables or enables a command."""
        # If single argument, find command in active registry
        target_cmd = None
        module_key = None

        if cmd_name is None:
            # Search command
            cmd_search = mod_or_cmd
            if not cmd_search.startswith("."):
                cmd_search = f".{cmd_search}"

            for full_cmd, method in self.command_registry.items():
                if full_cmd.endswith(cmd_search):
                    target_cmd = full_cmd.lstrip(".")
                    module_key = method.__self__.__class__.__name__
                    break
        else:
            # Module and command name provided
            mod_search = mod_or_cmd
            cmd_search = cmd_name.lstrip(".")
            for mod in self.modules:
                m_name = mod.__class__.__name__
                if m_name.lower() == mod_search.lower() or m_name.lower().replace("module", "") == mod_search.lower():
                    module_key = m_name
                    target_cmd = cmd_search
                    break

        if not target_cmd or not module_key:
            return None, "Command not found"

        disabled_commands = self.client.db.get(SETTINGS_NS, "disabled_commands", {})
        if module_key not in disabled_commands:
            disabled_commands[module_key] = []

        if target_cmd in disabled_commands[module_key]:
            # Enable it
            disabled_commands[module_key] = [x for x in disabled_commands[module_key] if x != target_cmd]
            state = False
        else:
            # Disable it
            disabled_commands[module_key].append(target_cmd)
            state = True

        self.client.db.set(SETTINGS_NS, "disabled_commands", disabled_commands)
        self.rebuild_registry()
        return state, target_cmd

    def lookup(self, name):
        """Looks up a loaded module instance by name."""
        for mod in self.modules:
            m_name = mod.__class__.__name__
            if m_name.lower() == name.lower() or m_name.lower().replace("module", "") == name.lower():
                return mod
        return None

    def rebuild_registry(self):
        """Rebuilds the active command registry based on prefix, aliases, and disabled lists."""
        self.command_registry.clear()

        disabled_modules = self.client.db.get(SETTINGS_NS, "disabled_modules", [])
        disabled_commands = self.client.db.get(SETTINGS_NS, "disabled_commands", {})
        prefix = self.prefix

        for mod in self.modules:
            mod_name = mod.__class__.__name__
            if mod_name in disabled_modules:
                continue

            mod_disabled_cmds = disabled_commands.get(mod_name, [])

            for cmd_tag, method in mod.commands.items():
                cmd_pure = cmd_tag.lstrip(".")
                if cmd_pure in mod_disabled_cmds:
                    continue

                full_cmd = f"{prefix}{cmd_pure}"
                self.command_registry[full_cmd] = method

    def load_plugin_file(self, filepath):
        """Loads and compiles a Python plugin file dynamically at runtime."""
        filepath = Path(filepath)
        if not filepath.exists():
            return []

        module_name = f"userbot.plugins.runtime_{filepath.stem}"
        try:
            spec = importlib.util.spec_from_file_location(module_name, str(filepath))
            if spec is None or spec.loader is None:
                return []
            imported_module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = imported_module
            spec.loader.exec_module(imported_module)

            loaded = []
            for name, cls in inspect.getmembers(imported_module, inspect.isclass):
                if issubclass(cls, Module) and cls != Module:
                    cls.__origin__ = filepath.name
                    self.register_module(cls)
                    loaded.append(cls)
            return loaded
        except Exception as e:
            logger.exception("Error compiling loaded file %s: %s", filepath, e)
            raise e

    def load_plugins(self, plugins_dir=None):
        """Dynamically scans and loads all Module subclasses from the plugins directory."""
        if plugins_dir is None:
            plugins_dir = self.loaded_modules_dir

        logger.info("Loading userbot plugins.")
        import sys
        if str(plugins_dir) not in sys.path:
            sys.path.insert(0, str(plugins_dir.parent))

        for file in os.listdir(plugins_dir):
            if file.endswith(".py") and file != "__init__.py":
                module_name = file[:-3]
                try:
                    imported_module = importlib.import_module(f"userbot.plugins.{module_name}")
                    importlib.reload(imported_module)

                    for name, cls in inspect.getmembers(imported_module, inspect.isclass):
                        if issubclass(cls, Module) and cls != Module:
                            cls.__origin__ = file
                            # Re-add to lists silently during startup
                            self.register_module(cls)
                except Exception as e:
                    logger.exception("Error loading plugin file '%s': %s", file, e)

        # Load custom plugins if the directory exists
        if hasattr(self, "custom_plugins_dir") and self.custom_plugins_dir.exists():
            for file in os.listdir(self.custom_plugins_dir):
                if file.endswith(".py") and file != "__init__.py":
                    try:
                        self.load_plugin_file(self.custom_plugins_dir / file)
                    except Exception as e:
                        logger.exception("Error loading custom plugin file '%s': %s", file, e)

        self.rebuild_registry()
        logger.info("Plugins loading finished. Loaded %s modules.", len(self.modules))

    async def dispatch(self, event):
        """Dispatches an MessageEvent. Checks blacklists, matches prefixes, maps custom aliases, and runs watchers."""
        text = event.text.strip()
        if not text:
            return

        # 1. Blacklist checks
        blacklist_users = self.client.db.get(SETTINGS_NS, "blacklist_users", [])
        blacklist_chats = self.client.db.get(SETTINGS_NS, "blacklist_chats", [])

        # Skip blacklists only for unblacklist commands sent by ourselves
        is_unblacklist_cmd = any(text.startswith(f"{self.prefix}{cmd}") for cmd in ["unblacklist", "unblacklistuser"])
        if not is_unblacklist_cmd:
            if str(event.sender_id) in blacklist_users:
                return
            if str(event.chat_id) in blacklist_chats:
                return

        # 2. Parse command parts
        parts = text.split(maxsplit=1)
        cmd_text = parts[0]

        # Verify it starts with our active prefix
        prefix = self.prefix
        is_command = cmd_text.startswith(prefix)
        command_handled = False

        if is_command:
            cmd_name = cmd_text[len(prefix):]

            # 3. Resolve Aliases
            aliases = self.aliases
            if cmd_name in aliases:
                target_cmd = aliases[cmd_name]
                cmd_text = f"{prefix}{target_cmd}"
                if len(parts) > 1:
                    text = f"{cmd_text} {parts[1]}"
                else:
                    text = cmd_text

            # 4. Check registry and dispatch
            if cmd_text in self.command_registry:
                handler = self.command_registry[cmd_text]
                try:
                    # Update text in event in case it was alias-mapped
                    event.text = text
                    await handler(event)
                    command_handled = True
                except Exception as e:
                    logger.exception("Error executing command '%s': %s", cmd_text, e)
                    if event.is_self:
                        try:
                            await event.edit(event.t("common.error_in", command=cmd_text, error=e))
                        except Exception:
                            pass

        disabled_modules = self.client.db.get(SETTINGS_NS, "disabled_modules", [])
        if not command_handled:
            for module in self.modules:
                if module.__class__.__name__ in disabled_modules:
                    continue
                handler = getattr(module, "handle_message", None)
                if handler is None:
                    continue
                try:
                    if await handler(event):
                        return
                except Exception as e:
                    logger.exception(
                        "Error executing message hook in '%s': %s",
                        module.__class__.__name__,
                        e,
                    )
                    if event.is_self:
                        try:
                            await event.edit(event.t("common.error_in", command=module.__class__.__name__, error=e))
                        except Exception:
                            pass

        # 5. Run module watchers for every message
        for module in self.modules:
            if module.__class__.__name__ in disabled_modules:
                continue
            watcher = getattr(module, "watcher", None)
            if watcher is not None:
                try:
                    await watcher(event)
                except Exception as e:
                    logger.exception("Error in watcher '%s': %s", module.__class__.__name__, e)
