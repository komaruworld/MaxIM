import logging
import time

from userbot.manager import Module, SETTINGS_NS, command
from userbot import appearance
from userbot import utils


logger = logging.getLogger(__name__)


class PingModule(Module):
    """A standard ping and system uptime module matching the user's aesthetic requirements."""
    @command(name="ping", prefix=".")
    async def ping_cmd(self, event):
        if not event.is_self:
            return
            
        try:
            # Шаг 1: Делаем быстрый бесшумный фоновый запрос к API для замера пинга
            start_time = time.perf_counter()
            await self.client.ping()
            latency = time.perf_counter() - start_time
            
            # Шаг 2: Форматируем показатели пинга и аптайма
            latency_str = utils.format_ping(latency)
            uptime_str = utils.format_uptime(self.client.uptime)
            
            # Шаг 3: Изменяем сообщение ВСЕГО ОДИН РАЗ, выводя сразу красивый результат
            template = self.db.get(SETTINGS_NS, "ping_template", appearance.PING_TEMPLATE)
            response_text = template.format(
                title=self.t("ping.title"),
                ping=latency_str,
                uptime=uptime_str,
            )
            await event.edit(response_text)
            
        except Exception as error:
            logger.exception("Ping command failed: %s", error)
            raise
