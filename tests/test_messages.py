import unittest

import maxlib.messages


class MessageParsingTest(unittest.TestCase):
    def test_update_field_helpers_return_message_values(self) -> None:
        raw_update = {
            "payload": {
                "chatId": -1779825605730,
                "unread": 2,
                "message": {
                    "id": "116642650903431438",
                    "sender": 67598148,
                    "time": 1779825605826,
                    "text": "ZOV",
                    "elements": [{"type": "STRONG", "length": 3}],
                    "attaches": [{"type": "PHOTO", "id": "photo"}],
                },
            }
        }
        message = maxlib.messages.message_from_update(raw_update)

        self.assertEqual(maxlib.messages.chat_id_from_update(raw_update), -1779825605730)
        self.assertEqual(maxlib.messages.unread_from_update(raw_update), 2)
        self.assertEqual(maxlib.messages.message_id(message), "116642650903431438")
        self.assertEqual(maxlib.messages.sender_id(message), 67598148)
        self.assertEqual(maxlib.messages.message_timestamp(message), 1779825605826)
        self.assertEqual(maxlib.messages.message_text(message), "ZOV")
        self.assertEqual(
            maxlib.messages.message_elements(message),
            [{"type": "STRONG", "length": 3}],
        )
        self.assertEqual(
            maxlib.messages.message_attaches(message),
            [{"type": "PHOTO", "id": "photo"}],
        )

    def test_update_payload_wraps_common_payload_fields(self) -> None:
        raw_update = {
            "payload": {
                "chatId": -1779825605730,
                "unread": 2,
                "message": {
                    "id": "116642650903431438",
                    "sender": 67598148,
                    "text": "ZOV",
                },
            }
        }

        payload = maxlib.messages.update_payload_from_update(raw_update)

        self.assertEqual(payload.raw, raw_update["payload"])
        self.assertEqual(payload.chat_id, -1779825605730)
        self.assertEqual(payload.unread, 2)
        self.assertEqual(payload.message_raw["id"], "116642650903431438")
        self.assertEqual(payload.message.id, "116642650903431438")
        self.assertEqual(payload.message.text, "ZOV")

    def test_message_object_wraps_raw_message_fields(self) -> None:
        raw_message = {
            "id": "reply",
            "sender": 67598148,
            "time": 1779825605826,
            "text": "answer",
            "elements": [{"type": "EMPHASIZED", "length": 6}],
            "attaches": [{"type": "FILE", "id": "file"}],
            "link": {
                "type": "REPLY",
                "messageId": "original",
                "message": {
                    "id": "original",
                    "sender": 123,
                    "text": "question",
                },
            },
        }

        message = maxlib.messages.Message(raw_message)

        self.assertEqual(message.id, "reply")
        self.assertEqual(message.sender, 67598148)
        self.assertEqual(message.timestamp, 1779825605826)
        self.assertEqual(message.text, "answer")
        self.assertEqual(message.elements, [{"type": "EMPHASIZED", "length": 6}])
        self.assertEqual(message.attaches, [{"type": "FILE", "id": "file"}])
        self.assertEqual(message.reply_message_id, "original")
        self.assertEqual(message.link["type"], "REPLY")
        self.assertIsNotNone(message.linked_message)
        self.assertEqual(message.linked_message.id, "original")
        self.assertEqual(message.linked_message.text, "question")

    def test_attachment_helpers_filter_and_wrap_message_attaches(self) -> None:
        raw_message = {
            "attaches": [
                {"type": "PHOTO", "id": "photo-id", "token": "photo-token"},
                {"type": "FILE", "id": "file-id", "filename": "report.txt"},
            ],
        }

        message = maxlib.messages.Message(raw_message)

        self.assertEqual(maxlib.messages.first_attachment(raw_message)["id"], "photo-id")
        self.assertEqual(maxlib.messages.first_attachment(raw_message, "file")["id"], "file-id")
        self.assertIsNone(maxlib.messages.first_attachment(raw_message, "video"))
        self.assertEqual(maxlib.messages.attachments_by_type(raw_message, "photo"), [raw_message["attaches"][0]])
        self.assertEqual(len(message.attachments), 2)
        self.assertEqual(message.attachments[0].type, "PHOTO")
        self.assertEqual(message.attachments[0].id, "photo-id")
        self.assertEqual(message.attachments[0].token, "photo-token")
        self.assertIsNone(message.attachments[0].filename)
        self.assertTrue(message.attachments[0].is_media)
        self.assertEqual(message.attachments[1].filename, "report.txt")

    def test_reaction_helpers_tolerate_common_shapes(self) -> None:
        raw_message = {
            "reactions": [
                {"reaction": {"reactionType": "EMOJI", "id": "like"}, "count": 2, "selected": True},
                {"type": "EMOJI", "reactionId": "fire", "count": 1},
            ],
        }

        reactions = maxlib.messages.message_reactions(raw_message)
        message = maxlib.messages.Message(raw_message)

        self.assertEqual(len(reactions), 2)
        self.assertEqual(reactions[0].id, "like")
        self.assertEqual(reactions[0].type, "EMOJI")
        self.assertEqual(reactions[0].count, 2)
        self.assertTrue(reactions[0].selected)
        self.assertTrue(reactions[0].is_selected)
        self.assertEqual(reactions[1].id, "fire")
        self.assertFalse(reactions[1].selected)
        self.assertEqual(message.reactions, reactions)
        self.assertEqual(maxlib.messages.message_reactions({"reactions": "bad"}), [])

    def test_poll_helper_reads_poll_objects_and_poll_attachments(self) -> None:
        direct_message = {
            "poll": {
                "pollId": "poll-id",
                "question": "Pick one",
                "answers": [{"id": 1, "text": "Yes"}],
                "multiple": True,
            },
        }
        attached_message = {
            "attaches": [
                {
                    "type": "POLL",
                    "id": "attached-poll",
                    "title": "Fallback title",
                    "options": [{"id": 2, "text": "No"}],
                    "isClosed": True,
                }
            ],
        }

        direct_poll = maxlib.messages.message_poll(direct_message)
        attached_poll = maxlib.messages.Message(attached_message).poll

        self.assertEqual(direct_poll.id, "poll-id")
        self.assertEqual(direct_poll.question, "Pick one")
        self.assertEqual(direct_poll.answers, [{"id": 1, "text": "Yes"}])
        self.assertTrue(direct_poll.multiple)
        self.assertFalse(direct_poll.closed)
        self.assertEqual(attached_poll.id, "attached-poll")
        self.assertEqual(attached_poll.question, "Fallback title")
        self.assertEqual(attached_poll.answers, [{"id": 2, "text": "No"}])
        self.assertFalse(attached_poll.multiple)
        self.assertTrue(attached_poll.closed)
        self.assertIsNone(maxlib.messages.message_poll({"attaches": []}))

    def test_message_object_from_update_wraps_missing_message_as_empty(self) -> None:
        message = maxlib.messages.message_object_from_update({"payload": {}})

        self.assertEqual(message.raw, {})
        self.assertIsNone(message.id)
        self.assertEqual(message.text, "")
        self.assertEqual(message.elements, [])
        self.assertEqual(message.attaches, [])
        self.assertEqual(message.link, {})
        self.assertIsNone(message.linked_message)

    def test_message_helpers_tolerate_missing_or_bad_shapes(self) -> None:
        raw_update = {"payload": {"message": "not-a-dict"}}
        message = {"text": 123, "elements": ["bad"], "attaches": [None]}

        self.assertEqual(maxlib.messages.payload_from_update({}), {})
        self.assertEqual(maxlib.messages.update_payload_from_update({}).raw, {})
        self.assertEqual(maxlib.messages.message_from_update(raw_update), {})
        self.assertEqual(maxlib.messages.message_text(message), "")
        self.assertEqual(maxlib.messages.message_elements(message), [])
        self.assertEqual(maxlib.messages.message_attaches(message), [])
        self.assertEqual(maxlib.messages.message_link({"link": None}), {})
        self.assertIsNone(maxlib.messages.linked_message({"link": {"message": "bad"}}))
        self.assertEqual(maxlib.messages.message_attachment_objects(message), [])
        self.assertEqual(maxlib.messages.attachments_by_type(message, "file"), [])
        self.assertEqual(maxlib.messages.message_reactions({"reactionStats": {"items": "bad"}}), [])


if __name__ == "__main__":
    unittest.main()
