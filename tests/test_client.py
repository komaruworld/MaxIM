import asyncio
import json
import unittest
from unittest import mock

import maxlib.client
import maxlib.entities
import maxlib.errors
import maxlib.messages
import maxlib.protocol


class FakeWebSocket:
    def __init__(
        self,
        received: list[str] | None = None,
        client: maxlib.client.MaxClient | None = None,
    ) -> None:
        self.sent: list[str] = []
        self.received = received or []
        self.client = client

    async def send(self, data: str) -> None:
        self.sent.append(data)

    async def recv(self) -> str:
        if not self.received:
            raise RuntimeError("No fake websocket frames queued.")
        item = self.received.pop(0)
        if self.client is not None and not self.received:
            self.client.is_running = False
        return item


class ClientHelpersTest(unittest.IsolatedAsyncioTestCase):
    async def test_send_request_sends_descriptor_frame_and_resolves_payload(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        client.ws = FakeWebSocket()
        request = maxlib.protocol.websocket_request(
            maxlib.protocol.OPCODE_PING,
            {"userId": "viewer", "time": 0},
            timeout=1.0,
        )

        task = asyncio.create_task(client.send_request(request))
        await asyncio.sleep(0)

        self.assertEqual(len(client.ws.sent), 1)
        self.assertEqual(
            json.loads(client.ws.sent[0]),
            request.frame(seq=0),
        )

        future = client.pending_requests[0]
        future.set_result({"ok": True})
        result = await task

        self.assertEqual(result, {"ok": True})
        self.assertEqual(client.seq, 1)
        self.assertIs(client.pending_requests[0], future)

    async def test_ping_uses_protocol_helper(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        calls = []

        async def send_request(request):
            calls.append(request)
            return {"ok": True}

        client.send_request = send_request

        result = await client.ping()

        self.assertEqual(result, {"ok": True})
        self.assertEqual(len(calls), 1)
        self.assertEqual(
            calls[0],
            maxlib.protocol.ping_request("viewer", 0),
        )

    async def test_reply_message_uses_protocol_helper(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        calls = []

        async def send_request(request):
            calls.append(request)
            return {"sent": True}

        client.send_request = send_request

        result = await client.reply_message(
            140442136,
            "116642650903431438",
            "reply text",
            cid=-9,
            notify=False,
        )

        self.assertEqual(result, {"sent": True})
        self.assertEqual(len(calls), 1)
        self.assertEqual(
            calls[0],
            maxlib.protocol.reply_message_request(
                140442136,
                "116642650903431438",
                "reply text",
                cid=-9,
                notify=False,
            ),
        )

    async def test_send_contact_sends_contact_attachment(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        calls = []

        async def send_request(request):
            calls.append(request)
            return {"sent": True}

        client.send_request = send_request

        result = await client.send_contact("chat", "123")

        self.assertEqual(result, {"sent": True})
        self.assertEqual(
            calls,
            [
                maxlib.protocol.send_message_request(
                    "chat",
                    "",
                    attaches=[maxlib.protocol.contact_attachment(123)],
                )
            ],
        )

    async def test_download_lookup_methods_use_protocol_helpers(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        calls = []

        async def send_request(request):
            calls.append(request)
            return {"ok": True}

        client.send_request = send_request

        self.assertEqual(
            await client.get_video_sources("video", "token", "chat", "msg"),
            {"ok": True},
        )
        self.assertEqual(
            await client.get_file_download_url("file", "chat", "msg"),
            {"ok": True},
        )
        self.assertEqual(await client.resolve_link("https://web.max.ru/140442136"), {"ok": True})

        self.assertEqual(
            calls,
            [
                maxlib.protocol.video_sources_request("video", "token", "chat", "msg"),
                maxlib.protocol.file_download_request("file", "chat", "msg"),
                maxlib.protocol.resolve_link_request("https://web.max.ru/140442136"),
            ],
        )

    async def test_get_attachment_download_url_uses_file_download_for_file_like_media(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        calls = []

        async def get_file_download_url(file_id, chat_id, message_id):
            calls.append((file_id, chat_id, message_id))
            return {"url": "https://cdn.example/file"}

        client.get_file_download_url = get_file_download_url

        url = await client.get_attachment_download_url(
            {"type": "FILE", "id": "file-id", "filename": "report.txt"},
            "chat",
            "msg",
        )

        self.assertEqual(url, "https://cdn.example/file")
        self.assertEqual(calls, [("file-id", "chat", "msg")])

    async def test_get_attachment_download_url_uses_video_sources_for_video(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        calls = []

        async def get_video_sources(video_id, token, chat_id, message_id):
            calls.append((video_id, token, chat_id, message_id))
            return {"sources": [{"url": "https://cdn.example/video"}]}

        client.get_video_sources = get_video_sources

        url = await client.get_attachment_download_url(
            {"type": "VIDEO", "id": "video-id", "token": "video-token"},
            "chat",
            "msg",
        )

        self.assertEqual(url, "https://cdn.example/video")
        self.assertEqual(calls, [("video-id", "video-token", "chat", "msg")])

    async def test_download_attachment_content_returns_bytes_and_safe_filename(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")

        async def get_file_download_url(file_id, chat_id, message_id):
            del file_id, chat_id, message_id
            return {"url": "https://cdn.example/file"}

        client.get_file_download_url = get_file_download_url

        with mock.patch("maxlib.media.download_bytes", mock.AsyncMock(return_value=b"payload")) as download:
            data, filename = await client.download_attachment_content(
                {"type": "FILE", "id": "file-id", "filename": "../report.txt"},
                "chat",
                "msg",
            )

        self.assertEqual(data, b"payload")
        self.assertEqual(filename, "report.txt")
        download.assert_awaited_once_with("https://cdn.example/file")

    async def test_state_methods_use_protocol_helpers(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        calls = []

        async def send_request(request):
            calls.append(request)
            return {"ok": True}

        client.send_request = send_request

        self.assertEqual(await client.update_draft(chat_id="chat", text="draft"), {"ok": True})
        self.assertEqual(await client.update_presence(chat_id="chat", update_time=123), {"ok": True})
        self.assertEqual(
            await client.manage_chat_members(
                "chat",
                ["user"],
                "ADD",
                type_str="ADMIN",
                permissions=7,
            ),
            {"ok": True},
        )

        self.assertEqual(
            calls,
            [
                maxlib.protocol.update_draft_request(chat_id="chat", text="draft"),
                maxlib.protocol.update_presence_request(chat_id="chat", update_time=123),
                maxlib.protocol.member_mgmt_request(
                    "chat",
                    ["user"],
                    "ADD",
                    type_str="ADMIN",
                    permissions=7,
                ),
            ],
        )

    async def test_new_api_methods_use_protocol_helpers(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        calls = []

        async def send_request(request):
            calls.append(request)
            return {"ok": True}

        client.send_request = send_request

        self.assertEqual(await client.get_user_info(["u1"]), {"ok": True})
        self.assertEqual(await client.join_chat("chat", invite_link="link"), {"ok": True})
        self.assertEqual(await client.get_chat_history("chat", count=10, offset=5, from_message_id="m1"), {"ok": True})
        self.assertEqual(await client.delete_messages("chat", ["m1"], for_everyone=False), {"ok": True})
        self.assertEqual(await client.pin_message("chat", "m1", pin=False, notify=False), {"ok": True})
        self.assertEqual(await client.set_typing("chat", action="TYPING"), {"ok": True})
        self.assertEqual(await client.create_call_link("conv1"), {"ok": True})
        self.assertEqual(await client.resolve_call_link("joincall/abc"), {"ok": True})
        self.assertEqual(await client.get_call_settings("conv1"), {"ok": True})
        self.assertEqual(await client.update_call_name("conv1", "Weekly"), {"ok": True})
        self.assertEqual(await client.update_call_permissions("conv1", audio_enabled=True), {"ok": True})
        self.assertEqual(await client.update_call_settings("conv1", call_name="Weekly"), {"ok": True})
        self.assertEqual(await client.call_start("conv1", [140442136], '{"deviceId":"device"}'), {"ok": True})
        self.assertEqual(await client.call_join(joinLink="joincall/abc", isVideo=True), {"ok": True})

        self.assertEqual(
            calls,
            [
                maxlib.protocol.user_info_request(["u1"]),
                maxlib.protocol.join_chat_request("chat", invite_link="link"),
                maxlib.protocol.chat_history_request("chat", count=10, offset=5, from_message_id="m1"),
                maxlib.protocol.delete_messages_request("chat", ["m1"], for_everyone=False),
                maxlib.protocol.pin_message_request("chat", "m1", pin=False, notify=False),
                maxlib.protocol.typing_request("chat", action="TYPING"),
                maxlib.protocol.create_call_link_request("conv1"),
                maxlib.protocol.resolve_call_link_request("joincall/abc"),
                maxlib.protocol.get_call_settings_request("conv1"),
                maxlib.protocol.update_call_name_request("conv1", "Weekly"),
                maxlib.protocol.update_call_permissions_request("conv1", audio_enabled=True),
                maxlib.protocol.update_call_settings_request("conv1", call_name="Weekly"),
                maxlib.protocol.call_start_request("conv1", [140442136], '{"deviceId":"device"}'),
                maxlib.protocol.call_join_request(joinLink="joincall/abc", isVideo=True),
            ],
        )

    async def test_save_call_settings_splits_name_and_permissions(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        calls = []

        async def send_request(request):
            calls.append(request)
            return {"opcode": request.opcode}

        client.send_request = send_request

        result = await client.save_call_settings(
            "conv1",
            call_name="Weekly",
            audio_enabled=True,
            waiting_hall=False,
        )

        self.assertEqual(
            result,
            {
                "name": {"opcode": maxlib.protocol.OPCODE_UPDATE_CALL_NAME},
                "permissions": {"opcode": maxlib.protocol.OPCODE_UPDATE_CALL_PERMISSIONS},
            },
        )
        self.assertEqual(
            calls,
            [
                maxlib.protocol.update_call_name_request("conv1", "Weekly"),
                maxlib.protocol.update_call_permissions_request(
                    "conv1",
                    audio_enabled=True,
                    waiting_hall=False,
                ),
            ],
        )

    async def test_entity_convenience_methods_wrap_raw_responses(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")

        async def get_user_info(user_ids):
            self.assertEqual(user_ids, ["u1"])
            return {"profiles": [{"userId": "u1", "displayName": "User"}]}

        async def get_common_chats(user_ids, marker=None, count=50):
            self.assertEqual(user_ids, ["u1"])
            self.assertEqual(marker, "m")
            self.assertEqual(count, 1)
            return {"chats": [{"chatId": "c1", "title": "Chat"}]}

        async def get_organizations(organization_ids):
            self.assertEqual(organization_ids, ["org1"])
            return {"organizations": [{"organizationId": "org1", "name": "Org"}]}

        async def sync_folders(sync_time):
            self.assertEqual(sync_time, 0)
            return {"folders": [{"folderId": "folder1", "title": "Folder"}]}

        async def get_folders(folder_ids):
            self.assertEqual(folder_ids, ["folder1"])
            return {"payload": {"folders": [{"id": "folder1", "title": "Folder"}]}}

        client.get_user_info = get_user_info
        client.get_common_chats = get_common_chats
        client.get_organizations = get_organizations
        client.sync_folders = sync_folders
        client.get_folders = get_folders

        users = await client.get_user_entities(["u1"])
        chats = await client.get_common_chat_entities(["u1"], marker="m", count=1)
        organizations = await client.get_organization_entities(["org1"])
        synced_folders = await client.sync_folder_entities(0)
        fetched_folders = await client.get_folder_entities(["folder1"])

        self.assertIsInstance(users[0], maxlib.entities.User)
        self.assertEqual(users[0].id, "u1")
        self.assertEqual(chats[0].id, "c1")
        self.assertEqual(organizations[0].id, "org1")
        self.assertEqual(synced_folders[0].id, "folder1")
        self.assertEqual(fetched_folders[0].title, "Folder")

    async def test_resolve_link_entity_prefers_chat_then_user(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        responses = [
            {"payload": {"chatId": "c1", "title": "Chat"}},
            {"profile": {"userId": "u1", "displayName": "User"}},
        ]

        async def resolve_link(link):
            self.assertEqual(link, "https://web.max.ru/140442136")
            return responses.pop(0)

        client.resolve_link = resolve_link

        chat = await client.resolve_link_entity("https://web.max.ru/140442136")
        user = await client.resolve_link_entity("https://web.max.ru/140442136")

        self.assertIsInstance(chat, maxlib.entities.Chat)
        self.assertEqual(chat.id, "c1")
        self.assertIsInstance(user, maxlib.entities.User)
        self.assertEqual(user.id, "u1")

    async def test_get_chat_history_messages_wraps_messages(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")

        async def get_chat_history(chat_id, count=50, offset=0, from_message_id=None):
            self.assertEqual((chat_id, count, offset, from_message_id), ("chat", 2, 1, "from"))
            return {
                "payload": {
                    "messages": [
                        {"id": "m1", "text": "one"},
                        {"id": "m2", "text": "two"},
                        "bad",
                    ]
                }
            }

        client.get_chat_history = get_chat_history

        messages = await client.get_chat_history_messages(
            "chat",
            count=2,
            offset=1,
            from_message_id="from",
        )

        self.assertEqual(len(messages), 2)
        self.assertIsInstance(messages[0], maxlib.messages.Message)
        self.assertEqual(messages[0].id, "m1")
        self.assertEqual(messages[1].text, "two")

    async def test_ack_new_message_sends_ack_frame(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        ws = FakeWebSocket()
        client.ws = ws

        await client._ack_new_message(
            {
                "seq": 9,
                "opcode": maxlib.protocol.OPCODE_NEW_MESSAGE,
                "payload": {
                    "chatId": "chat",
                    "message": {"id": "message"},
                },
            }
        )

        self.assertEqual(len(ws.sent), 1)
        self.assertEqual(
            json.loads(ws.sent[0]),
            maxlib.protocol.new_message_ack_frame(9, "chat", "message"),
        )

    async def test_ack_new_message_ignores_incomplete_update(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        ws = FakeWebSocket()
        client.ws = ws

        await client._ack_new_message({"seq": 9, "payload": {"chatId": "chat"}})

        self.assertEqual(ws.sent, [])

    async def test_listen_loop_resolves_error_frames_as_protocol_errors(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        client.pending_requests[3] = future
        client.is_running = True
        client.ws = FakeWebSocket(
            [
                json.dumps(
                    {
                        "cmd": maxlib.protocol.COMMAND_ERROR,
                        "seq": 3,
                        "opcode": maxlib.protocol.OPCODE_SEND_MESSAGE,
                        "payload": {
                            "error": "chat.not.found",
                            "message": "Chat not found",
                            "localizedMessage": "Чат не найден",
                        },
                    }
                )
            ],
            client=client,
        )

        await client._listen_loop()

        self.assertTrue(future.done())
        with self.assertRaises(maxlib.errors.MaxProtocolError) as context:
            future.result()
        self.assertEqual(context.exception.seq, 3)
        self.assertEqual(context.exception.opcode, maxlib.protocol.OPCODE_SEND_MESSAGE)
        self.assertEqual(context.exception.code, "chat.not.found")
        self.assertEqual(str(context.exception), "[0x40 chat.not.found] Chat not found")

    async def test_update_profile(self) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")

        async def send_request(request):
            self.assertEqual(request.opcode, maxlib.protocol.OPCODE_UPDATE_PROFILE)
            self.assertEqual(request.payload["firstName"], "Alice")
            self.assertEqual(request.payload["description"], "New bio")
            return {"ok": True}

        client.send_request = send_request
        res = await client.update_profile(first_name="Alice", bio="New bio")
        self.assertEqual(res, {"ok": True})

    @mock.patch("aiohttp.ClientSession.post")
    async def test_update_avatar(self, mock_post) -> None:
        client = maxlib.client.MaxClient("token", "viewer", "device")

        async def request_photo_upload(count, profile):
            self.assertEqual(count, 1)
            self.assertTrue(profile)
            return {
                "url": "https://upload.max.ru/path"
            }

        async def update_profile(photo_token, avatar_type):
            self.assertEqual(photo_token, "my_token")
            self.assertEqual(avatar_type, "USER_AVATAR")
            return {"ok": True}

        client.request_photo_upload = request_photo_upload
        client.update_profile = update_profile

        # Mock aiohttp response
        mock_resp = mock.AsyncMock()
        mock_resp.status = 200
        mock_resp.json = mock.AsyncMock(return_value={
            "photos": [{"token": "my_token"}]
        })

        mock_context = mock.AsyncMock()
        mock_context.__aenter__.return_value = mock_resp
        mock_post.return_value = mock_context

        res = await client.update_avatar(b"imagebytes", "avatar.jpg")
        self.assertEqual(res, {"ok": True})

        # Verify post arguments
        mock_post.assert_called_once()
        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], "https://upload.max.ru/path")


if __name__ == "__main__":
    unittest.main()
