import asyncio
import logging
import os
import signal
import sys
from userbot import utils
from userbot.logging_utils import configure_logging
from userbot.client import UserbotClient
from userbot.manager import PluginManager

LOG_FILE = configure_logging()
logger = logging.getLogger("Runner")

async def main():
    logger.info("========================================")
    logger.info("      web.max.ru Python Userbot")
    logger.info("========================================")
    logger.info("Runtime log file: %s", LOG_FILE)

    session_file = os.getenv("MAXIM_SESSION_FILE", "session.json")
    if not os.path.exists(session_file):
        logger.error("Session file '%s' not found in the workspace.", session_file)
        logger.info("Please run extraction script first: python3 save_session.py")
        sys.exit(1)

    try:
        # Step 1: Load session details from JSON
        logger.info("Loading session configuration from %s.", session_file)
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

        logger.info("Userbot successfully started.")
        logger.info("Press Ctrl+C to terminate.")

        # Keep running until cancelled
        # Set up shutdown event
        stop_event = asyncio.Event()

        # Define signal handler for graceful exit
        def ask_to_stop():
            logger.warning("Shutting down userbot.")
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
        logger.info("Shutdown complete. Goodbye.")

    except Exception as e:
        logger.exception("Fatal error starting userbot: %s", e)
        sys.exit(1)

if __name__ == "__main__":
    # Ensure standard async loop is clean
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.warning("Userbot terminated by keyboard interrupt.")
