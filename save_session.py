import asyncio
import json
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
            auth_str = ls_data.get("__oneme_auth")
            device_id = ls_data.get("__oneme_device_id")
            
            if not auth_str or not device_id:
                print("Error: Could not find authentication data in localStorage. Are you logged in?")
                return
                
            auth_data = json.loads(auth_str)
            token = auth_data.get("token")
            viewer_id = auth_data.get("viewerId")
            
            session_data = {
                "token": token,
                "viewerId": viewer_id,
                "deviceId": device_id
            }
            
            output_file = "/hdd/max/session.json"
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
                
            print(f"Success! Session successfully saved to {output_file}")
            print(f"  Viewer ID: {viewer_id}")
            print(f"  Device ID: {device_id}")
            
    except Exception as e:
        print(f"Error extracting session: {e}")

if __name__ == "__main__":
    asyncio.run(main())
