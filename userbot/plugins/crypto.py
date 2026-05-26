import asyncio
import aiohttp
from userbot import utils
from userbot.manager import Module, command

class CryptoModule(Module):
    """Real-time cryptocurrency rates tracker."""
    
    @command(name="crypto", prefix=".")
    async def crypto_cmd(self, event):
        if not event.is_self:
            return
            
        await event.edit("🪙 " + self.t("crypto.fetching"))
        
        symbols = {
            "BTC": "BTC-USDT",
            "ETH": "ETH-USDT",
            "SOL": "SOL-USDT",
            "TON": "TON-USDT"
        }
        
        async def fetch_price(session, ticker, symbol):
            url = f"https://www.okx.com/api/v5/market/ticker?instId={symbol}"
            try:
                # Add browser-like headers to prevent OKX block
                headers = {
                    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                }
                async with session.get(url, headers=headers, timeout=4.0) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        data_list = data.get("data", [])
                        if data_list:
                            price_float = float(data_list[0].get("last", 0.0))
                            if price_float > 1000:
                                return ticker, f"${price_float:,.2f}"
                            else:
                                return ticker, f"${price_float:.2f}"
            except Exception as e:
                print(f"[Crypto] OKX fetch error for {symbol}: {e}")
            return ticker, self.t("crypto.unavailable")
            
        try:
            async with aiohttp.ClientSession() as session:
                tasks = [fetch_price(session, tk, sym) for tk, sym in symbols.items()]
                results = await asyncio.gather(*tasks)
                
            response_lines = [f"<b>{self.t('crypto.title')}:</b>\n"]
            for ticker, price_str in results:
                response_lines.append(f"• <b>{ticker}:</b> <code>{price_str}</code>")
                
            await event.edit("\n".join(response_lines))
            
        except Exception as e:
            await event.edit("❌ " + self.t("crypto.error", error=utils.escape_html(e)))
