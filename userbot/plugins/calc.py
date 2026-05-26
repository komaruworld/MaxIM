import re
from userbot.manager import Module, command

class CalcModule(Module):
    """Calculates mathematical expressions securely directly in the chat."""
    @command(name="calc", prefix=".")
    async def calc_cmd(self, event):
        if not event.is_self:
            return
            
        parts = event.text.strip().split(maxsplit=1)
        if len(parts) < 2:
            await event.edit("❌ Please provide a math expression! (e.g., .calc (2 + 3) * 10)")
            return
            
        expression = parts[1]
        
        # Security check: Allow only numbers, spaces, and math operators
        # This completely prevents arbitrary code injection or built-in functions
        if not re.match(r'^[0-9+\-*/().%\s]+$', expression):
            await event.edit("❌ Error: Invalid characters! Only digits and basic math operators (+, -, *, /, %, parenthesis) are allowed.")
            return
            
        try:
            # Safely evaluate with no built-ins or context globals
            result = eval(expression, {"__builtins__": None}, {})
            await event.edit(
                "<b>Calculator</b>\n"
                f"🧮 <b>Expression:</b> <code>{expression}</code>\n"
                f"🟢 <b>Result:</b> <code>{result}</code>"
            )
        except Exception as e:
            await event.edit(f"❌ Calculation Error: {e}")
