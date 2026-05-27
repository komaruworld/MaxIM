import maxlib.media
import maxlib.links
from userbot.manager import Module, command


class MediaModule(Module):
    """Module for sending and downloading media (photos, videos, files, audio)."""

    name = "Media"

    @command(name="photo")
    async def photo_cmd(self, event):
        """Sends a photo from a URL or local filepath. Usage: .photo <url_or_filepath>"""
        if not event.is_self:
            return

        args = event.args_raw.strip()
        if not args:
            await event.edit("❌ Usage: .photo <url_or_filepath>")
            return

        await event.edit("⏳ Fetching and uploading photo...")
        try:
            file_bytes, filename = await maxlib.media.fetch_media_source(args)
            await self.client.send_photo(
                chat_id=event.chat_id,
                file_bytes=file_bytes,
                filename=filename,
                mime_type="image/jpeg",
            )
            await event.edit("✅ Photo sent successfully!")
        except Exception as e:
            await event.edit(f"❌ Error sending photo: {e}")

    @command(name="video")
    async def video_cmd(self, event):
        """Sends a video from a URL or local filepath. Usage: .video <url_or_filepath>"""
        if not event.is_self:
            return

        args = event.args_raw.strip()
        if not args:
            await event.edit("❌ Usage: .video <url_or_filepath>")
            return

        await event.edit("⏳ Fetching and uploading video...")
        try:
            file_bytes, filename = await maxlib.media.fetch_media_source(args)
            await self.client.send_video(
                chat_id=event.chat_id,
                file_bytes=file_bytes,
                filename=filename,
                mime_type="video/mp4",
            )
            await event.edit("✅ Video sent successfully!")
        except Exception as e:
            await event.edit(f"❌ Error sending video: {e}")

    @command(name="file")
    async def file_cmd(self, event):
        """Sends a generic file from a URL or local filepath. Usage: .file <url_or_filepath>"""
        if not event.is_self:
            return

        args = event.args_raw.strip()
        if not args:
            await event.edit("❌ Usage: .file <url_or_filepath>")
            return

        await event.edit("⏳ Fetching and uploading file...")
        try:
            file_bytes, filename = await maxlib.media.fetch_media_source(args)
            await self.client.send_file(
                chat_id=event.chat_id,
                file_bytes=file_bytes,
                filename=filename,
                mime_type="application/octet-stream",
            )
            await event.edit("✅ File sent successfully!")
        except Exception as e:
            await event.edit(f"❌ Error sending file: {e}")

    @command(name="audio")
    async def audio_cmd(self, event):
        """Sends an audio from a URL or local filepath. Usage: .audio <url_or_filepath>"""
        if not event.is_self:
            return

        args = event.args_raw.strip()
        if not args:
            await event.edit("❌ Usage: .audio <url_or_filepath>")
            return

        await event.edit("⏳ Fetching and uploading audio...")
        try:
            file_bytes, filename = await maxlib.media.fetch_media_source(args)
            await self.client.send_audio(
                chat_id=event.chat_id,
                file_bytes=file_bytes,
                filename=filename,
                mime_type="audio/mpeg",
            )
            await event.edit("✅ Audio sent successfully!")
        except Exception as e:
            await event.edit(f"❌ Error sending audio: {e}")

    @command(name="contact")
    async def contact_cmd(self, event):
        """Sends a contact card. Usage: .contact <contact_id|web.max.ru/dialog_id>"""
        if not event.is_self:
            return

        target = event.args_raw.strip()
        if not target:
            await event.edit("❌ Usage: .contact <contact_id|web.max.ru/dialog_id>")
            return

        try:
            contact_id = target
            if maxlib.links.is_max_web_link(target):
                resolved = maxlib.links.contact_id_from_dialog_link(target, self.client.viewer_id)
                if resolved is None:
                    await event.edit("❌ URL не похож на личный диалог MAX с числовым chatId.")
                    return
                contact_id = resolved

            await self.client.send_contact(event.chat_id, contact_id)
            await event.edit("✅ Contact sent.")
        except Exception as e:
            await event.edit(f"❌ Error sending contact: {e}")

    @command(name="download")
    async def download_cmd(self, event):
        """Downloads the media from the replied message. Usage: .download"""
        if not event.is_self:
            return

        replied = event.replied_message
        if not replied:
            await event.edit("❌ Please reply to a message containing a media attachment.")
            return

        attachment = maxlib.media.supported_download_attachment_from_message(replied)
        if attachment is None:
            await event.edit("❌ Replying message does not contain a supported media attachment (FILE, PHOTO, VIDEO, AUDIO).")
            return

        download_target = maxlib.media.download_target_from_attachment(attachment)
        await event.edit(f"⏳ Requesting download URL for {download_target.media_type} ({download_target.media_id})...")

        try:
            data, filename = await self.client.download_attachment_content(
                attachment=attachment,
                chat_id=event.chat_id,
                message_id=event.reply_msg_id,
            )
            dest_path = maxlib.media.save_download(data, filename)

            await event.edit(f"✅ Downloaded successfully to {dest_path} ({len(data)} bytes)!")
        except Exception as e:
            await event.edit(f"❌ Error downloading media: {e}")
