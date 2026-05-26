import asyncio
import logging
import os
import signal
import sys
from userbot import utils
from userbot.logging_utils import memory_handler
from userbot.client import UserbotClient
from userbot.manager import PluginManager

# Setup basic logging to console and in-memory handler
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s',
    datefmt='%H:%M:%S',
    handlers=[
        logging.StreamHandler(sys.stdout),
        memory_handler
    ]
)
logger = logging.getLogger("Runner")
from userbot.logging_utils import install_log_capture

async def main():
    install_log_capture()
    print("========================================")
    print("      web.max.ru Python Userbot         ")
    print("========================================")
    
    session_file = os.getenv("MAXIM_SESSION_FILE", "session.json")
    if not os.path.exists(session_file):
        print(f"Error: Session file '{session_file}' not found in the workspace!")
        print("Please run extraction script first: python3 save_session.py")
        sys.exit(1)
        
    try:
        # Step 1: Load session details from JSON
        print(f"Loading session configuration from {session_file}...")
        session = utils.load_session(session_file)
        
        # Step 2: Initialize Core Client
        client = UserbotClient(
            token=session["token"],
            viewer_id=session["viewerId"],
            device_id=session["deviceId"]
        )
        
        # Step 3: Initialize Plugin Manager
        manager = PluginManager(client)
        client.plugin_manager = manager
        
        # Step 4: Dynamically discover and load plugins
        manager.load_plugins()
        
        # Step 5: Start client session
        await client.start()
        
        print("\nUserbot successfully started!")
        print("Press Ctrl+C to terminate.")
        
        # Keep running until cancelled
        # Set up shutdown event
        stop_event = asyncio.Event()
        
        # Define signal handler for graceful exit
        def ask_to_stop():
            print("\nShutting down userbot...")
            stop_event.set()

        client.shutdown_callback = ask_to_stop
            
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, ask_to_stop)
            except NotImplementedError:
                # Signal handlers are not fully supported on some environments/OS
                pass
                
        # Wait until stop event is triggered
        await stop_event.wait()
        
        # Stop client
        await client.stop()
        print("Shutdown complete. Goodbye!")
        
    except Exception as e:
        print(f"\nFatal error starting userbot: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Ensure standard async loop is clean
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nUserbot terminated by keyboard interrupt.")
