"""Auto-reaction plugin: reacts to every new message in the active chat."""

import maxlib.protocol
from userbot.manager import Module, command


class ReactBoomModule(Module):
    """Automatically reacts to every incoming message until stopped."""

    name = "ReactBoom"

    def __init__(self, client):
        super().__init__(client)
        # {chat_id: reaction_id}
        self._active = {}

    @command(name="reactboom", aliases=["rb"], prefix=".")
    async def reactboom_cmd(self, event):
        """Toggle auto-reactions on every message in the current chat.

        Usage:
          .rb <emoji>   — start reacting with <emoji> to every message.
          .rb           — start reacting with 👍 (default).
          .rb stop      — stop auto-reactions in this chat.
        """
        if not event.is_self:
            return

        args = event.args
        chat_id = str(event.chat_id)

        # --- stop subcommand ---
        if args and args[0].lower() in {"stop", "off", "-"}:
            if chat_id in self._active:
                del self._active[chat_id]
                await event.edit(self.t("reactboom.stopped"))
            else:
                await event.edit(self.t("reactboom.not_active"))
            return

        # --- activate ---
        reaction_id = args[0] if args else "👍"
        normalized = maxlib.protocol.normalize_reaction_id(reaction_id)
        self._active[chat_id] = normalized

        await event.edit(self.t("reactboom.started", emoji=normalized))

    async def watcher(self, event):
        """Called for every incoming message by PluginManager.dispatch."""
        chat_id = str(event.chat_id)
        if chat_id not in self._active:
            return

        # Don't react to our own command messages
        if event.is_self:
            return

        reaction_id = self._active[chat_id]
        try:
            await self.client.add_reaction(
                chat_id=event.chat_id,
                message_id=event.message_id,
                reaction_id=reaction_id,
            )
        except Exception as e:
            print(f"[ReactBoom] Failed to react in {chat_id}: {e}")
