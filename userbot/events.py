import time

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
        link_data = msg_data.get("link") if isinstance(msg_data.get("link"), dict) else {}
        linked_message = link_data.get("message") if isinstance(link_data.get("message"), dict) else None
        self.reply_msg_id = (
            msg_data.get("replyMsgId")
            or link_data.get("messageId")
            or (linked_message or {}).get("id")
        )
        self.replied_message = self._find_replied_message(raw_data)
        self.msg_data = msg_data
        
    @property
    def is_self(self):
        """Returns True if the message was sent by the userbot account itself."""
        return self.sender_id == self.client.viewer_id

    @property
    def args(self):
        """Returns a list of arguments passed after the command (split by whitespace)."""
        parts = self.text.strip().split()
        if len(parts) > 1:
            return parts[1:]
        return []

    @property
    def args_raw(self):
        """Returns the raw unparsed string of arguments trailing the command."""
        parts = self.text.strip().split(maxsplit=1)
        if len(parts) > 1:
            return parts[1]
        return ""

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

    def _find_replied_message(self, raw_data):
        """Returns embedded replied message JSON when MAX includes it in the update."""
        message_keys = {
            "replyMessage",
            "repliedMessage",
            "reply",
            "quotedMessage",
            "quoted",
            "originalMessage",
            "linkedMessage",
        }

        def walk(value):
            if isinstance(value, dict):
                link = value.get("link")
                if isinstance(link, dict) and link.get("type") == "REPLY":
                    message = link.get("message")
                    if isinstance(message, dict):
                        return message
                for key in message_keys:
                    item = value.get(key)
                    if isinstance(item, dict):
                        return item
                for item in value.values():
                    found = walk(item)
                    if found is not None:
                        return found
            elif isinstance(value, list):
                for item in value:
                    found = walk(item)
                    if found is not None:
                        return found
            return None

        return walk(raw_data)

    def t(self, key, **kwargs):
        """Translates a key with the client's active language pack."""
        return self.client.i18n.t(key, **kwargs)
