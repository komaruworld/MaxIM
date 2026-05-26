import asyncio
import json
import maxlib.session
from playwright.async_api import async_playwright

async def main():
    print("Connecting to Chromium on port 4223...")
    try:
        async with async_playwright() as p:
            browser = await p.chromium.connect_over_cdp("http://127.0.0.1:4223")
            
            target_page = None
            for context in browser.contexts:
                for page in context.pages:
                    if "web.max.ru" in page.url:
                        target_page = page
                        break
                if target_page:
                    break
                    
            if not target_page:
                print("Error: Could not find web.max.ru page in your active browser tabs!")
                await browser.close()
                return
                
            print(f"Found active tab: {target_page.url}")
            
            # Extract localStorage
            local_storage_str = await target_page.evaluate("() => JSON.stringify(window.localStorage)")
            await browser.close()
            
            ls_data = json.loads(local_storage_str)
            session = maxlib.session.session_from_local_storage(ls_data)
            
            output_file = "./session.json"
            maxlib.session.save_session(session, output_file)
                
            print(f"Success! Session successfully saved to {output_file}")
            print(f"  Viewer ID: {session.viewer_id}")
            print(f"  Device ID: {session.device_id}")
            
    except Exception as e:
        print(f"Error extracting session: {e}")

if __name__ == "__main__":
    asyncio.run(main())
