import time
from userbot import utils

class MessageEvent:
    """Wraps an incoming new message event from web.max.ru (opcode 128) into a clean, object-oriented representation."""
    def __init__(self, client, raw_data):
        self.client = client
        self.raw_data = raw_data
        
        payload = raw_data.get("payload", {})
        self.chat_id = payload.get("chatId")
        self.unread = payload.get("unread")
        
        msg_data = payload.get("message", {})
        self.message_id = msg_data.get("id")
        self.sender_id = msg_data.get("sender")
        self.text = msg_data.get("text", "")
        self.timestamp = msg_data.get("time")
        
    @property
    def is_self(self):
        """Returns True if the message was sent by the userbot account itself."""
        return self.sender_id == self.client.viewer_id

    async def edit(self, new_text):
        """
        Edits the message content asynchronously.
        Returns a tuple: (success_payload, round_trip_latency_seconds).
        """
        if not self.is_self:
            raise PermissionError("Cannot edit a message sent by another user!")
            
        start_time = time.perf_counter()
        response_payload = await self.client.edit_message(self.chat_id, self.message_id, new_text)
        end_time = time.perf_counter()
        
        latency = end_time - start_time
        # Update local message text
        self.text = new_text
        return response_payload, latency

    async def reply(self, text):
        """Sends a reply to the same chat."""
        return await self.client.send_message(self.chat_id, text)

    @property
    def args_raw(self):
        return utils.get_args_raw(self.text)

    @property
    def args(self):
        return utils.get_args(self.text)

    @property
    def command(self):
        parts = self.text.strip().split(maxsplit=1)
        return parts[0] if parts else ""

    def t(self, key, **kwargs):
        i18n = getattr(self.client, "i18n", None)
        if not i18n:
            return key
        return i18n.t(key, **kwargs)
