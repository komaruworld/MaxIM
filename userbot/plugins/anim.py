import asyncio
from userbot import utils
from userbot.manager import Module, command

class AnimModule(Module):
    """Provides fun interactive text-based editing animations inside the chat."""
    
    @command(name="loading", prefix=".")
    async def loading_cmd(self, event):
        if not event.is_self:
            return
            
        # Graphical frames for the loading bar
        frames = [
            " [░░░░░░░░░░] 0%",
            " [██░░░░░░░░] 20%",
            " [████░░░░░░] 40%",
            " [██████░░░░] 60%",
            " [████████░░] 80%",
            " [██████████] 100%\n✨ OK"
        ]
        
        try:
            for frame in frames:
                await event.edit(f"⏳ <b>{self.t('anim.loading_title')}</b>\n{frame}")
                await asyncio.sleep(0.4) # Wait 400ms between edits
        except Exception as e:
            print(f"[Anim Module] Loading error: {e}")

    @command(name="typing", prefix=".")
    async def typing_cmd(self, event):
        if not event.is_self:
            return
            
        parts = event.text.strip().split(maxsplit=1)
        if len(parts) < 2:
            await event.edit(
                "❌ "
                + self.t(
                    "anim.typing_usage",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return
            
        text_to_type = parts[1]
        typed_text = ""
        
        try:
            # We edit the message character by character to simulate writing
            # To avoid hitting server rate limits, we group characters or type them at ~150ms intervals
            for char in text_to_type:
                typed_text += char
                # Append a typing indicator symbol (e.g., ✍️ or ▒)
                await event.edit(f"{typed_text}▒")
                await asyncio.sleep(0.15)
                
            # Final edit to remove the indicator
            await event.edit(typed_text)
            
        except Exception as e:
            print(f"[Anim Module] Typing error: {e}")
