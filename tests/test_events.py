import unittest

import maxlib.events
import userbot.events


class FakeClient:
    def __init__(self) -> None:
        self.viewer_id = 67598148
        self.calls = []

    async def send_message(self, *args, **kwargs):
        self.calls.append(("send_message", args, kwargs))
        return {"sent": True}

    async def reply_message(self, *args, **kwargs):
        self.calls.append(("reply_message", args, kwargs))
        return {"replied": True}


class MessageUpdateTest(unittest.IsolatedAsyncioTestCase):
    def test_userbot_event_extends_maxlib_message_update(self) -> None:
        self.assertTrue(issubclass(userbot.events.MessageEvent, maxlib.events.MessageUpdate))

    def test_message_update_parses_common_fields_and_args(self) -> None:
        client = FakeClient()
        raw_update = {
            "cmd": 0,
            "seq": 1,
            "opcode": 128,
            "payload": {
                "chatId": 140442136,
                "unread": 3,
                "message": {
                    "id": "116642650903431438",
                    "sender": 67598148,
                    "time": 1779825605826,
                    "text": ".cmd one two",
                },
            }
        }

        event = maxlib.events.MessageUpdate(client, raw_update)

        self.assertEqual(event.chat_id, 140442136)
        self.assertEqual(event.command, 0)
        self.assertEqual(event.seq, 1)
        self.assertEqual(event.opcode, 128)
        self.assertEqual(event.unread, 3)
        self.assertEqual(event.payload.chat_id, 140442136)
        self.assertEqual(event.message_id, "116642650903431438")
        self.assertEqual(event.sender_id, 67598148)
        self.assertEqual(event.timestamp, 1779825605826)
        self.assertEqual(event.text, ".cmd one two")
        self.assertEqual(event.message.id, "116642650903431438")
        self.assertEqual(event.message.text, ".cmd one two")
        self.assertTrue(event.is_self)
        self.assertEqual(event.args, ["one", "two"])
        self.assertEqual(event.args_raw, "one two")

    def test_is_self_handles_string_integer_mismatch(self) -> None:
        client = FakeClient()
        client.viewer_id = "67598148"  # String viewer_id (as loaded from session.json)
        raw_update = {
            "payload": {
                "message": {
                    "sender": 67598148,  # Integer sender (as returned by WebSocket)
                }
            }
        }
        event = maxlib.events.MessageUpdate(client, raw_update)
        self.assertTrue(event.is_self)

        # Mismatch with viewer_id as integer and sender as string
        client.viewer_id = 67598148
        raw_update["payload"]["message"]["sender"] = "67598148"
        event2 = maxlib.events.MessageUpdate(client, raw_update)
        self.assertTrue(event2.is_self)

        # Mismatch with non-matching IDs
        client.viewer_id = "67598148"
        raw_update["payload"]["message"]["sender"] = 12345
        event3 = maxlib.events.MessageUpdate(client, raw_update)
        self.assertFalse(event3.is_self)

    async def test_reply_uses_visible_reply_link_when_message_id_exists(self) -> None:
        client = FakeClient()
        raw_update = {
            "payload": {
                "chatId": 140442136,
                "message": {
                    "id": "116642650903431438",
                    "sender": 67598148,
                    "text": ".ping",
                },
            }
        }
        event = maxlib.events.MessageUpdate(client, raw_update)

        result = await event.reply("pong", cid=-10, notify=False)

        self.assertEqual(result, {"replied": True})
        self.assertEqual(len(client.calls), 1)
        name, args, kwargs = client.calls[0]
        self.assertEqual(name, "reply_message")
        self.assertEqual(args, (140442136, "116642650903431438", "pong"))
        self.assertEqual(kwargs["cid"], -10)
        self.assertFalse(kwargs["notify"])
        self.assertEqual(kwargs["reply_message"], event.msg_data)

    async def test_reply_falls_back_to_send_message_without_message_id(self) -> None:
        client = FakeClient()
        raw_update = {"payload": {"chatId": 140442136, "message": {"text": ".ping"}}}
        event = maxlib.events.MessageUpdate(client, raw_update)

        result = await event.reply("pong")

        self.assertEqual(result, {"sent": True})
        self.assertEqual(len(client.calls), 1)
        name, args, kwargs = client.calls[0]
        self.assertEqual(name, "send_message")
        self.assertEqual(args, (140442136, "pong"))
        self.assertTrue(kwargs["notify"])

    def test_message_edit_event_parsing(self) -> None:
        raw = {
            "payload": {
                "chatId": "chat1",
                "messageId": "msg1",
                "text": "new text",
                "elements": [{"type": "STRONG"}],
                "attachments": [{"type": "PHOTO"}]
            }
        }
        event = maxlib.events.MessageEdit(None, raw)
        self.assertEqual(event.chat_id, "chat1")
        self.assertEqual(event.message_id, "msg1")
        self.assertEqual(event.text, "new text")
        self.assertEqual(event.elements, [{"type": "STRONG"}])
        self.assertEqual(event.attachments, [{"type": "PHOTO"}])

    def test_message_delete_event_parsing(self) -> None:
        raw = {
            "payload": {
                "chatId": "chat1",
                "messageIds": ["msg1", "msg2"],
                "forEveryone": True
            }
        }
        event = maxlib.events.MessageDelete(None, raw)
        self.assertEqual(event.chat_id, "chat1")
        self.assertEqual(event.message_ids, ["msg1", "msg2"])
        self.assertTrue(event.for_everyone)

    def test_user_typing_event_parsing(self) -> None:
        raw = {
            "payload": {
                "chatId": "chat1",
                "userId": "user1",
                "action": "RECORDING_VOICE"
            }
        }
        event = maxlib.events.UserTyping(None, raw)
        self.assertEqual(event.chat_id, "chat1")
        self.assertEqual(event.user_id, "user1")
        self.assertEqual(event.action, "RECORDING_VOICE")

    def test_user_presence_event_parsing(self) -> None:
        raw = {
            "payload": {
                "userId": "user1",
                "time": 123.45,
                "online": True
            }
        }
        event = maxlib.events.UserPresence(None, raw)
        self.assertEqual(event.user_id, "user1")
        self.assertEqual(event.time, 123.45)
        self.assertTrue(event.online)

    def test_event_from_update_returns_typed_wrappers(self) -> None:
        client = FakeClient()

        self.assertIsInstance(
            maxlib.events.event_from_update(client, {"opcode": 128, "payload": {"message": {}}}),
            maxlib.events.MessageUpdate,
        )
        self.assertIsInstance(
            maxlib.events.event_from_update(client, {"opcode": 67, "payload": {}}),
            maxlib.events.MessageEdit,
        )
        self.assertIsInstance(
            maxlib.events.event_from_update(client, {"opcode": 66, "payload": {}}),
            maxlib.events.MessageDelete,
        )
        self.assertIsInstance(
            maxlib.events.event_from_update(client, {"opcode": 175, "payload": {}}),
            maxlib.events.UserTyping,
        )
        self.assertIsInstance(
            maxlib.events.event_from_update(client, {"opcode": 177, "payload": {}}),
            maxlib.events.UserPresence,
        )

    def test_event_from_update_falls_back_to_generic_event(self) -> None:
        event = maxlib.events.event_from_update(
            None,
            {
                "cmd": 0,
                "seq": 55,
                "opcode": 9999,
                "payload": {"ok": True},
            },
        )

        self.assertIsInstance(event, maxlib.events.UpdateEvent)
        self.assertEqual(event.command, 0)
        self.assertEqual(event.seq, 55)
        self.assertEqual(event.opcode, 9999)
        self.assertEqual(event.payload, {"ok": True})
        self.assertEqual(maxlib.events.event_type_name(event.raw_data), "UpdateEvent")


if __name__ == "__main__":
    unittest.main()
