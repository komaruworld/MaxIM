from userbot.manager import Module, command
from userbot import utils
import time

class PingModule(Module):
    """A standard ping and system uptime module matching the user's aesthetic requirements."""
    @command(name="ping", prefix=".")
    async def ping_cmd(self, event):
        if not event.is_self:
            return
            
        try:
            # Шаг 1: Делаем быстрый бесшумный фоновый запрос к API (Opcode 177) для замера пинга
            start_time = time.perf_counter()
            await self.client.send_ws_request(opcode=177, payload={"userId": self.client.viewer_id, "time": 0})
            latency = time.perf_counter() - start_time
            
            # Шаг 2: Форматируем показатели пинга и аптайма
            latency_str = utils.format_ping(latency)
            uptime_str = utils.format_uptime(self.client.uptime)
            
            # Шаг 3: Изменяем сообщение ВСЕГО ОДИН РАЗ, выводя сразу красивый результат
            response_text = (
                f"<b>{self.t('ping.title')}</b>\n"
                f"⚡️ <b>Ping:</b> <code>{latency_str}</code>\n"
                f"🕒 <b>{self.t('info.uptime')}:</b> <code>{uptime_str}</code>"
            )
            await event.edit(response_text)
            
        except Exception as e:
            print(f"[Ping Module] Error running ping command: {e}")
            raise e
