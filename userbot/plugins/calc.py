import re
from userbot import utils
from userbot.manager import Module, command

class CalcModule(Module):
    """Calculates mathematical expressions securely directly in the chat."""
    @command(name="calc", prefix=".")
    async def calc_cmd(self, event):
        if not event.is_self:
            return
            
        parts = event.text.strip().split(maxsplit=1)
        prefix = self.client.plugin_manager.get_prefix()
        if len(parts) < 2:
            await event.edit("❌ " + self.t("calc.usage", prefix=utils.escape_html(prefix)))
            return
            
        expression = parts[1]
        
        # Security check: Allow only numbers, spaces, and math operators
        # This completely prevents arbitrary code injection or built-in functions
        if not re.match(r'^[0-9+\-*/().%\s]+$', expression):
            await event.edit("❌ " + self.t("calc.invalid"))
            return
            
        try:
            # Safely evaluate with no built-ins or context globals
            result = eval(expression, {"__builtins__": None}, {})
            await event.edit(
                f"<b>{self.t('calc.title')}</b>\n"
                f"🧮 <b>{self.t('calc.expression')}:</b> <code>{utils.escape_html(expression)}</code>\n"
                f"🟢 <b>{self.t('calc.result')}:</b> <code>{utils.escape_html(result)}</code>"
            )
        except Exception as e:
            await event.edit("❌ " + self.t("calc.error", error=utils.escape_html(e)))
