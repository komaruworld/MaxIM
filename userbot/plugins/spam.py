import asyncio
from userbot.manager import Module, command

class SpamModule(Module):
    """Spams a message multiple times in the chat with safety limits."""
    
    @command(name="spam", prefix=".")
    async def spam_cmd(self, event):
        if not event.is_self:
            return
            
        parts = event.text.strip().split(maxsplit=2)
        if len(parts) < 3:
            await event.edit("❌ Usage: .spam <count> <text> (e.g. .spam 5 Hello!)")
            return
            
        try:
            count = int(parts[1])
        except ValueError:
            await event.edit("❌ Error: Count must be an integer!")
            return
            
        spam_text = parts[2]
        
        # Safety limits: Prevent negative numbers
        if count <= 0:
            await event.edit("<b>Spam</b>\n❌ Error: Count must be greater than 0.")
            return
                
        # Status edit on the trigger command message
        await event.edit(f"<b>Spam</b>\n🚀 Sending {count} spam messages...")
        
        try:
            for i in range(count):
                await event.reply(spam_text)
                
            await event.edit(f"✅ Successfully sent {count} spam messages!")
            
        except Exception as e:
            print(f"[Spam Module] Error: {e}")
            await event.edit(f"❌ Spam halted: {e}")
