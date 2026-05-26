import os
import importlib
import inspect
import sys
import traceback
import contextlib
from pathlib import Path

from userbot.database import Database
from userbot.i18n import I18n

SETTINGS_NS = "userbot.settings"


def command(name=None, prefix=".", aliases=None):
    """Decorator to mark a Module method as a userbot command."""
    def decorator(func):
        func.is_command = True
        func.command_name = name or func.__name__
        func.prefix = prefix
        func.aliases = list(aliases or [])
        return func
    return decorator

class Module:
    """Base class for all userbot plugins/modules."""
    def __init__(self, client):
        self.client = client
        self.db = getattr(client, "db", None)
        self.commands = {}
        self.command_methods = {}
        
        # Scan methods for command tags
        for name, method in inspect.getmembers(self, predicate=inspect.ismethod):
            if hasattr(method, 'is_command'):
                cmd_name = method.command_name
                prefix = method.prefix
                full_cmd = f"{prefix}{cmd_name}"
                self.commands[full_cmd] = method
                self.command_methods[cmd_name] = method

    def get(self, key, default=None):
        if not self.db:
            return default
        return self.db.get(self.__class__.__name__, key, default)

    def set(self, key, value):
        if not self.db:
            return
        self.db.set(self.__class__.__name__, key, value)

    def t(self, key, **kwargs):
        i18n = getattr(self.client, "i18n", None)
        if not i18n:
            return key
        return i18n.t(key, **kwargs)

    def pointer(self, key, default=None):
        value = self.get(key, default if default is not None else {})
        if value is None:
            value = default if default is not None else {}
            self.set(key, value)
        return value

