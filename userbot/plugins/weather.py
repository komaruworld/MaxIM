import aiohttp
import urllib.parse
from userbot.manager import Module, command

class WeatherModule(Module):
    """Fetches real-time weather information for any city in the world."""
    
    @command(name="weather", prefix=".")
    async def weather_cmd(self, event):
        if not event.is_self:
            return
            
        parts = event.text.strip().split(maxsplit=1)
        if len(parts) < 2:
            await event.edit("❌ Please specify a city! (e.g. .weather Москва)")
            return
            
        city = parts[1]
        await event.edit(f"🌍 Fetching weather for '{city}'...")
        
        # We query wttr.in with specific formatting. It returns plain-text weather details
        # format: %l (location), %c (condition emoji), %t (temperature), %C (condition name)
        # Adding '?m' forces metric (Celsius) units
        url = f"https://wttr.in/{urllib.parse.quote(city)}?m&format=%l:+%c+%t+(%C)"
        headers = {
            "Accept-Language": "ru,en;q=0.9" # Prefer Russian translations if available
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as resp:
                    if resp.status != 200:
                        await event.edit(f"❌ Weather service is currently unavailable.")
                        return
                    weather_text = await resp.text()
                    
                # Clean up any potential double spaces or leading/trailing spaces
                weather_text = weather_text.strip()
                
                if "404" in weather_text or "Not Found" in weather_text or len(weather_text) > 100:
                    await event.edit(f"❌ City '{city}' not found! Please check the spelling.")
                else:
                    await event.edit(f"<b>Weather Info:</b>\n➡️ <code>{weather_text}</code>")
                    
        except Exception as e:
            await event.edit(f"❌ Weather Error: {e}")
