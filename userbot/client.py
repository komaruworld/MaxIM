import asyncio
import json
import time
import websockets
from userbot.events import MessageEvent
from userbot.i18n import I18n
from userbot.utils import JSONDatabase, PROJECT_ROOT, render_message_content

class I18nHelper:
    """Helper to handle userbot interface language preferences stored in the database."""
    def __init__(self, client):
        self.client = client

    def get_lang(self):
        """Returns current language (default 'ru')."""
        return self.client.db.get("settings", "lang", "ru")

    def set_lang(self, lang):
        """Saves current language if supported (ru/en)."""
        if lang in ["ru", "en"]:
            self.client.db.set("settings", "lang", lang)
            return True
        return False

    def available(self):
        """Returns supported languages list."""
        return ["ru", "en"]

class UserbotClient:
    """The core userbot client that manages the WebSocket connection, RPC futures, database and event dispatching."""
    def __init__(self, token, viewer_id, device_id):
        self.token = token
        self.viewer_id = viewer_id
        self.device_id = device_id
        self.ws_url = "wss://ws-api.oneme.ru/websocket"

        # Core components
        self.db = JSONDatabase(PROJECT_ROOT / "database.json")
        self.i18n = I18n(self.db)

        self.ws = None
        self.seq = 0
        self.pending_requests = {}  # seq -> asyncio.Future
        self.plugin_manager = None
        self.start_time = None
        self.is_running = False

    @property
    def uptime(self):
        """Returns the bot's uptime in seconds since it successfully authenticated."""
        if self.start_time is None:
            return 0
        return time.time() - self.start_time

    async def send_ws_request(self, opcode, payload, timeout=10.0):
        """Sends a WebSocket command and registers a future waiting for the matching response seq."""
        current_seq = self.seq
        self.seq += 1

        frame = {
            "ver": 11,
            "cmd": 0,
            "seq": current_seq,
            "opcode": opcode,
            "payload": payload
        }

        loop = asyncio.get_running_loop()
        future = loop.create_future()
        self.pending_requests[current_seq] = future

        try:
            await self.ws.send(json.dumps(frame))
            # Wait for response future to be resolved
            response = await asyncio.wait_for(future, timeout=timeout)
            return response
        except asyncio.TimeoutError:
            if current_seq in self.pending_requests:
                del self.pending_requests[current_seq]
            raise TimeoutError(f"Request sequence {current_seq} (opcode {opcode}) timed out after {timeout} seconds.")
        except Exception as e:
            if current_seq in self.pending_requests:
                del self.pending_requests[current_seq]
            raise e

    async def connect(self):
        """Establishes connection to the WebSocket server."""
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
            "Origin": "https://web.max.ru"
        }

        import inspect
        connect_args = {}
        sig = inspect.signature(websockets.connect)
        if "additional_headers" in sig.parameters:
            connect_args["additional_headers"] = headers
        else:
            connect_args["extra_headers"] = headers

        print(f"Connecting to userbot WebSocket at {self.ws_url}...")
        self.ws = await websockets.connect(self.ws_url, **connect_args)
        print("WebSocket connected successfully!")

    async def authenticate(self):
        """Performs connection (Opcode 6) and login (Opcode 19) handshakes over an active connection."""
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36"
        }
        # Step 1: Send handshake (Opcode 6)
        print("Sending device handshake...")
        handshake_payload = {
            "userAgent": {
                "deviceType": "WEB",
                "locale": "en",
                "deviceLocale": "en",
                "osVersion": "Linux",
                "deviceName": "Chrome",
                "headerUserAgent": headers["User-Agent"],
                "appVersion": "26.5.10",
                "screen": "1080x1920 1.0x",
                "timezone": "Europe/Moscow"
            },
            "deviceId": self.device_id
        }
        await self.send_ws_request(opcode=6, payload=handshake_payload)
        print("Handshake approved by server!")

        # Step 2: Send auth (Opcode 19)
        print("Authenticating session token...")
        auth_payload = {
            "token": self.token,
            "chatsCount": 40,
            "interactive": True,
            "chatsSync": 0,
            "contactsSync": 0,
            "presenceSync": -1,
            "draftsSync": 0
        }
        await self.send_ws_request(opcode=19, payload=auth_payload)
        print("Successfully authenticated!")

        self.start_time = time.time()

    async def send_message(self, chat_id, text):
        """Sends a message to the target chat (Opcode 64)."""
        text, elements = render_message_content(text)
        payload = {
            "chatId": chat_id,
            "message": {
                "text": text,
                "cid": -int(time.time() * 1000),
                "elements": elements,
                "attaches": []
            },
            "notify": True
        }
        return await self.send_ws_request(opcode=64, payload=payload)

    async def edit_message(self, chat_id, message_id, text):
        """Edits an existing message's text content (Opcode 67)."""
        text, elements = render_message_content(text)
        payload = {
            "chatId": chat_id,
            "messageId": message_id,
            "text": text,
            "elements": elements,
            "attachments": []
        }
        return await self.send_ws_request(opcode=67, payload=payload)

    async def _listen_loop(self):
        """Core asynchronous background reading loop. Propagates connection drops to trigger reconnects."""
        while self.is_running:
            raw_frame = await self.ws.recv()
            data = json.loads(raw_frame)

            cmd = data.get("cmd")
            seq = data.get("seq")
            opcode = data.get("opcode")
            payload = data.get("payload")

            # Check if it is a response to an active request (cmd: 1)
            if cmd == 1 and seq in self.pending_requests:
                fut = self.pending_requests[seq]
                if not fut.done():
                    fut.set_result(payload)
                del self.pending_requests[seq]

            # Check if it is a new message update (opcode: 128)
            elif cmd == 0 and opcode == 128:
                event = MessageEvent(self, data)
                if self.plugin_manager:
                    # Schedule task so it doesn't block the listen loop
                    asyncio.create_task(self.plugin_manager.dispatch(event))

    async def _run_with_reconnects(self):
        """Manages the lifecycle of connection, auth, and automatic background reconnection."""
        while self.is_running:
            try:
                # 1. Establish connection
                await self.connect()

                # 2. Authenticate while listen loop is active
                # We start a temporary reader task to handle the handshake futures
                reader_task = asyncio.create_task(self._listen_loop())

                try:
                    await self.authenticate()
                    print("[Client] Userbot is successfully authenticated and listening!")

                    # Keep waiting on the reader task
                    await reader_task
                except Exception as auth_err:
                    print(f"[Client] Auth error: {auth_err}")
                    reader_task.cancel()
                    raise auth_err

            except (websockets.exceptions.ConnectionClosed, OSError) as conn_err:
                print(f"\n[Client] WebSocket connection lost: {conn_err}")
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"\n[Client] Unexpected error: {e}")

            if self.is_running:
                print("[Client] Reconnecting in 3 seconds...")
                # Resolve any pending request futures with exceptions so they don't hang
                for seq, fut in list(self.pending_requests.items()):
                    if not fut.done():
                        fut.set_exception(ConnectionAbortedError("Connection was closed."))
                    del self.pending_requests[seq]
                await asyncio.sleep(3)

    async def start(self):
        """Starts the userbot client session and begins the auto-reconnecting lifecycle."""
        self.is_running = True
        self.listen_task = asyncio.create_task(self._run_with_reconnects())
        print("Userbot client is spawned in the background with auto-reconnect.")

    async def stop(self):
        """Gracefully disconnects and stops the client."""
        self.is_running = False
        if hasattr(self, 'listen_task'):
            self.listen_task.cancel()
        if self.ws:
            await self.ws.close()
            print("Userbot client stopped successfully.")
