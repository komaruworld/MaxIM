"""Userbot event adapters built on maxlib events."""

import maxlib.events


class MessageEvent(maxlib.events.MessageUpdate):
    """Userbot-specific incoming message event."""

    def t(self, key, **kwargs):
        """Translates a key with the client's active language pack."""
        return self.client.i18n.t(key, **kwargs)
