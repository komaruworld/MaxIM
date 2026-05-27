import json
import time
import unittest
from unittest import mock

import maxlib.protocol


class ProtocolPayloadTest(unittest.TestCase):
    def test_message_body_renders_text_elements_and_allows_stable_cid(self) -> None:
        body = maxlib.protocol.message_body("**Hi**\n> quoted", cid=-123)

        self.assertEqual(body["text"], "Hi\nquoted")
        self.assertEqual(body["cid"], -123)
        self.assertEqual(body["attaches"], [])
        self.assertEqual(
            body["elements"],
            [
                {"type": "STRONG", "length": 2},
                {"type": "QUOTE", "from": 3, "length": 6},
            ],
        )

    def test_send_message_payload_supports_attaches_link_and_notify(self) -> None:
        attach = {"type": "PHOTO", "token": "file-token"}
        link = {"type": "REPLY", "messageId": "42"}

        payload = maxlib.protocol.send_message_payload(
            140442136,
            "hello",
            cid=-7,
            attaches=[attach],
            link=link,
            notify=False,
        )

        self.assertEqual(payload["chatId"], 140442136)
        self.assertFalse(payload["notify"])
        self.assertEqual(payload["message"]["cid"], -7)
        self.assertEqual(payload["message"]["text"], "hello")
        self.assertEqual(payload["message"]["attaches"], [attach])
        self.assertEqual(payload["message"]["link"], link)

    def test_attachment_builders_create_common_descriptors(self) -> None:
        self.assertEqual(
            maxlib.protocol.photo_attachment("photo-token", width=100, height=80),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_PHOTO,
                "width": 100,
                "height": 80,
                "token": "photo-token",
            },
        )
        self.assertEqual(
            maxlib.protocol.video_attachment(video_id="video-id"),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_VIDEO,
                "id": "video-id",
            },
        )
        self.assertEqual(
            maxlib.protocol.audio_attachment("audio-token"),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_AUDIO,
                "token": "audio-token",
            },
        )
        self.assertEqual(
            maxlib.protocol.file_attachment(
                file_id="file-id",
                filename="report.txt",
                size=42,
            ),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_FILE,
                "filename": "report.txt",
                "size": 42,
                "id": "file-id",
            },
        )
        self.assertEqual(
            maxlib.protocol.sticker_attachment("sticker-id", packId="pack"),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_STICKER,
                "id": "sticker-id",
                "packId": "pack",
            },
        )

    def test_attachment_builders_validate_minimum_identity(self) -> None:
        with self.assertRaises(ValueError):
            maxlib.protocol.attachment("")
        with self.assertRaises(ValueError):
            maxlib.protocol.photo_attachment()

    def test_reply_link_supports_embedded_message_preview(self) -> None:
        message = {"id": "42", "text": "original"}

        link = maxlib.protocol.reply_link("42", message=message)

        self.assertEqual(
            link,
            {
                "type": maxlib.protocol.LINK_TYPE_REPLY,
                "messageId": "42",
                "message": message,
            },
        )

    def test_reply_message_payload_builds_visible_reply_link(self) -> None:
        payload = maxlib.protocol.reply_message_payload(
            140442136,
            "116642650903431438",
            "answer",
            cid=-8,
            notify=False,
        )

        self.assertEqual(payload["chatId"], 140442136)
        self.assertFalse(payload["notify"])
        self.assertEqual(payload["message"]["cid"], -8)
        self.assertEqual(payload["message"]["text"], "answer")
        self.assertEqual(
            payload["message"]["link"],
            {
                "type": "REPLY",
                "messageId": "116642650903431438",
            },
        )

    def test_send_message_payload_generates_negative_timestamp_cid(self) -> None:
        with mock.patch.object(time, "time", return_value=1779825605.826):
            payload = maxlib.protocol.send_message_payload("chat", "hello")

        self.assertEqual(payload["message"]["cid"], -1779825605826)

    def test_edit_message_payload_supports_attachments(self) -> None:
        attachment = {"type": "FILE", "id": "document"}

        payload = maxlib.protocol.edit_message_payload(
            "chat",
            "message",
            "__updated__",
            attachments=[attachment],
        )

        self.assertEqual(payload["chatId"], "chat")
        self.assertEqual(payload["messageId"], "message")
        self.assertEqual(payload["text"], "updated")
        self.assertEqual(payload["elements"], [{"type": "UNDERLINE", "length": 7}])
        self.assertEqual(payload["attachments"], [attachment])

    def test_ping_payload(self) -> None:
        self.assertEqual(
            maxlib.protocol.ping_payload("viewer", request_time=123),
            {"userId": "viewer", "time": 123},
        )

    def test_websocket_request_builds_frame_with_timeout(self) -> None:
        request = maxlib.protocol.websocket_request(
            maxlib.protocol.OPCODE_PING,
            {"userId": "viewer", "time": 0},
            timeout=2.5,
        )

        self.assertEqual(request.opcode, maxlib.protocol.OPCODE_PING)
        self.assertEqual(request.payload, {"userId": "viewer", "time": 0})
        self.assertEqual(request.timeout, 2.5)
        self.assertEqual(
            request.frame(seq=4),
            maxlib.protocol.websocket_frame(
                4,
                maxlib.protocol.OPCODE_PING,
                {"userId": "viewer", "time": 0},
            ),
        )

    def test_request_from_payload_builder(self) -> None:
        request = maxlib.protocol.request_from_payload_builder(
            maxlib.protocol.OPCODE_PING,
            maxlib.protocol.ping_payload,
            "viewer",
            request_time=123,
            timeout=4,
        )

        self.assertEqual(request.opcode, maxlib.protocol.OPCODE_PING)
        self.assertEqual(request.payload, {"userId": "viewer", "time": 123})
        self.assertEqual(request.timeout, 4)

    def test_common_request_factories(self) -> None:
        self.assertEqual(
            maxlib.protocol.send_message_request("chat", "hello", cid=-1).payload,
            maxlib.protocol.send_message_payload("chat", "hello", cid=-1),
        )
        self.assertEqual(
            maxlib.protocol.reply_message_request("chat", "msg", "hello", cid=-2).payload,
            maxlib.protocol.reply_message_payload("chat", "msg", "hello", cid=-2),
        )
        self.assertEqual(
            maxlib.protocol.edit_message_request("chat", "msg", "hello").payload,
            maxlib.protocol.edit_message_payload("chat", "msg", "hello"),
        )
        self.assertEqual(
            maxlib.protocol.photo_upload_request(count=2, profile=True).payload,
            maxlib.protocol.photo_upload_payload(count=2, profile=True),
        )
        self.assertEqual(
            maxlib.protocol.video_upload_request(count=2).payload,
            maxlib.protocol.video_upload_payload(count=2),
        )
        self.assertEqual(
            maxlib.protocol.file_upload_request(count=2).payload,
            maxlib.protocol.file_upload_payload(count=2),
        )
        self.assertEqual(
            maxlib.protocol.video_sources_request("video", "token", "chat", "msg").payload,
            maxlib.protocol.video_sources_payload("video", "token", "chat", "msg"),
        )
        self.assertEqual(
            maxlib.protocol.file_download_request("file", "chat", "msg").payload,
            maxlib.protocol.file_download_payload("file", "chat", "msg"),
        )
        self.assertEqual(
            maxlib.protocol.resolve_link_request("https://web.max.ru/140442136").payload,
            maxlib.protocol.resolve_link_payload("https://web.max.ru/140442136"),
        )
        self.assertEqual(
            maxlib.protocol.update_draft_request(chat_id="chat", text="draft").payload,
            maxlib.protocol.update_draft_payload(chat_id="chat", text="draft"),
        )
        self.assertEqual(
            maxlib.protocol.update_presence_request(chat_id="chat", update_time=123).payload,
            maxlib.protocol.update_presence_payload(chat_id="chat", update_time=123),
        )
        self.assertEqual(
            maxlib.protocol.member_mgmt_request(
                "chat",
                ["user"],
                "ADD",
                type_str="ADMIN",
                show_history=True,
                permissions=7,
            ).payload,
            maxlib.protocol.member_mgmt_payload(
                "chat",
                ["user"],
                "ADD",
                type_str="ADMIN",
                show_history=True,
                permissions=7,
            ),
        )

    def test_extended_request_factories_match_payloads_and_opcodes(self) -> None:
        poll = {"id": "poll", "answers": []}
        cases = [
            (
                maxlib.protocol.handshake_request("device", "ua"),
                maxlib.protocol.OPCODE_HANDSHAKE,
                maxlib.protocol.handshake_payload("device", "ua"),
            ),
            (
                maxlib.protocol.auth_request("token"),
                maxlib.protocol.OPCODE_AUTH,
                maxlib.protocol.auth_payload("token"),
            ),
            (
                maxlib.protocol.refresh_token_request(),
                maxlib.protocol.OPCODE_REFRESH_TOKEN,
                {},
            ),
            (
                maxlib.protocol.bot_start_request("bot", "chat", "start"),
                maxlib.protocol.OPCODE_BOT_START,
                maxlib.protocol.bot_start_payload("bot", "chat", "start"),
            ),
            (
                maxlib.protocol.add_comment_request("parent", "post", text="comment"),
                maxlib.protocol.OPCODE_ADD_COMMENT,
                maxlib.protocol.add_comment_payload("parent", "post", text="comment"),
            ),
            (
                maxlib.protocol.sync_complaints_request(10),
                maxlib.protocol.OPCODE_SYNC_COMPLAINT_REASONS,
                maxlib.protocol.sync_complaints_payload(10),
            ),
            (
                maxlib.protocol.sync_call_history_request(11),
                maxlib.protocol.OPCODE_SYNC_CALL_HISTORY,
                maxlib.protocol.sync_call_history_payload(11),
            ),
            (
                maxlib.protocol.delete_call_history_request(["history"]),
                maxlib.protocol.OPCODE_DELETE_CALL_HISTORY,
                maxlib.protocol.delete_call_history_payload(["history"]),
            ),
            (
                maxlib.protocol.create_call_link_request("conversation"),
                maxlib.protocol.OPCODE_CREATE_CALL_LINK,
                maxlib.protocol.create_call_link_payload("conversation"),
            ),
            (
                maxlib.protocol.update_call_permissions_request(
                    "conversation",
                    audio_enabled=True,
                    video_enabled=False,
                    screen_share_enabled=False,
                    record_allowed=True,
                    waiting_hall=True,
                ),
                maxlib.protocol.OPCODE_UPDATE_CALL_PERMISSIONS,
                maxlib.protocol.update_call_permissions_payload(
                    "conversation",
                    audio_enabled=True,
                    video_enabled=False,
                    screen_share_enabled=False,
                    record_allowed=True,
                    waiting_hall=True,
                ),
            ),
            (
                maxlib.protocol.update_call_name_request("conversation", "Standup"),
                maxlib.protocol.OPCODE_UPDATE_CALL_NAME,
                maxlib.protocol.update_call_name_payload("conversation", "Standup"),
            ),
            (
                maxlib.protocol.update_call_settings_request(
                    "conversation",
                    call_name="Standup",
                    mute_audio=2,
                    waiting_hall=True,
                ),
                maxlib.protocol.OPCODE_UPDATE_CALL_SETTINGS,
                maxlib.protocol.update_call_settings_payload(
                    "conversation",
                    call_name="Standup",
                    mute_audio=2,
                    waiting_hall=True,
                ),
            ),
            (
                maxlib.protocol.call_start_request(
                    "conversation",
                    [140442136],
                    '{"deviceId":"device"}',
                    is_video=False,
                ),
                maxlib.protocol.OPCODE_CALL_START,
                maxlib.protocol.call_start_payload(
                    "conversation",
                    [140442136],
                    '{"deviceId":"device"}',
                    is_video=False,
                ),
            ),
            (
                maxlib.protocol.resolve_call_link_request("joincall/link"),
                maxlib.protocol.OPCODE_RESOLVE_CALL_LINK,
                maxlib.protocol.resolve_call_link_payload("joincall/link"),
            ),
            (
                maxlib.protocol.get_call_settings_request("conversation"),
                maxlib.protocol.OPCODE_GET_CALL_SETTINGS,
                maxlib.protocol.get_call_settings_payload("conversation"),
            ),
            (
                maxlib.protocol.call_join_request(joinLink="joincall/link", isVideo=True),
                maxlib.protocol.OPCODE_CALL_JOIN,
                maxlib.protocol.call_join_payload(joinLink="joincall/link", isVideo=True),
            ),
            (
                maxlib.protocol.add_reaction_request("chat", "msg", "smile"),
                maxlib.protocol.OPCODE_ADD_REACTION,
                maxlib.protocol.add_reaction_payload("chat", "msg", "smile"),
            ),
            (
                maxlib.protocol.remove_reaction_request("chat", "msg"),
                maxlib.protocol.OPCODE_REMOVE_REACTION,
                maxlib.protocol.remove_reaction_payload("chat", "msg"),
            ),
            (
                maxlib.protocol.get_messages_reactions_request("chat", ["msg"]),
                maxlib.protocol.OPCODE_GET_MESSAGES_REACTIONS,
                maxlib.protocol.get_messages_reactions_payload("chat", ["msg"]),
            ),
            (
                maxlib.protocol.get_detailed_reactions_request("chat", "msg", 5),
                maxlib.protocol.OPCODE_GET_DETAILED_REACTIONS,
                maxlib.protocol.get_detailed_reactions_payload("chat", "msg", 5),
            ),
            (
                maxlib.protocol.get_common_chats_request(["user"], "marker", 5),
                maxlib.protocol.OPCODE_GET_COMMON_CHATS,
                maxlib.protocol.get_common_chats_payload(["user"], "marker", 5),
            ),
            (
                maxlib.protocol.request_account_deletion_request(True, 1),
                maxlib.protocol.OPCODE_REQUEST_ACCOUNT_DELETION,
                maxlib.protocol.request_account_deletion_payload(True, 1),
            ),
            (
                maxlib.protocol.get_account_deletion_time_request(),
                maxlib.protocol.OPCODE_GET_ACCOUNT_DELETION_TIME,
                {},
            ),
            (
                maxlib.protocol.get_media_stats_request("chat", "msg", "media"),
                maxlib.protocol.OPCODE_GET_MEDIA_STATS,
                maxlib.protocol.get_media_stats_payload("chat", "msg", "media"),
            ),
            (
                maxlib.protocol.get_organizations_request(["org"]),
                maxlib.protocol.OPCODE_GET_ORGANIZATIONS,
                maxlib.protocol.get_organizations_payload(["org"]),
            ),
            (
                maxlib.protocol.set_chat_reactions_request("chat", True, 3, ["like"], False),
                maxlib.protocol.OPCODE_SET_CHAT_REACTIONS_SETTINGS,
                maxlib.protocol.set_chat_reactions_payload("chat", True, 3, ["like"], False),
            ),
            (
                maxlib.protocol.get_chat_reactions_request(["chat"]),
                maxlib.protocol.OPCODE_GET_CHAT_REACTIONS_SETTINGS,
                maxlib.protocol.get_chat_reactions_payload(["chat"]),
            ),
            (
                maxlib.protocol.manage_favorite_sticker_sets_request(["set"]),
                maxlib.protocol.OPCODE_MANAGE_FAVORITE_STICKER_SETS,
                maxlib.protocol.manage_sticker_sets_payload("FAVORITE_STICKER_SET", ["set"]),
            ),
            (
                maxlib.protocol.manage_recent_stickers_request(["sticker"]),
                maxlib.protocol.OPCODE_MANAGE_RECENT_STICKERS,
                maxlib.protocol.manage_sticker_sets_payload("RECENT", ["sticker"]),
            ),
            (
                maxlib.protocol.sync_folders_request(12),
                maxlib.protocol.OPCODE_SYNC_FOLDERS,
                maxlib.protocol.sync_folders_payload(12),
            ),
            (
                maxlib.protocol.get_folders_request(["folder"]),
                maxlib.protocol.OPCODE_GET_FOLDERS,
                maxlib.protocol.get_folders_payload(["folder"]),
            ),
            (
                maxlib.protocol.create_update_folder_request("folder", "title", ["chat"]),
                maxlib.protocol.OPCODE_CREATE_UPDATE_FOLDER,
                maxlib.protocol.create_update_folder_payload("folder", "title", ["chat"]),
            ),
            (
                maxlib.protocol.reorder_folders_request(["folder"]),
                maxlib.protocol.OPCODE_REORDER_FOLDERS,
                maxlib.protocol.reorder_folders_payload(["folder"]),
            ),
            (
                maxlib.protocol.delete_folders_request(["folder"]),
                maxlib.protocol.OPCODE_DELETE_FOLDERS,
                maxlib.protocol.delete_folders_payload(["folder"]),
            ),
            (
                maxlib.protocol.sync_folder_chats_request("folder", ["chat"]),
                maxlib.protocol.OPCODE_SYNC_FOLDER_CHATS,
                maxlib.protocol.sync_folder_chats_payload("folder", ["chat"]),
            ),
            (
                maxlib.protocol.get_audio_sources_request("audio", "chat", "msg", "token"),
                maxlib.protocol.OPCODE_GET_AUDIO_SOURCES,
                maxlib.protocol.get_audio_sources_payload("audio", "chat", "msg", "token"),
            ),
            (
                maxlib.protocol.sync_banners_request(13),
                maxlib.protocol.OPCODE_SYNC_BANNERS,
                maxlib.protocol.sync_banners_payload(13),
            ),
            (
                maxlib.protocol.vote_poll_request("chat", "msg", "poll", ["answer"]),
                maxlib.protocol.OPCODE_VOTE_POLL,
                maxlib.protocol.vote_poll_payload("chat", "msg", "poll", ["answer"]),
            ),
            (
                maxlib.protocol.get_poll_voters_request("chat", "msg", "poll", "answer", "marker", 5),
                maxlib.protocol.OPCODE_GET_POLL_VOTERS,
                maxlib.protocol.get_poll_voters_payload("chat", "msg", "poll", "answer", "marker", 5),
            ),
            (
                maxlib.protocol.sync_polls_request("chat", [poll]),
                maxlib.protocol.OPCODE_SYNC_POLLS,
                maxlib.protocol.sync_polls_payload("chat", [poll]),
            ),
        ]

        for request, opcode, payload in cases:
            with self.subTest(opcode=opcode):
                self.assertEqual(request.opcode, opcode)
                self.assertEqual(request.payload, payload)

    def test_parse_websocket_frame_wraps_common_fields(self) -> None:
        frame = maxlib.protocol.parse_websocket_frame(
            json.dumps(
                {
                    "cmd": maxlib.protocol.COMMAND_RESPONSE,
                    "seq": 8,
                    "opcode": maxlib.protocol.OPCODE_PING,
                    "payload": {"ok": True},
                }
            )
        )

        self.assertEqual(frame.raw["seq"], 8)
        self.assertEqual(frame.command, maxlib.protocol.COMMAND_RESPONSE)
        self.assertEqual(frame.seq, 8)
        self.assertEqual(frame.opcode, maxlib.protocol.OPCODE_PING)
        self.assertEqual(frame.payload, {"ok": True})
        self.assertEqual(frame.payload_dict, {"ok": True})
        self.assertTrue(frame.is_response)
        self.assertFalse(frame.is_error)
        self.assertFalse(frame.is_new_message)

    def test_parse_websocket_frame_rejects_non_object_json(self) -> None:
        with self.assertRaises(ValueError):
            maxlib.protocol.parse_websocket_frame("[]")

    def test_new_message_ack_frame_matches_web_client_contract(self) -> None:
        frame = maxlib.protocol.new_message_ack_frame(
            seq=55,
            chat_id=140442136,
            message_id="116642650903431438",
        )

        self.assertEqual(
            frame,
            {
                "ver": maxlib.protocol.PROTOCOL_VERSION,
                "cmd": maxlib.protocol.COMMAND_ACK,
                "seq": 55,
                "opcode": maxlib.protocol.OPCODE_NEW_MESSAGE,
                "payload": {
                    "chatId": 140442136,
                    "messageId": "116642650903431438",
                },
            },
        )

    def test_new_message_ack_frame_from_update_extracts_required_ids(self) -> None:
        update = {
            "seq": 55,
            "opcode": maxlib.protocol.OPCODE_NEW_MESSAGE,
            "payload": {
                "chatId": 140442136,
                "message": {"id": "116642650903431438"},
            },
        }

        self.assertEqual(
            maxlib.protocol.new_message_ack_frame_from_update(update),
            maxlib.protocol.new_message_ack_frame(
                seq=55,
                chat_id=140442136,
                message_id="116642650903431438",
            ),
        )

    def test_new_message_ack_frame_from_update_ignores_incomplete_updates(self) -> None:
        self.assertIsNone(maxlib.protocol.new_message_ack_frame_from_update({"seq": "bad"}))
        self.assertIsNone(
            maxlib.protocol.new_message_ack_frame_from_update(
                {"seq": 1, "payload": {"chatId": "chat"}}
            )
        )
        self.assertIsNone(
            maxlib.protocol.new_message_ack_frame_from_update(
                {"seq": 1, "payload": {"message": {"id": "message"}}}
            )
        )

    def test_frame_type_helpers(self) -> None:
        self.assertTrue(maxlib.protocol.is_response_frame({"cmd": 1}))
        self.assertTrue(maxlib.protocol.is_error_frame({"cmd": 3}))
        self.assertTrue(
            maxlib.protocol.is_new_message_frame(
                {"cmd": 0, "opcode": maxlib.protocol.OPCODE_NEW_MESSAGE}
            )
        )
        self.assertFalse(maxlib.protocol.is_error_frame({"cmd": 1}))

    def test_new_attachment_builders(self) -> None:
        self.assertEqual(
            maxlib.protocol.widget_attachment("widget-id", extra="field"),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_WIDGET,
                "id": "widget-id",
                "extra": "field",
            },
        )
        self.assertEqual(
            maxlib.protocol.share_attachment("share-id"),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_SHARE,
                "id": "share-id",
            },
        )
        self.assertEqual(
            maxlib.protocol.app_attachment("app-id"),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_APP,
                "id": "app-id",
            },
        )
        self.assertEqual(
            maxlib.protocol.bot_payload_attachment("bot-payload-id"),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_BOT_PAYLOAD,
                "id": "bot-payload-id",
            },
        )
        self.assertEqual(
            maxlib.protocol.call_attachment("call-id"),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_CALL,
                "id": "call-id",
            },
        )
        self.assertEqual(
            maxlib.protocol.control_attachment("control-id"),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_CONTROL,
                "id": "control-id",
            },
        )
        self.assertEqual(
            maxlib.protocol.contact_attachment("123"),
            {
                "_type": maxlib.protocol.ATTACHMENT_TYPE_CONTACT,
                "contactId": 123,
            },
        )
        with self.assertRaises(ValueError):
            maxlib.protocol.contact_attachment("contact-id")
        self.assertEqual(
            maxlib.protocol.location_attachment(55.7558, 37.6173),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_LOCATION,
                "latitude": 55.7558,
                "longitude": 37.6173,
            },
        )
        self.assertEqual(
            maxlib.protocol.inline_keyboard_attachment([[{"text": "Btn"}]]),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_INLINE_KEYBOARD,
                "buttons": [[{"text": "Btn"}]],
            },
        )
        self.assertEqual(
            maxlib.protocol.reply_keyboard_attachment([[{"text": "Btn"}]]),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_REPLY_KEYBOARD,
                "buttons": [[{"text": "Btn"}]],
            },
        )
        self.assertEqual(
            maxlib.protocol.poll_attachment("poll-id"),
            {
                "type": maxlib.protocol.ATTACHMENT_TYPE_POLL,
                "id": "poll-id",
            },
        )

    def test_new_payload_helpers(self) -> None:
        self.assertEqual(
            maxlib.protocol.photo_upload_payload(count=2, profile=True),
            {"count": 2, "profile": True},
        )
        self.assertEqual(
            maxlib.protocol.video_upload_payload(count=5),
            {"count": 5},
        )
        self.assertEqual(
            maxlib.protocol.file_upload_payload(count=3),
            {"count": 3},
        )
        self.assertEqual(
            maxlib.protocol.video_sources_payload("v123", "tok", "chat", "msg"),
            {"videoId": "v123", "token": "tok", "chatId": "chat", "messageId": "msg"},
        )
        self.assertEqual(
            maxlib.protocol.file_download_payload("f123", "chat", "msg"),
            {"fileId": "f123", "chatId": "chat", "messageId": "msg"},
        )
        self.assertEqual(
            maxlib.protocol.resolve_link_payload("http://deep"),
            {"link": "http://deep"},
        )
        self.assertEqual(
            maxlib.protocol.update_draft_payload(chat_id="chat", text="**draft**", reply_to="msg"),
            {
                "chatId": "chat",
                "draft": {
                    "text": "draft",
                    "elements": [{"type": "STRONG", "length": 5}],
                    "replyTo": "msg",
                },
            },
        )
        self.assertEqual(
            maxlib.protocol.update_presence_payload(chat_id="chat", update_time=123.45),
            {"chatId": "chat", "time": 123.45},
        )
        self.assertEqual(
            maxlib.protocol.member_mgmt_payload("chat", ["u1"], "add", type_str="ADMIN", permissions=7),
            {
                "chatId": "chat",
                "userIds": ["u1"],
                "operation": "add",
                "type": "ADMIN",
                "permissions": 7,
            },
        )
        self.assertEqual(
            maxlib.protocol.bot_start_payload("bot1", "chat1", "start"),
            {"botId": "bot1", "chatId": "chat1", "startParam": "start"},
        )
        self.assertEqual(
            maxlib.protocol.add_comment_payload("parent", "post", extra="val"),
            {"parentId": "parent", "postId": "post", "extra": "val"},
        )
        self.assertEqual(
            maxlib.protocol.sync_complaints_payload(123),
            {"complainSync": 123},
        )
        self.assertEqual(
            maxlib.protocol.sync_call_history_payload(456),
            {"callHistorySync": 456},
        )
        self.assertEqual(
            maxlib.protocol.delete_call_history_payload(["call1"]),
            {"historyIds": ["call1"]},
        )
        self.assertEqual(
            maxlib.protocol.create_call_link_payload("conv1"),
            {"conversationId": "conv1"},
        )
        self.assertEqual(maxlib.protocol.call_mute_state(True), maxlib.protocol.CALL_MUTE_UNMUTED)
        self.assertEqual(maxlib.protocol.call_mute_state(False), maxlib.protocol.CALL_MUTE_PERMANENT)
        self.assertEqual(
            maxlib.protocol.call_mute_state(False, permanent=False),
            maxlib.protocol.CALL_MUTE_MUTED,
        )
        self.assertEqual(
            maxlib.protocol.update_call_permissions_payload(
                "conv1",
                audio_enabled=True,
                video_enabled=False,
                screen_share_enabled=False,
                record_allowed=True,
                waiting_hall=True,
            ),
            {
                "conversationId": "conv1",
                "muteAudio": maxlib.protocol.CALL_MUTE_UNMUTED,
                "muteVideo": maxlib.protocol.CALL_MUTE_PERMANENT,
                "muteScreenSharing": maxlib.protocol.CALL_MUTE_PERMANENT,
                "onlyAdminCanRecord": False,
                "waitingHall": True,
            },
        )
        self.assertEqual(
            maxlib.protocol.update_call_name_payload("conv1", "Weekly"),
            {"conversationId": "conv1", "callName": "Weekly"},
        )
        self.assertEqual(
            maxlib.protocol.update_call_settings_payload(
                "conv1",
                chat_id="chat1",
                call_name="Weekly",
                mute_audio=2,
                mute_video=0,
                mute_screen_sharing=1,
                only_admin_can_record=True,
                waiting_hall=False,
            ),
            {
                "conversationId": "conv1",
                "chatId": "chat1",
                "callName": "Weekly",
                "muteAudio": 2,
                "muteVideo": 0,
                "muteScreenSharing": 1,
                "onlyAdminCanRecord": True,
                "waitingHall": False,
            },
        )
        self.assertEqual(
            maxlib.protocol.resolve_call_link_payload("joincall/abc"),
            {"link": "joincall/abc"},
        )
        self.assertEqual(
            maxlib.protocol.get_call_settings_payload("conv1"),
            {"conversationId": "conv1"},
        )
        self.assertEqual(
            maxlib.protocol.call_join_payload(joinLink="joincall/abc", isVideo=True),
            {"joinLink": "joincall/abc", "isVideo": True},
        )
        self.assertEqual(
            maxlib.protocol.add_reaction_payload("chat1", "msg1", "thumbsup"),
            {
                "chatId": "chat1",
                "messageId": "msg1",
                "reaction": {"reactionType": "EMOJI", "id": "👍"},
            },
        )
        self.assertEqual(
            maxlib.protocol.remove_reaction_payload("chat1", "msg1"),
            {"chatId": "chat1", "messageId": "msg1"},
        )
        self.assertEqual(
            maxlib.protocol.get_messages_reactions_payload("chat1", ["msg1"]),
            {"chatId": "chat1", "messageIds": ["msg1"]},
        )
        self.assertEqual(
            maxlib.protocol.get_detailed_reactions_payload("chat1", "msg1", count=10),
            {"chatId": "chat1", "messageId": "msg1", "count": 10},
        )
        self.assertEqual(
            maxlib.protocol.get_common_chats_payload(["user1"], marker="mark", count=5),
            {"userIds": ["user1"], "marker": "mark", "count": 5},
        )
        self.assertEqual(
            maxlib.protocol.request_account_deletion_payload(delete=True, two_factor_type=1),
            {"delete": True, "type": 1},
        )
        self.assertEqual(
            maxlib.protocol.get_media_stats_payload("chat1", "msg1", "media1"),
            {"chatId": "chat1", "messageId": "msg1", "mediaId": "media1"},
        )
        self.assertEqual(
            maxlib.protocol.get_organizations_payload(["org1"]),
            {"organizationIds": ["org1"]},
        )
        self.assertEqual(
            maxlib.protocol.set_chat_reactions_payload("chat1", True, 5, ["emoji1"]),
            {"chatId": "chat1", "value": True, "count": 5, "reactionIds": ["emoji1"], "included": True},
        )
        self.assertEqual(
            maxlib.protocol.get_chat_reactions_payload(["chat1"]),
            {"chatIds": ["chat1"]},
        )
        self.assertEqual(
            maxlib.protocol.set_chat_reactions_payload("chat1", True, 2, ["like", "love"]),
            {"chatId": "chat1", "value": True, "count": 2, "reactionIds": ["👍", "❤️"], "included": True},
        )
        self.assertEqual(
            maxlib.protocol.manage_sticker_sets_payload("RECENT", ["sticker1"]),
            {"type": "RECENT", "ids": ["sticker1"]},
        )
        self.assertEqual(
            maxlib.protocol.sync_folders_payload(123),
            {"folderSync": 123},
        )
        self.assertEqual(
            maxlib.protocol.get_folders_payload(["folder1"]),
            {"folderIds": ["folder1"]},
        )
        self.assertEqual(
            maxlib.protocol.create_update_folder_payload("f1", "title", include_chat_ids=["c1"]),
            {"id": "f1", "title": "title", "include": ["c1"]},
        )
        self.assertEqual(
            maxlib.protocol.reorder_folders_payload(["f1", "f2"]),
            {"foldersOrder": ["f1", "f2"]},
        )
        self.assertEqual(
            maxlib.protocol.delete_folders_payload(["f1"]),
            {"folderIds": ["f1"]},
        )
        self.assertEqual(
            maxlib.protocol.sync_folder_chats_payload("f1", ["c1"]),
            {"folderId": "f1", "userChatIds": ["c1"]},
        )
        self.assertEqual(
            maxlib.protocol.get_audio_sources_payload("audio1", "chat1", "msg1", "tok"),
            {"audioId": "audio1", "chatId": "chat1", "messageId": "msg1", "token": "tok"},
        )
        self.assertEqual(
            maxlib.protocol.sync_banners_payload(123),
            {"bannersSync": 123},
        )
        self.assertEqual(
            maxlib.protocol.vote_poll_payload("chat1", "msg1", "poll1", [1, 2]),
            {"chatId": "chat1", "messageId": "msg1", "pollId": "poll1", "answersIds": [1, 2]},
        )
        self.assertEqual(
            maxlib.protocol.get_poll_voters_payload("chat1", "msg1", "poll1", 1, marker="mark", count=5),
            {"chatId": "chat1", "messageId": "msg1", "pollId": "poll1", "answerId": 1, "marker": "mark", "count": 5},
        )
        self.assertEqual(
            maxlib.protocol.sync_polls_payload("chat1", [{"pollId": "poll1"}]),
            {"chatId": "chat1", "polls": [{"pollId": "poll1"}]},
        )
        self.assertEqual(
            maxlib.protocol.user_info_payload(["u1", "u2"]),
            {"contactIds": ["u1", "u2"]},
        )
        self.assertEqual(
            maxlib.protocol.join_chat_payload("c1", invite_link="link"),
            {"chatId": "c1", "inviteLink": "link"},
        )
        self.assertEqual(
            maxlib.protocol.chat_history_payload("c1", count=10, offset=5, from_message_id="m1"),
            {"chatId": "c1", "count": 10, "offset": 5, "fromMessageId": "m1"},
        )
        self.assertEqual(
            maxlib.protocol.delete_messages_payload("c1", ["m1", "m2"], for_everyone=False),
            {"chatId": "c1", "messageIds": ["m1", "m2"], "forEveryone": False},
        )
        self.assertEqual(
            maxlib.protocol.pin_message_payload("c1", "m1", pin=False, notify=False),
            {"chatId": "c1", "messageId": "m1", "pin": False, "notify": False},
        )
        self.assertEqual(
            maxlib.protocol.typing_payload("c1", action="RECORDING_VOICE"),
            {"chatId": "c1", "action": "RECORDING_VOICE"},
        )
        
        # Test WebSocketRequest wrapping
        self.assertEqual(
            maxlib.protocol.user_info_request(["u1"]).opcode,
            maxlib.protocol.OPCODE_GET_USER_INFO,
        )
        self.assertEqual(
            maxlib.protocol.join_chat_request("c1").opcode,
            maxlib.protocol.OPCODE_JOIN_CHAT,
        )
        self.assertEqual(
            maxlib.protocol.chat_history_request("c1").opcode,
            maxlib.protocol.OPCODE_GET_CHAT_HISTORY,
        )
        self.assertEqual(
            maxlib.protocol.delete_messages_request("c1", ["m1"]).opcode,
            maxlib.protocol.OPCODE_DELETE_MESSAGE,
        )
        self.assertEqual(
            maxlib.protocol.pin_message_request("c1", "m1").opcode,
            maxlib.protocol.OPCODE_PIN_MESSAGE,
        )
        self.assertEqual(
            maxlib.protocol.typing_request("c1").opcode,
            maxlib.protocol.OPCODE_TYPING,
        )

    def test_normalize_reaction_id_uses_max_emoji_ids(self) -> None:
        self.assertEqual(maxlib.protocol.normalize_reaction_id("like"), "👍")
        self.assertEqual(maxlib.protocol.normalize_reaction_id("thumbsup"), "👍")
        self.assertEqual(maxlib.protocol.normalize_reaction_id("❤️"), "❤️")
        self.assertEqual(maxlib.protocol.normalize_reaction_id("love"), "❤️")
        self.assertEqual(maxlib.protocol.normalize_reaction_id("😂"), "🤣")
        self.assertEqual(maxlib.protocol.normalize_reaction_id("100"), "💯")
        self.assertEqual(maxlib.protocol.normalize_reaction_id("custom"), "custom")
        self.assertEqual(
            maxlib.protocol.add_reaction_payload("chat", "msg", "like")["reaction"]["id"],
            "👍",
        )

    def test_update_profile(self):
        payload = maxlib.protocol.update_profile_payload(
            first_name="John",
            last_name="Doe",
            link="johndoe",
            description="My Bio",
            photo_id=123,
            photo_token="token123",
            avatar_type="USER_AVATAR"
        )
        self.assertEqual(payload["firstName"], "John")
        self.assertEqual(payload["lastName"], "Doe")
        self.assertEqual(payload["link"], "johndoe")
        self.assertEqual(payload["description"], "My Bio")
        self.assertEqual(payload["photoId"], 123)
        self.assertEqual(payload["photoToken"], "token123")
        self.assertEqual(payload["avatarType"], "USER_AVATAR")

        req = maxlib.protocol.update_profile_request(
            first_name="John",
            last_name="Doe",
        )
        self.assertEqual(req.opcode, maxlib.protocol.OPCODE_UPDATE_PROFILE)
        self.assertEqual(req.payload["firstName"], "John")
        self.assertEqual(req.payload["lastName"], "Doe")


if __name__ == "__main__":
    unittest.main()
