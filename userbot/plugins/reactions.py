"""Reactions plugin for adding, removing, and listing message reactions."""

import maxlib.protocol
from userbot.manager import Module, command


class ReactionsModule(Module):
    """Module for managing message reactions."""

    name = "Reactions"

    @command(name="react", aliases=["r"], prefix=".")
    async def react_cmd(self, event):
        """Reacts to a message or removes/lists reactions.
        Usage:
          .react <emoji_or_id> - React to the replied message. (Defaults to thumbs up if no emoji given).
          .react clear - Remove your reaction from the replied message.
          .react list - List all reactions on the replied message.
        """
        if not event.is_self:
            return

        replied = event.replied_message
        if not replied:
            await event.edit("❌ Please reply to a message to react to it.")
            return

        args = event.args
        if not args:
            # Default to thumbs up if no arguments provided
            reaction_id = "👍"
        else:
            sub = args[0].lower()
            if sub in {"clear", "remove", "delete", "-"}:
                await event.edit("⏳ Removing reaction...")
                try:
                    await self.client.remove_reaction(chat_id=event.chat_id, message_id=event.reply_msg_id)
                    await self.client.delete_messages(chat_id=event.chat_id, message_ids=[event.message_id])
                except Exception as e:
                    await event.edit(f"❌ Error: {e}")
                return
            elif sub == "list":
                await event.edit("⏳ Getting reactions...")
                try:
                    reactions = replied.reactions
                    if not reactions:
                        await event.edit("ℹ️ No reactions on this message.")
                        return

                    lines = ["📊 **Reactions on message**:\n"]
                    for r in reactions:
                        status = "Yes" if r.is_selected else "No"
                        lines.append(f"- {r.id}: {r.count} (Selected: {status})")
                    await event.edit("\n".join(lines))
                except Exception as e:
                    await event.edit(f"❌ Error: {e}")
                return
            else:
                reaction_id = args[0]

        normalized_id = maxlib.protocol.normalize_reaction_id(reaction_id)

        await event.edit(f"⏳ Reacting with `{normalized_id}`...")
        try:
            await self.client.add_reaction(
                chat_id=event.chat_id,
                message_id=event.reply_msg_id,
                reaction_id=normalized_id,
            )
            await self.client.delete_messages(chat_id=event.chat_id, message_ids=[event.message_id])
        except Exception as e:
            await event.edit(f"❌ Error reacting: {e}")