class PluginManager:
    """Manages dynamic loading of userbot plugins and routes message commands."""
    def __init__(self, client):
        self.client = client
        self.db = Database()
        self.client.db = self.db
        self.i18n = I18n(self.db)
        self.client.i18n = self.i18n
        self.modules = []
        self.module_files = {}
        self.module_origins = {}
        self.command_methods = {}  # "command" -> bound method
        self.command_registry = {}  # ".command" -> bound method
        self.aliases = self.db.get(SETTINGS_NS, "aliases", {})
        self.loaded_modules_dir = Path(__file__).resolve().parent / "loaded_modules"
        self.loaded_modules_dir.mkdir(exist_ok=True)

    def get_prefix(self):
        return self.db.get(SETTINGS_NS, "command_prefix", ".")

    def set_prefix(self, prefix):
        self.db.set(SETTINGS_NS, "command_prefix", prefix)
        self.rebuild_registry()

    def get_disabled_modules(self):
        return set(self.db.get(SETTINGS_NS, "disabled_modules", []))

    def get_disabled_commands(self):
        return self.db.get(SETTINGS_NS, "disabled_commands", {})

    def is_module_disabled(self, module):
        return module.__class__.__name__ in self.get_disabled_modules()

    def is_command_disabled(self, module, command_name):
        disabled = self.get_disabled_commands()
        return command_name in disabled.get(module.__class__.__name__, [])

    def get_visible_modules(self, include_hidden=False):
        hidden = set(self.db.get(SETTINGS_NS, "hidden_modules", []))
        if include_hidden:
            return list(self.modules)
        return [mod for mod in self.modules if mod.__class__.__name__ not in hidden]

    def lookup(self, name):
        if not name:
            return None

        target = str(name).lower().replace("module", "")
        for module in self.modules:
            class_name = module.__class__.__name__
            display_name = getattr(module, "name", class_name.replace("Module", ""))
            candidates = {
                class_name.lower(),
                class_name.lower().replace("module", ""),
                str(display_name).lower(),
                str(display_name).lower().replace("module", ""),
            }
            if target in candidates:
                return module

        return None

    def add_alias(self, alias, target):
        alias = alias.lower().strip()
        target = target.strip()
        if not alias or not target:
            return False
        if target.split()[0].lower() not in self.command_methods:
            return False

        self.aliases[alias] = target
        self.db.set(SETTINGS_NS, "aliases", self.aliases)
        self.rebuild_registry()
        return True

    def remove_alias(self, alias):
        alias = alias.lower().strip()
        if alias not in self.aliases:
            return False
        self.aliases.pop(alias, None)
        self.db.set(SETTINGS_NS, "aliases", self.aliases)
        self.rebuild_registry()
        return True

    def rebuild_registry(self):
        prefix = self.get_prefix()
        self.command_methods = {}
        self.command_registry = {}

        for module in self.modules:
            if self.is_module_disabled(module):
                continue

            for command_name, method in getattr(module, "command_methods", {}).items():
                if self.is_command_disabled(module, command_name):
                    continue
                self.command_methods[command_name.lower()] = method
                self.command_registry[f"{prefix}{command_name}"] = method

                for alias in getattr(method, "aliases", []):
                    alias = alias.lower()
                    self.command_registry[f"{prefix}{alias}"] = method

        for alias, target in self.aliases.items():
            target_cmd = target.split()[0].lower()
            method = self.command_methods.get(target_cmd)
            if method:
                self.command_registry[f"{prefix}{alias}"] = method
        
    def register_module(self, module_class, origin=None, module_file=None):
        """Instantiates and registers a Module class, adding its commands to the registry."""
        module_instance = module_class(self.client)
        module_instance.__origin__ = origin or getattr(module_class, "__module__", "")
        module_instance.__module_file__ = module_file
        module_instance.name = getattr(
            module_instance,
            "name",
            module_instance.__class__.__name__.replace("Module", ""),
        )
        self.modules.append(module_instance)
        self.module_origins[module_instance.__class__.__name__] = origin
        if module_file:
            self.module_files[module_instance.__class__.__name__] = module_file
        
        self.rebuild_registry()
        for command_name, method in module_instance.command_methods.items():
            print(
                "  Registered command: "
                f"{self.get_prefix()}{command_name} -> "
                f"{module_instance.__class__.__name__}.{method.__name__}"
            )

        if hasattr(module_instance, "client_ready"):
            try:
                result = module_instance.client_ready()
                if inspect.isawaitable(result):
                    import asyncio

                    asyncio.create_task(result)
            except RuntimeError:
                pass
            except Exception as e:
                print(f"Error in client_ready for {module_instance.__class__.__name__}: {e}")

        return module_instance

    def load_plugins(self, plugins_dir=None):
        """Dynamically scans and loads all Module subclasses from the plugins directory."""
        if plugins_dir is None:
            # Set default path relative to this file
            current_dir = os.path.dirname(os.path.abspath(__file__))
            plugins_dir = os.path.join(current_dir, "plugins")
            
        if not os.path.exists(plugins_dir):
            print(f"Warning: Plugins directory '{plugins_dir}' does not exist.")
            return

        print("Loading userbot plugins...")
        # Add directory to sys.path if not there
        if plugins_dir not in sys.path:
            sys.path.insert(0, os.path.dirname(plugins_dir))

        for file in sorted(os.listdir(plugins_dir)):
            if file.endswith(".py") and file != "__init__.py":
                module_name = file[:-3]
                # Import module dynamically
                try:
                    imported_module = importlib.import_module(f"userbot.plugins.{module_name}")
                    # Re-import to ensure changes are picked up if hot-loaded
                    importlib.reload(imported_module)
                    
                    # Find all classes that inherit from Module
                    for name, cls in inspect.getmembers(imported_module, inspect.isclass):
                        if issubclass(cls, Module) and cls != Module:
                            self.register_module(
                                cls,
                                origin=f"<core:{module_name}>",
                                module_file=os.path.join(plugins_dir, file),
                            )
                except Exception as e:
                    print(f"Error loading plugin file '{file}': {e}")
                    traceback.print_exc()

        self.load_external_plugins()
                    
        print(f"Plugins loading finished! Loaded {len(self.modules)} modules with {len(self.command_registry)} commands.")

    def load_external_plugins(self):
        for file in sorted(self.loaded_modules_dir.glob("*.py")):
            self.load_plugin_file(file)

    def load_plugin_file(self, path):
        path = Path(path)
        module_name = f"userbot.loaded_modules.{path.stem}"
        try:
            path_str = str(path)
            old_modules = [
                module
                for module in self.modules
                if str(getattr(module, "__module_file__", "")) == path_str
            ]
            for module in old_modules:
                class_name = module.__class__.__name__
                self.modules.remove(module)
                self.module_files.pop(class_name, None)
                self.module_origins.pop(class_name, None)

            spec = importlib.util.spec_from_file_location(module_name, path)
            if not spec or not spec.loader:
                raise ImportError(f"Unable to build import spec for {path}")
            imported_module = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = imported_module
            spec.loader.exec_module(imported_module)

            loaded = []
            for name, cls in inspect.getmembers(imported_module, inspect.isclass):
                if issubclass(cls, Module) and cls != Module:
                    loaded.append(
                        self.register_module(
                            cls,
                            origin=str(path),
                            module_file=str(path),
                        )
                    )
            return loaded
        except Exception as e:
            print(f"Error loading external plugin '{path}': {e}")
            traceback.print_exc()
            raise

    def unload_module(self, name, delete_file=False):
        module = self.lookup(name)
        if not module:
            return False, "Module not found."

        class_name = module.__class__.__name__
        if hasattr(module, "on_unload"):
            result = module.on_unload()
            if inspect.isawaitable(result):
                raise RuntimeError("Async on_unload is not supported in unload_module.")

        self.modules = [item for item in self.modules if item is not module]
        path = self.module_files.pop(class_name, None)
        self.module_origins.pop(class_name, None)
        if delete_file and path and str(path).startswith(str(self.loaded_modules_dir)):
            with contextlib.suppress(FileNotFoundError):
                os.remove(path)
        self.rebuild_registry()
        return True, class_name

    def toggle_module(self, name):
        module = self.lookup(name)
        if not module:
            return None, "Module not found."
        class_name = module.__class__.__name__
        disabled = self.db.get(SETTINGS_NS, "disabled_modules", [])
        if class_name in disabled:
            disabled = [item for item in disabled if item != class_name]
            state = False
        else:
            disabled.append(class_name)
            state = True
        self.db.set(SETTINGS_NS, "disabled_modules", disabled)
        self.rebuild_registry()
        return state, class_name

    def toggle_command(self, module_name, command_name=None):
        if command_name is None:
            command_name = module_name
            module = None
            for item in self.modules:
                if command_name in getattr(item, "command_methods", {}):
                    module = item
                    break
        else:
            module = self.lookup(module_name)

        if not module:
            return None, "Command or module not found."

        if command_name not in getattr(module, "command_methods", {}):
            return None, "Command not found in module."

        class_name = module.__class__.__name__
        disabled = self.db.get(SETTINGS_NS, "disabled_commands", {})
        current = disabled.get(class_name, [])
        if command_name in current:
            current = [item for item in current if item != command_name]
            state = False
        else:
            current.append(command_name)
            state = True

        if current:
            disabled[class_name] = current
        else:
            disabled.pop(class_name, None)

        self.db.set(SETTINGS_NS, "disabled_commands", disabled)
        self.rebuild_registry()
        return state, f"{class_name}.{command_name}"

    async def dispatch(self, event):
        """Dispatches an incoming MessageEvent to the correct command handler if it matches a registered command."""
        # Clean text and check if it starts with one of our prefixes
        text = event.text.strip()
        if not text:
            return

        if self.is_blacklisted(event):
            return
            
        # Find if any command in the registry matches the beginning of the text
        # e.g., ".ping" in ".ping extra args"
        parts = text.split(maxsplit=1)
        potential_cmd = parts[0]
        
        if potential_cmd in self.command_registry:
            handler = self.command_registry[potential_cmd]
            prefix = self.get_prefix()
            bare = potential_cmd[len(prefix):] if potential_cmd.startswith(prefix) else potential_cmd
            if bare in self.aliases:
                target = self.aliases[bare]
                rest = parts[1] if len(parts) > 1 else ""
                event.text = f"{prefix}{target}" + (f" {rest}" if rest else "")
                target_cmd = target.split()[0].lower()
                handler = self.command_methods.get(target_cmd, handler)
            try:
                # Execute command handler asynchronously
                await handler(event)
            except Exception as e:
                print(f"Error executing command '{potential_cmd}': {e}")
                traceback.print_exc()
                # Try to edit the message to inform the user of the error
                if event.is_self:
                    try:
                        await event.edit(
                            event.t(
                                "common.error_in",
                                command=potential_cmd,
                                error=str(e),
                            )
                        )
                    except:
                        pass

    def is_blacklisted(self, event):
        chat_id = str(event.chat_id)
        sender_id = str(event.sender_id)
        if sender_id in {str(item) for item in self.db.get(SETTINGS_NS, "blacklist_users", [])}:
            return True
        if chat_id in {str(item) for item in self.db.get(SETTINGS_NS, "blacklist_chats", [])}:
            return True
        return False
