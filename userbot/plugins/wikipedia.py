import aiohttp
import urllib.parse
from userbot.manager import Module, command

class WikipediaModule(Module):
    """Searches Wikipedia and prints a concise summary of the topic."""
    
    @command(name="wiki", prefix=".")
    async def wiki_cmd(self, event):
        if not event.is_self:
            return
            
        parts = event.text.strip().split(maxsplit=1)
        if len(parts) < 2:
            await event.edit(
                "❌ "
                + self.t(
                    "wiki.usage",
                    prefix=utils.escape_html(self.client.plugin_manager.get_prefix()),
                )
            )
            return
            
        query = parts[1]
        await event.edit("🔍 " + self.t("wiki.searching", query=utils.escape_html(query)))
        
        search_url = f"https://ru.wikipedia.org/w/api.php?action=opensearch&limit=1&namespace=0&format=json&search={urllib.parse.quote(query)}"
        
        try:
            async with aiohttp.ClientSession() as session:
                # 1. Search for the best matching page title
                async with session.get(search_url) as resp:
                    if resp.status != 200:
                        await event.edit("❌ " + self.t("wiki.search_failed"))
                        return
                    data = await resp.json()
                    
                if not data or len(data) < 2 or not data[1]:
                    await event.edit("❌ " + self.t("wiki.not_found", query=utils.escape_html(query)))
                    return
                    
                page_title = data[1][0]
                page_url = data[3][0] if len(data) > 3 and data[3] else ""
                
                # 2. Fetch the summary for the matched page title
                summary_url = f"https://ru.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(page_title)}"
                async with session.get(summary_url) as resp:
                    if resp.status != 200:
                        await event.edit(
                            "📖 "
                            + self.t(
                                "wiki.page_found",
                                title=utils.escape_html(page_title),
                                link_label=self.t("wiki.link"),
                                url=utils.escape_html(page_url),
                            )
                        )
                        return
                    summary_data = await resp.json()
                    
                extract = summary_data.get("extract", self.t("common.no_description"))
                description = summary_data.get("description", "")
                
                # 3. Format output beautifully as plain text
                result_lines = [f"📖 {self.t('wiki.title')}: {utils.escape_html(page_title)}"]
                if description:
                    result_lines.append(f"📝 {utils.escape_html(description)}")
                result_lines.append("")
                result_lines.append(utils.escape_html(extract))
                if page_url:
                    result_lines.append(f"\n🔗 {self.t('wiki.link')}: {utils.escape_html(page_url)}")
                    
                await event.edit("\n".join(result_lines))
                
        except Exception as e:
            await event.edit("❌ " + self.t("wiki.error", error=utils.escape_html(e)))
