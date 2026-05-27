import asyncio
import logging
from userbot import utils
from userbot.manager import Module, SETTINGS_NS, command

logger = logging.getLogger(__name__)


class SpamModule(Module):
    """Spams a message multiple times in the chat with safety limits."""
    
    @command(name="spam", prefix=".")
    async def spam_cmd(self, event):
        if not event.is_self:
            return
            
        parts = event.text.strip().split(maxsplit=2)
        if len(parts) < 3:
            await event.edit(
                "❌ "
                + self.t(
                    "spam.usage",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return
            
        try:
            count = int(parts[1])
        except ValueError:
            await event.edit("❌ " + self.t("spam.count_integer"))
            return
            
        spam_text = parts[2]
        
        # Safety limits: Prevent negative numbers
        if count <= 0:
            await event.edit("❌ " + self.t("spam.count_positive"))
            return

        # Status edit on the trigger command message
        await event.edit("🚀 " + self.t("spam.sending", count=count))

        delay = self.db.get(SETTINGS_NS, "spam_delay", 0.1)

        try:
            for i in range(count):
                await event.reply(spam_text)
                if delay > 0 and i < count - 1:
                    await asyncio.sleep(delay)
                
            await event.edit("✅ " + self.t("spam.sent", count=count))
            
        except Exception as error:
            logger.exception("Spam command failed: %s", error)
            await event.edit("❌ " + self.t("spam.halted", error=utils.escape_html(error)))
