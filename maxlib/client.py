"""Reusable asynchronous MAX websocket client."""

import asyncio
import inspect
import json
import time
from typing import Any

import websockets

import maxlib.protocol


DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36"
)


class MaxClient:
    """Low-level MAX websocket client.

    This class owns websocket lifecycle, authentication, request/response
    tracking, and message send/edit payloads. Applications should subclass it
    and override `handle_message_update`.
    """

    def __init__(
        self,
        token: str,
        viewer_id: str,
        device_id: str,
        ws_url: str = maxlib.protocol.DEFAULT_WS_URL,
    ) -> None:
        self.token = token
        self.viewer_id = viewer_id
        self.device_id = device_id
        self.ws_url = ws_url
        self.ws = None
        self.seq = 0
        self.pending_requests: dict[int, asyncio.Future[Any]] = {}
        self.start_time: float | None = None
        self.is_running = False

    @property
    def uptime(self) -> float:
        """Returns seconds since successful authentication."""
        if self.start_time is None:
            return 0
        return time.time() - self.start_time

    async def send_ws_request(
        self,
        opcode: int,
        payload: dict[str, Any],
        timeout: float = 10.0,
    ) -> Any:
        """Sends a websocket request and waits for its response payload."""
        if self.ws is None:
            raise ConnectionError("MAX websocket is not connected.")

        current_seq = self.seq
        self.seq += 1
        frame = maxlib.protocol.websocket_frame(current_seq, opcode, payload)

        loop = asyncio.get_running_loop()
        future: asyncio.Future[Any] = loop.create_future()
        self.pending_requests[current_seq] = future

        try:
            await self.ws.send(json.dumps(frame))
            return await asyncio.wait_for(future, timeout=timeout)
        except asyncio.TimeoutError as error:
            self.pending_requests.pop(current_seq, None)
            raise TimeoutError(
                f"Request sequence {current_seq} (opcode {opcode}) timed out "
                f"after {timeout} seconds."
            ) from error
        except Exception:
            self.pending_requests.pop(current_seq, None)
            raise

    async def connect(self) -> None:
        """Establishes the websocket connection."""
        headers = {
            "User-Agent": DEFAULT_USER_AGENT,
            "Origin": "https://web.max.ru",
        }
        connect_args = {}
        signature = inspect.signature(websockets.connect)
        if "additional_headers" in signature.parameters:
            connect_args["additional_headers"] = headers
        else:
            connect_args["extra_headers"] = headers

        print(f"Connecting to MAX WebSocket at {self.ws_url}...")
        self.ws = await websockets.connect(self.ws_url, **connect_args)
        print("WebSocket connected successfully!")

    async def authenticate(self) -> None:
        """Runs MAX device handshake and token authentication."""
        print("Sending device handshake...")
        await self.send_ws_request(
            opcode=maxlib.protocol.OPCODE_HANDSHAKE,
            payload=maxlib.protocol.handshake_payload(
                device_id=self.device_id,
                user_agent=DEFAULT_USER_AGENT,
            ),
        )
        print("Handshake approved by server!")

        print("Authenticating session token...")
        await self.send_ws_request(
            opcode=maxlib.protocol.OPCODE_AUTH,
            payload=maxlib.protocol.auth_payload(self.token),
        )
        print("Successfully authenticated!")
        self.start_time = time.time()

    async def send_message(self, chat_id: int | str, text: Any) -> Any:
        """Sends a text message to a MAX chat."""
        return await self.send_ws_request(
            opcode=maxlib.protocol.OPCODE_SEND_MESSAGE,
            payload=maxlib.protocol.send_message_payload(chat_id, text),
        )

    async def edit_message(
        self,
        chat_id: int | str,
        message_id: int | str,
        text: Any,
    ) -> Any:
        """Edits an existing MAX message."""
        return await self.send_ws_request(
            opcode=maxlib.protocol.OPCODE_EDIT_MESSAGE,
            payload=maxlib.protocol.edit_message_payload(chat_id, message_id, text),
        )

    async def handle_message_update(self, raw_data: dict[str, Any]) -> None:
        """Handles a new-message update.

        Subclasses override this method. The base implementation intentionally
        does nothing.
        """
        del raw_data  # Unused in the base class.

    async def start(self) -> None:
        """Starts the auto-reconnecting client loop in the background."""
        self.is_running = True
        self.listen_task = asyncio.create_task(self._run_with_reconnects())
        print("MAX client is spawned in the background with auto-reconnect.")

    async def stop(self) -> None:
        """Stops the client and closes the websocket."""
        self.is_running = False
        if hasattr(self, "listen_task"):
            self.listen_task.cancel()
        if self.ws is not None:
            await self.ws.close()
            print("MAX client stopped successfully.")

    async def _listen_loop(self) -> None:
        """Reads websocket frames and dispatches responses/updates."""
        if self.ws is None:
            raise ConnectionError("MAX websocket is not connected.")

        while self.is_running:
            raw_frame = await self.ws.recv()
            data = json.loads(raw_frame)
            seq = data.get("seq")
            payload = data.get("payload")

            if maxlib.protocol.is_response_frame(data) and seq in self.pending_requests:
                future = self.pending_requests.pop(seq)
                if not future.done():
                    future.set_result(payload)
            elif maxlib.protocol.is_new_message_frame(data):
                await self.handle_message_update(data)

    async def _run_with_reconnects(self) -> None:
        """Runs connect/auth/listen with reconnects."""
        while self.is_running:
            try:
                await self.connect()
                reader_task = asyncio.create_task(self._listen_loop())
                try:
                    await self.authenticate()
                    print("[MAX] Client is authenticated and listening.")
                    await reader_task
                except Exception as error:
                    print(f"[MAX] Auth/listen error: {error}")
                    reader_task.cancel()
                    raise
            except (websockets.exceptions.ConnectionClosed, OSError) as error:
                print(f"\n[MAX] WebSocket connection lost: {error}")
            except asyncio.CancelledError:
                break
            except Exception as error:
                print(f"\n[MAX] Unexpected error: {error}")

            if self.is_running:
                print("[MAX] Reconnecting in 3 seconds...")
                self._fail_pending_requests()
                await asyncio.sleep(3)

    def _fail_pending_requests(self) -> None:
        for seq, future in list(self.pending_requests.items()):
            if not future.done():
                future.set_exception(ConnectionAbortedError("Connection was closed."))
            del self.pending_requests[seq]
