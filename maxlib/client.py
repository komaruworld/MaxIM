"""Reusable asynchronous MAX websocket client."""

import asyncio
import inspect
import json
import logging
import time
from typing import Any

import aiohttp
import websockets

import maxlib.entities
import maxlib.errors
import maxlib.media
import maxlib.messages
import maxlib.protocol


logger = logging.getLogger(__name__)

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
        request = maxlib.protocol.websocket_request(opcode, payload, timeout)
        return await self.send_request(request)

    async def send_request(self, request: maxlib.protocol.WebSocketRequest) -> Any:
        """Sends a reusable websocket request descriptor."""
        if self.ws is None:
            raise ConnectionError("MAX websocket is not connected.")

        current_seq = self.seq
        self.seq += 1
        frame = request.frame(current_seq)

        loop = asyncio.get_running_loop()
        future: asyncio.Future[Any] = loop.create_future()
        self.pending_requests[current_seq] = future

        try:
            await self.ws.send(json.dumps(frame))
            return await asyncio.wait_for(future, timeout=request.timeout)
        except asyncio.TimeoutError as error:
            self.pending_requests.pop(current_seq, None)
            raise maxlib.errors.MaxRequestTimeoutError(
                f"Request sequence {current_seq} (opcode {request.opcode}) timed out "
                f"after {request.timeout} seconds."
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

        logger.info("Connecting to MAX WebSocket at %s.", self.ws_url)
        self.ws = await websockets.connect(self.ws_url, **connect_args)
        logger.info("WebSocket connected successfully.")

    async def authenticate(self) -> None:
        """Runs MAX device handshake and token authentication."""
        logger.info("Sending device handshake.")
        await self.send_request(
            maxlib.protocol.handshake_request(
                device_id=self.device_id,
                user_agent=DEFAULT_USER_AGENT,
            ),
        )
        logger.info("Handshake approved by server.")

        logger.info("Authenticating session token.")
        await self.send_request(maxlib.protocol.auth_request(self.token))
        logger.info("Successfully authenticated.")
        self.start_time = time.time()

    async def ping(self, request_time: int | float = 0) -> Any:
        """Sends a lightweight ping request through the websocket."""
        return await self.send_request(maxlib.protocol.ping_request(self.viewer_id, request_time))

    async def send_message(
        self,
        chat_id: int | str,
        text: Any,
        *,
        cid: int | None = None,
        attaches: list[dict[str, Any]] | None = None,
        link: dict[str, Any] | None = None,
        notify: bool = True,
    ) -> Any:
        """Sends a text message to a MAX chat."""
        return await self.send_request(
            maxlib.protocol.send_message_request(
                chat_id,
                text,
                cid=cid,
                attaches=attaches,
                link=link,
                notify=notify,
            ),
        )

    async def reply_message(
        self,
        chat_id: int | str,
        reply_to_message_id: int | str,
        text: Any,
        *,
        cid: int | None = None,
        attaches: list[dict[str, Any]] | None = None,
        notify: bool = True,
        reply_message: dict[str, Any] | None = None,
    ) -> Any:
        """Sends a text message as a visible reply to an existing MAX message."""
        return await self.send_request(
            maxlib.protocol.reply_message_request(
                chat_id,
                reply_to_message_id,
                text,
                cid=cid,
                attaches=attaches,
                notify=notify,
                reply_message=reply_message,
            ),
        )

    async def edit_message(
        self,
        chat_id: int | str,
        message_id: int | str,
        text: Any,
        *,
        attachments: list[dict[str, Any]] | None = None,
    ) -> Any:
        """Edits an existing MAX message."""
        return await self.send_request(
            maxlib.protocol.edit_message_request(
                chat_id,
                message_id,
                text,
                attachments=attachments,
            ),
        )

    async def request_photo_upload(self, count: int = 1, profile: bool = False) -> Any:
        """Requests photo upload URLs via OPCODE_REQUEST_PHOTO_UPLOAD."""
        return await self.send_request(maxlib.protocol.photo_upload_request(count, profile))

    async def request_video_upload(self, count: int = 1) -> Any:
        """Requests video upload URLs via OPCODE_REQUEST_VIDEO_UPLOAD."""
        return await self.send_request(maxlib.protocol.video_upload_request(count))

    async def request_file_upload(self, count: int = 1) -> Any:
        """Requests file upload URLs via OPCODE_REQUEST_FILE_UPLOAD."""
        return await self.send_request(maxlib.protocol.file_upload_request(count))

    async def get_video_sources(
        self,
        video_id: int | str,
        token: str,
        chat_id: int | str,
        message_id: int | str,
    ) -> Any:
        """Requests direct video links for a video message via OPCODE_GET_VIDEO_SOURCES."""
        return await self.send_request(
            maxlib.protocol.video_sources_request(video_id, token, chat_id, message_id),
        )

    async def get_file_download_url(
        self,
        file_id: int | str,
        chat_id: int | str,
        message_id: int | str,
    ) -> Any:
        """Requests the direct download URL of an attachment via OPCODE_REQUEST_FILE_DOWNLOAD."""
        return await self.send_request(
            maxlib.protocol.file_download_request(file_id, chat_id, message_id),
        )

    async def get_attachment_download_url(
        self,
        attachment: dict[str, Any],
        chat_id: int | str,
        message_id: int | str,
    ) -> str:
        """Resolves a direct download URL for a MAX media attachment."""
        target = maxlib.media.download_target_from_attachment(attachment)
        if target.media_type == maxlib.protocol.ATTACHMENT_TYPE_VIDEO:
            if target.token is None:
                raise ValueError("Video attachment download requires token.")
            response = await self.get_video_sources(
                target.media_id,
                target.token,
                chat_id,
                message_id,
            )
        else:
            response = await self.get_file_download_url(target.media_id, chat_id, message_id)

        if not isinstance(response, dict):
            raise ValueError("Download URL response must be an object.")
        url = maxlib.media.download_url_from_response(response)
        if url is None:
            raise ValueError("Download URL response is missing url.")
        return url

    async def download_attachment_content(
        self,
        attachment: dict[str, Any],
        chat_id: int | str,
        message_id: int | str,
    ) -> tuple[bytes, str]:
        """Downloads a MAX media attachment and returns bytes plus safe filename."""
        target = maxlib.media.download_target_from_attachment(attachment)
        url = await self.get_attachment_download_url(attachment, chat_id, message_id)
        return await maxlib.media.download_bytes(url), target.filename

    async def resolve_link(self, link: str) -> Any:
        """Resolves an invitation link or deep link via OPCODE_RESOLVE_LINK."""
        return await self.send_request(maxlib.protocol.resolve_link_request(link))

    async def resolve_link_entity(self, link: str) -> maxlib.entities.Chat | maxlib.entities.User | None:
        """Resolves a MAX link and returns a chat/user wrapper when possible."""
        response = await self.resolve_link(link)
        if not isinstance(response, dict):
            return None

        chat = maxlib.entities.chat_from_response(response)
        if chat is not None:
            return chat
        return maxlib.entities.user_from_response(response)

    async def update_draft(
        self,
        *,
        chat_id: int | str | None = None,
        user_id: int | str | None = None,
        text: Any = None,
        reply_to: int | str | None = None,
    ) -> Any:
        """Sends draft updates for a chat via OPCODE_UPDATE_DRAFT."""
        return await self.send_request(
            maxlib.protocol.update_draft_request(chat_id, user_id, text, reply_to),
        )

    async def update_presence(
        self,
        *,
        chat_id: int | str | None = None,
        user_id: int | str | None = None,
        update_time: int | float | None = None,
    ) -> Any:
        """Sends presence update or read marker status via OPCODE_UPDATE_PRESENCE."""
        return await self.send_request(
            maxlib.protocol.update_presence_request(chat_id, user_id, update_time),
        )

    async def manage_chat_members(
        self,
        chat_id: int | str,
        user_ids: list[int | str],
        operation: str,
        *,
        type_str: str | None = None,
        show_history: bool | None = None,
        clean_msg_period: int | None = None,
        permissions: int | None = None,
    ) -> Any:
        """Manages participants and administrators in a group chat via OPCODE_MEMBER_MGMT."""
        return await self.send_request(
            maxlib.protocol.member_mgmt_request(
                chat_id,
                user_ids,
                operation,
                type_str=type_str,
                show_history=show_history,
                clean_msg_period=clean_msg_period,
                permissions=permissions,
            ),
        )

    async def upload_media_content(
        self,
        file_bytes: bytes,
        filename: str,
        mime_type: str,
        media_type: str,
    ) -> dict[str, Any]:
        """Uploads file content to the retrieved URL and returns its attachment descriptor."""
        media_type_upper = media_type.upper()
        if media_type_upper == maxlib.protocol.ATTACHMENT_TYPE_PHOTO:
            resp = await self.request_photo_upload(count=1)
        elif media_type_upper == maxlib.protocol.ATTACHMENT_TYPE_VIDEO:
            resp = await self.request_video_upload(count=1)
        elif media_type_upper in (maxlib.protocol.ATTACHMENT_TYPE_AUDIO, maxlib.protocol.ATTACHMENT_TYPE_FILE):
            resp = await self.request_file_upload(count=1)
        else:
            raise ValueError(f"Unsupported media_type: {media_type}")

        target = maxlib.media.upload_target_from_response(media_type_upper, resp)

        async with aiohttp.ClientSession() as session:
            if media_type_upper == maxlib.protocol.ATTACHMENT_TYPE_PHOTO:
                data = aiohttp.FormData()
                data.add_field("file", file_bytes, filename=filename, content_type=mime_type)
                async with session.post(target.url, data=data) as http_resp:
                    if http_resp.status not in (200, 201):
                        err_text = await http_resp.text()
                        raise maxlib.errors.MaxHttpUploadError(f"HTTP Photo Upload failed ({http_resp.status}): {err_text}")
                    upload_data = await http_resp.json()
                    return maxlib.media.attachment_from_upload_result(target, upload_data=upload_data)
            else:
                headers = maxlib.media.upload_headers(filename, mime_type, len(file_bytes))
                async with session.post(target.url, data=file_bytes, headers=headers) as http_resp:
                    if http_resp.status not in (200, 201):
                        err_text = await http_resp.text()
                        raise maxlib.errors.MaxHttpUploadError(f"HTTP Upload failed ({http_resp.status}): {err_text}")
                    return maxlib.media.attachment_from_upload_result(
                        target,
                        filename=filename,
                        size=len(file_bytes),
                    )

    async def send_photo(
        self,
        chat_id: int | str,
        file_bytes: bytes,
        filename: str,
        mime_type: str = "image/jpeg",
        text: Any = "",
        *,
        cid: int | None = None,
        notify: bool = True,
    ) -> Any:
        """Sends a photo message to a MAX chat."""
        attach = await self.upload_media_content(file_bytes, filename, mime_type, "PHOTO")
        return await self.send_message(
            chat_id=chat_id,
            text=text,
            cid=cid,
            attaches=[attach],
            notify=notify,
        )

    async def send_video(
        self,
        chat_id: int | str,
        file_bytes: bytes,
        filename: str,
        mime_type: str = "video/mp4",
        text: Any = "",
        *,
        cid: int | None = None,
        notify: bool = True,
    ) -> Any:
        """Sends a video message to a MAX chat."""
        attach = await self.upload_media_content(file_bytes, filename, mime_type, "VIDEO")
        return await self.send_message(
            chat_id=chat_id,
            text=text,
            cid=cid,
            attaches=[attach],
            notify=notify,
        )

    async def send_file(
        self,
        chat_id: int | str,
        file_bytes: bytes,
        filename: str,
        mime_type: str = "application/octet-stream",
        text: Any = "",
        *,
        cid: int | None = None,
        notify: bool = True,
    ) -> Any:
        """Sends a generic file message to a MAX chat."""
        attach = await self.upload_media_content(file_bytes, filename, mime_type, "FILE")
        return await self.send_message(
            chat_id=chat_id,
            text=text,
            cid=cid,
            attaches=[attach],
            notify=notify,
        )

    async def send_audio(
        self,
        chat_id: int | str,
        file_bytes: bytes,
        filename: str,
        mime_type: str = "audio/mpeg",
        text: Any = "",
        *,
        cid: int | None = None,
        notify: bool = True,
    ) -> Any:
        """Sends an audio message to a MAX chat."""
        attach = await self.upload_media_content(file_bytes, filename, mime_type, "AUDIO")
        return await self.send_message(
            chat_id=chat_id,
            text=text,
            cid=cid,
            attaches=[attach],
            notify=notify,
        )

    async def send_contact(
        self,
        chat_id: int | str,
        contact_id: int | str,
        text: Any = "",
        *,
        cid: int | None = None,
        notify: bool = True,
    ) -> Any:
        """Sends a MAX contact card to a chat."""
        attach = maxlib.protocol.contact_attachment(contact_id)
        return await self.send_message(
            chat_id=chat_id,
            text=text,
            cid=cid,
            attaches=[attach],
            notify=notify,
        )

    async def refresh_session_token(self) -> Any:
        """Refreshes the dynamic session token via OPCODE_REFRESH_TOKEN."""
        return await self.send_request(maxlib.protocol.refresh_token_request())

    async def bot_start(self, bot_id: int | str, chat_id: int | str, start_param: str | None = None) -> Any:
        """Starts a bot or sends a start parameter via OPCODE_BOT_START."""
        return await self.send_request(maxlib.protocol.bot_start_request(bot_id, chat_id, start_param))

    async def add_post_comment(self, parent_id: int | str, post_id: int | str, **fields: Any) -> Any:
        """Adds a comment to a channel post via OPCODE_ADD_COMMENT."""
        return await self.send_request(maxlib.protocol.add_comment_request(parent_id, post_id, **fields))

    async def sync_complain_reasons(self, sync_time: int | float) -> Any:
        """Retrieves and syncs complain reasons via OPCODE_SYNC_COMPLAINT_REASONS."""
        return await self.send_request(maxlib.protocol.sync_complaints_request(sync_time))

    async def sync_call_history(self, sync_time: int | float) -> Any:
        """Retrieves and syncs call history via OPCODE_SYNC_CALL_HISTORY."""
        return await self.send_request(maxlib.protocol.sync_call_history_request(sync_time))

    async def delete_call_history(self, history_ids: list[int | str]) -> Any:
        """Deletes specific call history items via OPCODE_DELETE_CALL_HISTORY."""
        return await self.send_request(maxlib.protocol.delete_call_history_request(history_ids))

    async def create_call_link(self, conversation_id: int | str) -> Any:
        """Creates or retrieves a group-call join link via OPCODE_CREATE_CALL_LINK."""
        return await self.send_request(maxlib.protocol.create_call_link_request(conversation_id))

    async def update_call_permissions(
        self,
        conversation_id: int | str,
        *,
        audio_enabled: bool | None = None,
        video_enabled: bool | None = None,
        screen_share_enabled: bool | None = None,
        record_allowed: bool | None = None,
        waiting_hall: bool | None = None,
        mute_audio: int | None = None,
        mute_video: int | None = None,
        mute_screen_sharing: int | None = None,
        permanent_mute: bool = True,
        **fields: Any,
    ) -> Any:
        """Updates group-call permission toggles via OPCODE_UPDATE_CALL_PERMISSIONS."""
        return await self.send_request(
            maxlib.protocol.update_call_permissions_request(
                conversation_id,
                audio_enabled=audio_enabled,
                video_enabled=video_enabled,
                screen_share_enabled=screen_share_enabled,
                record_allowed=record_allowed,
                waiting_hall=waiting_hall,
                mute_audio=mute_audio,
                mute_video=mute_video,
                mute_screen_sharing=mute_screen_sharing,
                permanent_mute=permanent_mute,
                **fields,
            ),
        )

    async def update_call_name(self, conversation_id: int | str, call_name: str) -> Any:
        """Updates a group-call display name via OPCODE_UPDATE_CALL_NAME."""
        return await self.send_request(maxlib.protocol.update_call_name_request(conversation_id, call_name))

    async def update_call_settings(
        self,
        conversation_id: int | str,
        *,
        chat_id: int | str | None = None,
        call_name: str | None = None,
        mute_audio: int | None = None,
        mute_video: int | None = None,
        mute_screen_sharing: int | None = None,
        only_admin_can_record: bool | None = None,
        waiting_hall: bool | None = None,
        **fields: Any,
    ) -> Any:
        """Updates group-call settings via OPCODE_UPDATE_CALL_SETTINGS."""
        return await self.send_request(
            maxlib.protocol.update_call_settings_request(
                conversation_id,
                chat_id=chat_id,
                call_name=call_name,
                mute_audio=mute_audio,
                mute_video=mute_video,
                mute_screen_sharing=mute_screen_sharing,
                only_admin_can_record=only_admin_can_record,
                waiting_hall=waiting_hall,
                **fields,
            ),
        )

    async def call_start(
        self,
        conversation_id: int | str,
        callee_ids: list[int | str],
        internal_params: str,
        *,
        is_video: bool = False,
        **fields: Any,
    ) -> Any:
        """Starts an outgoing MAX call using the MAX Web fast-start request."""
        return await self.send_request(
            maxlib.protocol.call_start_request(
                conversation_id,
                callee_ids,
                internal_params,
                is_video=is_video,
                **fields,
            ),
        )

    async def resolve_call_link(self, link: str) -> Any:
        """Resolves a call join link via OPCODE_RESOLVE_CALL_LINK."""
        return await self.send_request(maxlib.protocol.resolve_call_link_request(link))

    async def get_call_settings(self, conversation_id: int | str) -> Any:
        """Retrieves group-call settings via OPCODE_GET_CALL_SETTINGS."""
        return await self.send_request(maxlib.protocol.get_call_settings_request(conversation_id))

    async def save_call_settings(
        self,
        conversation_id: int | str,
        *,
        call_name: str | None = None,
        audio_enabled: bool | None = None,
        video_enabled: bool | None = None,
        screen_share_enabled: bool | None = None,
        record_allowed: bool | None = None,
        waiting_hall: bool | None = None,
        permanent_mute: bool = True,
    ) -> dict[str, Any]:
        """Saves call name and permission toggles using the same split API as MAX Web."""
        result: dict[str, Any] = {}
        if call_name is not None:
            result["name"] = await self.update_call_name(conversation_id, call_name)

        permissions_changed = any(
            value is not None
            for value in (
                audio_enabled,
                video_enabled,
                screen_share_enabled,
                record_allowed,
                waiting_hall,
            )
        )
        if permissions_changed:
            result["permissions"] = await self.update_call_permissions(
                conversation_id,
                audio_enabled=audio_enabled,
                video_enabled=video_enabled,
                screen_share_enabled=screen_share_enabled,
                record_allowed=record_allowed,
                waiting_hall=waiting_hall,
                permanent_mute=permanent_mute,
            )
        return result

    async def call_join(self, call_id: int | str | None = None, **fields: Any) -> Any:
        """Joins an active call via OPCODE_CALL_JOIN."""
        return await self.send_request(maxlib.protocol.call_join_request(call_id, **fields))

    async def add_reaction(self, chat_id: int | str, message_id: int | str, reaction_id: str) -> Any:
        """Adds an emoji reaction to a message via OPCODE_ADD_REACTION."""
        return await self.send_request(maxlib.protocol.add_reaction_request(chat_id, message_id, reaction_id))

    async def remove_reaction(self, chat_id: int | str, message_id: int | str) -> Any:
        """Removes a reaction from a message via OPCODE_REMOVE_REACTION."""
        return await self.send_request(maxlib.protocol.remove_reaction_request(chat_id, message_id))

    async def get_messages_reactions(self, chat_id: int | str, message_ids: list[int | str]) -> Any:
        """Batch retrieves message reactions via OPCODE_GET_MESSAGES_REACTIONS."""
        return await self.send_request(maxlib.protocol.get_messages_reactions_request(chat_id, message_ids))

    async def get_detailed_reactions(self, chat_id: int | str, message_id: int | str, count: int = 100) -> Any:
        """Retrieves detailed reactions with user info via OPCODE_GET_DETAILED_REACTIONS."""
        return await self.send_request(maxlib.protocol.get_detailed_reactions_request(chat_id, message_id, count))

    async def get_common_chats(self, user_ids: list[int | str], marker: str | None = None, count: int = 50) -> Any:
        """Gets shared/common chats with users via OPCODE_GET_COMMON_CHATS."""
        return await self.send_request(maxlib.protocol.get_common_chats_request(user_ids, marker, count))

    async def get_common_chat_entities(
        self,
        user_ids: list[int | str],
        marker: str | None = None,
        count: int = 50,
    ) -> list[maxlib.entities.Chat]:
        """Gets shared/common chats as `Chat` wrappers."""
        response = await self.get_common_chats(user_ids, marker=marker, count=count)
        return maxlib.entities.chats_from_response(response) if isinstance(response, dict) else []

    async def request_account_deletion(self, delete: bool, two_factor_type: int = 0) -> Any:
        """Schedules or cancels account deletion via OPCODE_REQUEST_ACCOUNT_DELETION."""
        return await self.send_request(maxlib.protocol.request_account_deletion_request(delete, two_factor_type))

    async def get_account_deletion_time(self) -> Any:
        """Retrieves profile delete timer info via OPCODE_GET_ACCOUNT_DELETION_TIME."""
        return await self.send_request(maxlib.protocol.get_account_deletion_time_request())

    async def get_media_stats(self, chat_id: int | str, message_id: int | str, media_id: int | str) -> Any:
        """Retrieves stats of a media/file attachment via OPCODE_GET_MEDIA_STATS."""
        return await self.send_request(maxlib.protocol.get_media_stats_request(chat_id, message_id, media_id))

    async def get_organizations(self, organization_ids: list[int | str]) -> Any:
        """Retrieves details of specified organizations via OPCODE_GET_ORGANIZATIONS."""
        return await self.send_request(maxlib.protocol.get_organizations_request(organization_ids))

    async def get_organization_entities(
        self,
        organization_ids: list[int | str],
    ) -> list[maxlib.entities.Organization]:
        """Retrieves organization details as `Organization` wrappers."""
        response = await self.get_organizations(organization_ids)
        return maxlib.entities.organizations_from_response(response) if isinstance(response, dict) else []

    async def set_chat_reactions_settings(
        self,
        chat_id: int | str,
        value: bool,
        count: int,
        reaction_ids: list[str],
        included: bool = True,
    ) -> Any:
        """Configures allowed emojis/reactions settings for a chat via OPCODE_SET_CHAT_REACTIONS_SETTINGS."""
        return await self.send_request(
            maxlib.protocol.set_chat_reactions_request(chat_id, value, count, reaction_ids, included),
        )

    async def get_chats_reactions_settings(self, chat_ids: list[int | str]) -> Any:
        """Retrieves allowed emojis/reactions configurations for chats via OPCODE_GET_CHAT_REACTIONS_SETTINGS."""
        return await self.send_request(maxlib.protocol.get_chat_reactions_request(chat_ids))

    async def manage_favorite_sticker_sets(self, ids: list[int | str]) -> Any:
        """Manages favorite sticker sets via OPCODE_MANAGE_FAVORITE_STICKER_SETS."""
        return await self.send_request(maxlib.protocol.manage_favorite_sticker_sets_request(ids))

    async def manage_recent_stickers(self, ids: list[int | str]) -> Any:
        """Manages recent stickers via OPCODE_MANAGE_RECENT_STICKERS."""
        return await self.send_request(maxlib.protocol.manage_recent_stickers_request(ids))

    async def sync_folders(self, sync_time: int | float) -> Any:
        """Retrieves and syncs folders configurations via OPCODE_SYNC_FOLDERS."""
        return await self.send_request(maxlib.protocol.sync_folders_request(sync_time))

    async def sync_folder_entities(self, sync_time: int | float) -> list[maxlib.entities.Folder]:
        """Retrieves and syncs folders as `Folder` wrappers."""
        response = await self.sync_folders(sync_time)
        return maxlib.entities.folders_from_response(response) if isinstance(response, dict) else []

    async def get_folders(self, folder_ids: list[str]) -> Any:
        """Retrieves custom folders details via OPCODE_GET_FOLDERS."""
        return await self.send_request(maxlib.protocol.get_folders_request(folder_ids))

    async def get_folder_entities(self, folder_ids: list[str]) -> list[maxlib.entities.Folder]:
        """Retrieves custom folders as `Folder` wrappers."""
        response = await self.get_folders(folder_ids)
        return maxlib.entities.folders_from_response(response) if isinstance(response, dict) else []

    async def create_update_folder(
        self,
        folder_id: str,
        title: str,
        *,
        include_chat_ids: list[int | str] | None = None,
        favorite_chat_ids: list[int | str] | None = None,
        filters: list[str] | None = None,
        options: list[str] | None = None,
    ) -> Any:
        """Creates or updates a custom chat folder via OPCODE_CREATE_UPDATE_FOLDER."""
        return await self.send_request(
            maxlib.protocol.create_update_folder_request(
                folder_id,
                title,
                include_chat_ids=include_chat_ids,
                favorite_chat_ids=favorite_chat_ids,
                filters=filters,
                options=options,
            ),
        )

    async def reorder_folders(self, folders_order: list[str]) -> Any:
        """Reorders custom chat folders via OPCODE_REORDER_FOLDERS."""
        return await self.send_request(maxlib.protocol.reorder_folders_request(folders_order))

    async def delete_folders(self, folder_ids: list[str]) -> Any:
        """Deletes custom chat folders via OPCODE_DELETE_FOLDERS."""
        return await self.send_request(maxlib.protocol.delete_folders_request(folder_ids))

    async def sync_folder_chats(self, folder_id: str, user_chat_ids: list[int | str]) -> Any:
        """Syncs folder chats via OPCODE_SYNC_FOLDER_CHATS."""
        return await self.send_request(maxlib.protocol.sync_folder_chats_request(folder_id, user_chat_ids))

    async def get_audio_sources(
        self,
        audio_id: int | str,
        *,
        chat_id: int | str | None = None,
        message_id: int | str | None = None,
        token: str | None = None,
    ) -> Any:
        """Requests voice message direct audio URLs via OPCODE_GET_AUDIO_SOURCES."""
        return await self.send_request(
            maxlib.protocol.get_audio_sources_request(
                audio_id,
                chat_id=chat_id,
                message_id=message_id,
                token=token,
            ),
        )

    async def sync_banners(self, sync_time: int | float) -> Any:
        """Syncs display banners via OPCODE_SYNC_BANNERS."""
        return await self.send_request(maxlib.protocol.sync_banners_request(sync_time))

    async def vote_poll(
        self,
        chat_id: int | str,
        message_id: int | str,
        poll_id: int | str,
        answers_ids: list[int | str],
    ) -> Any:
        """Votes in a group chat poll via OPCODE_VOTE_POLL."""
        return await self.send_request(maxlib.protocol.vote_poll_request(chat_id, message_id, poll_id, answers_ids))

    async def get_poll_voters(
        self,
        chat_id: int | str,
        message_id: int | str,
        poll_id: int | str,
        answer_id: int | str,
        *,
        marker: str | None = None,
        count: int = 30,
    ) -> Any:
        """Gets option voters lists for a poll via OPCODE_GET_POLL_VOTERS."""
        return await self.send_request(
            maxlib.protocol.get_poll_voters_request(
                chat_id,
                message_id,
                poll_id,
                answer_id,
                marker=marker,
                count=count,
            ),
        )

    async def sync_polls(self, chat_id: int | str, polls: list[dict[str, Any]]) -> Any:
        """Syncs multiple polls configurations via OPCODE_SYNC_POLLS."""
        return await self.send_request(maxlib.protocol.sync_polls_request(chat_id, polls))

    async def get_user_info(self, user_ids: list[int | str]) -> Any:
        """Retrieves detailed contact profiles via OPCODE_GET_USER_INFO."""
        return await self.send_request(maxlib.protocol.user_info_request(user_ids))

    async def get_user_entities(self, user_ids: list[int | str]) -> list[maxlib.entities.User]:
        """Retrieves detailed user profiles as `User` wrappers."""
        response = await self.get_user_info(user_ids)
        return maxlib.entities.users_from_response(response) if isinstance(response, dict) else []

    async def update_profile(
        self,
        *,
        first_name: str | None = None,
        last_name: str | None = None,
        bio: str | None = None,
        username: str | None = None,
        photo_id: int | str | None = None,
        photo_token: str | None = None,
        avatar_type: str | None = None,
    ) -> Any:
        """Updates user profile properties via OPCODE_UPDATE_PROFILE."""
        return await self.send_request(
            maxlib.protocol.update_profile_request(
                first_name=first_name,
                last_name=last_name,
                link=username,
                description=bio,
                photo_id=photo_id,
                photo_token=photo_token,
                avatar_type=avatar_type,
            )
        )

    async def update_avatar(
        self,
        file_bytes: bytes,
        filename: str,
        mime_type: str = "image/jpeg",
    ) -> Any:
        """Uploads and changes the profile picture/avatar via OPCODE_UPDATE_PROFILE."""
        # 1. Request profile photo upload URL
        resp = await self.request_photo_upload(count=1, profile=True)
        target = maxlib.media.upload_target_from_response(maxlib.protocol.ATTACHMENT_TYPE_PHOTO, resp)

        # 2. Perform FormData post upload
        async with aiohttp.ClientSession() as session:
            data = aiohttp.FormData()
            data.add_field("file", file_bytes, filename=filename, content_type=mime_type)
            async with session.post(target.url, data=data) as http_resp:
                if http_resp.status not in (200, 201):
                    err_text = await http_resp.text()
                    raise maxlib.errors.MaxHttpUploadError(f"HTTP Avatar Upload failed ({http_resp.status}): {err_text}")
                upload_data = await http_resp.json()

        # 3. Extract photo token from upload result
        photos = upload_data.get("photos")
        if not isinstance(photos, list) or not photos or not isinstance(photos[0], dict):
            raise ValueError("Photo upload result is missing photos.")
        photo_info = photos[0]
        token = photo_info.get("token")
        if not isinstance(token, str) or not token:
            raise ValueError("Photo upload result is missing token.")

        # 4. Activate new avatar via update_profile
        return await self.update_profile(photo_token=token, avatar_type="USER_AVATAR")

    async def join_chat(self, chat_id: int | str, invite_link: str | None = None) -> Any:
        """Joins a chat via invite link or direct join via OPCODE_JOIN_CHAT."""
        return await self.send_request(maxlib.protocol.join_chat_request(chat_id, invite_link))

    async def get_chat_history(
        self,
        chat_id: int | str,
        count: int = 50,
        offset: int = 0,
        from_message_id: int | str | None = None,
    ) -> Any:
        """Retrieves paginated chat history via OPCODE_GET_CHAT_HISTORY."""
        return await self.send_request(
            maxlib.protocol.chat_history_request(
                chat_id,
                count,
                offset,
                from_message_id,
            )
        )

    async def get_chat_history_messages(
        self,
        chat_id: int | str,
        count: int = 50,
        offset: int = 0,
        from_message_id: int | str | None = None,
    ) -> list[maxlib.messages.Message]:
        """Retrieves paginated chat history as `Message` wrappers."""
        response = await self.get_chat_history(
            chat_id,
            count=count,
            offset=offset,
            from_message_id=from_message_id,
        )
        if not isinstance(response, dict):
            return []
        return [
            maxlib.messages.Message(item)
            for item in self._message_dicts_from_response(response)
        ]

    async def delete_messages(self, chat_id: int | str, message_ids: list[int | str], for_everyone: bool = True) -> Any:
        """Deletes messages via OPCODE_DELETE_MESSAGE."""
        return await self.send_request(maxlib.protocol.delete_messages_request(chat_id, message_ids, for_everyone))

    async def pin_message(self, chat_id: int | str, message_id: int | str, pin: bool = True, notify: bool = True) -> Any:
        """Pins or unpins a message via OPCODE_PIN_MESSAGE."""
        return await self.send_request(maxlib.protocol.pin_message_request(chat_id, message_id, pin, notify))

    async def set_typing(self, chat_id: int | str, action: str = "TYPING") -> Any:
        """Broadcasts typing indicators to a chat via OPCODE_TYPING."""
        return await self.send_request(maxlib.protocol.typing_request(chat_id, action))

    async def handle_message_update(self, raw_data: dict[str, Any]) -> None:
        """Handles a new-message update.

        Subclasses override this method. The base implementation intentionally
        does nothing.
        """
        del raw_data  # Unused in the base class.

    async def handle_update(self, raw_data: dict[str, Any]) -> None:
        """Handles any incoming server-pushed updates other than new messages.

        Subclasses override this method. The base implementation intentionally
        does nothing.
        """
        del raw_data  # Unused in the base class.

    async def start(self) -> None:
        """Starts the auto-reconnecting client loop in the background."""
        self.is_running = True
        self.listen_task = asyncio.create_task(self._run_with_reconnects())
        logger.info("MAX client is spawned in the background with auto-reconnect.")

    async def stop(self) -> None:
        """Stops the client and closes the websocket."""
        self.is_running = False
        if hasattr(self, "listen_task"):
            self.listen_task.cancel()
        if self.ws is not None:
            await self.ws.close()
            logger.info("MAX client stopped successfully.")

    async def _listen_loop(self) -> None:
        """Reads websocket frames and dispatches responses/updates."""
        if self.ws is None:
            raise ConnectionError("MAX websocket is not connected.")

        while self.is_running:
            raw_frame = await self.ws.recv()
            frame = maxlib.protocol.parse_websocket_frame(raw_frame)
            seq = frame.seq

            if frame.is_response and seq in self.pending_requests:
                future = self.pending_requests.pop(seq)
                if not future.done():
                    future.set_result(frame.payload)
            elif frame.is_error and seq in self.pending_requests:
                future = self.pending_requests.pop(seq)
                if not future.done():
                    future.set_exception(self._protocol_error(frame.raw))
            elif frame.is_new_message:
                await self._ack_new_message(frame.raw)
                await self.handle_message_update(frame.raw)
            elif not frame.is_response and not frame.is_error:
                await self.handle_update(frame.raw)

    async def _run_with_reconnects(self) -> None:
        """Runs connect/auth/listen with reconnects."""
        while self.is_running:
            try:
                await self.connect()
                reader_task = asyncio.create_task(self._listen_loop())
                try:
                    await self.authenticate()
                    logger.info("Client is authenticated and listening.")
                    await reader_task
                except Exception as error:
                    logger.error("Auth/listen error: %s", error)
                    reader_task.cancel()
                    raise
            except (websockets.exceptions.ConnectionClosed, OSError) as error:
                logger.warning("WebSocket connection lost: %s", error)
            except asyncio.CancelledError:
                break
            except Exception as error:
                logger.exception("Unexpected error: %s", error)

            if self.is_running:
                logger.warning("Reconnecting in 3 seconds.")
                self._fail_pending_requests()
                await asyncio.sleep(3)

    def _fail_pending_requests(self) -> None:
        for seq, future in list(self.pending_requests.items()):
            if not future.done():
                future.set_exception(ConnectionAbortedError("Connection was closed."))
            del self.pending_requests[seq]

    @staticmethod
    def _message_dicts_from_response(response: dict[str, Any]) -> list[dict[str, Any]]:
        for key in ("messages", "items", "history"):
            value = response.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
        for key in ("payload", "result", "data"):
            value = response.get(key)
            if isinstance(value, dict):
                found = MaxClient._message_dicts_from_response(value)
                if found:
                    return found
        return []

    async def _ack_new_message(self, raw_data: dict[str, Any]) -> None:
        """Acknowledges a pushed new-message update when it has enough ids."""
        if self.ws is None:
            return

        frame = maxlib.protocol.new_message_ack_frame_from_update(raw_data)
        if frame is None:
            return

        await self.ws.send(json.dumps(frame))

    def _protocol_error(self, raw_data: dict[str, Any]) -> maxlib.errors.MaxProtocolError:
        return maxlib.errors.protocol_error_from_frame(raw_data)
