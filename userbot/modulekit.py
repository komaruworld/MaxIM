"""Public helpers for writing userbot modules.

Example:
    from userbot import modulekit

    @modulekit.module(name="Tools", description="Small utility commands.")
    class ToolsModule(modulekit.Module):
        @modulekit.command(name="hello", description="Send a hello message.")
        async def hello_cmd(self, event):
            await event.edit("hello")
"""

import userbot.manager


Module = userbot.manager.Module
command = userbot.manager.command


def module(name: str | None = None, description: str | None = None):
    """Decorates a Module class with help metadata."""

    def decorator(cls):
        if name is not None:
            cls.module_name = name
        if description is not None:
            cls.module_description = description
        return cls

    return decorator


__all__ = ["Module", "command", "module"]
