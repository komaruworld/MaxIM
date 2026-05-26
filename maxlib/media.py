"""Reusable media helpers for MAX files and attachments."""

import dataclasses
import pathlib
import urllib.parse
from typing import Any

import aiohttp

import maxlib.paths
import maxlib.protocol
import maxlib.errors


DEFAULT_DOWNLOAD_DIRNAME = "downloads"
DEFAULT_REMOTE_FILENAME = "downloaded_file"
SUPPORTED_DOWNLOAD_ATTACHMENT_TYPES = frozenset({"FILE", "PHOTO", "VIDEO", "AUDIO"})


@dataclasses.dataclass(frozen=True)
class UploadTarget:
    """Describes a server-provided upload URL and attachment identity."""

    media_type: str
    url: str
    token: str | None = None
    media_id: int | str | None = None


@dataclasses.dataclass(frozen=True)
class DownloadTarget:
    """Describes a downloadable MAX attachment."""

    media_type: str
    media_id: int | str
    filename: str
    token: str | None = None


def is_remote_source(source: str) -> bool:
    """Returns whether a source string points to an HTTP(S) resource."""
    return source.startswith(("http://", "https://"))


def safe_filename(filename: str | None, default: str = DEFAULT_REMOTE_FILENAME) -> str:
    """Returns a basename-only filename safe for repository-local writes."""
    if not filename:
        return default
    name = pathlib.PurePath(str(filename)).name
    return name or default


def filename_from_source(source: str, default: str = DEFAULT_REMOTE_FILENAME) -> str:
    """Derives a filename from a URL or local path source."""
    if is_remote_source(source):
        parsed = urllib.parse.urlparse(source)
        return safe_filename(urllib.parse.unquote(parsed.path), default=default)
    return safe_filename(source, default=default)


async def download_bytes(url: str) -> bytes:
    """Downloads bytes from an HTTP(S) URL."""
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            if response.status != 200:
                raise maxlib.errors.MaxHttpDownloadError(f"HTTP download failed with status {response.status}.")
            return await response.read()


async def fetch_media_source(source: str) -> tuple[bytes, str]:
    """Fetches bytes and filename from either HTTP(S) URL or local filepath."""
    filename = filename_from_source(source)
    if is_remote_source(source):
        return await download_bytes(source), filename

    path = pathlib.Path(source)
    if not path.exists():
        raise FileNotFoundError(f"Local file not found: {source}")
    return path.read_bytes(), filename


def supported_download_attachment(
    attaches: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Returns the first downloadable MAX attachment descriptor."""
    for attach in attaches:
        if attach.get("type") in SUPPORTED_DOWNLOAD_ATTACHMENT_TYPES:
            return attach
    return None


def supported_download_attachment_from_message(message: dict[str, Any]) -> dict[str, Any] | None:
    """Returns the first downloadable attachment descriptor from a message."""
    attaches = message.get("attaches")
    if not isinstance(attaches, list):
        return None
    safe_attaches = []
    for item in attaches:
        if isinstance(item, dict):
            safe_attaches.append(item)
    return supported_download_attachment(safe_attaches)


def download_target_from_attachment(attachment: dict[str, Any]) -> DownloadTarget:
    """Builds a download target from a MAX attachment descriptor."""
    media_type = str(attachment.get("type") or "").upper()
    if media_type not in SUPPORTED_DOWNLOAD_ATTACHMENT_TYPES:
        raise ValueError(f"Unsupported download attachment type: {media_type or 'unknown'}")

    media_id = attachment.get("id")
    if media_id is None:
        raise ValueError("Download attachment is missing id.")

    token = attachment.get("token")
    if token is not None and not isinstance(token, str):
        token = str(token)

    return DownloadTarget(
        media_type=media_type,
        media_id=media_id,
        filename=download_filename_for_attachment(attachment),
        token=token,
    )


def download_target_from_message(message: dict[str, Any]) -> DownloadTarget | None:
    """Returns the first downloadable attachment target from a message object."""
    attachment = supported_download_attachment_from_message(message)
    if attachment is None:
        return None
    return download_target_from_attachment(attachment)


def download_filename_for_attachment(attachment: dict[str, Any]) -> str:
    """Returns a stable local filename for a MAX attachment descriptor."""
    attach_type = str(attachment.get("type") or "media").lower()
    attach_id = attachment.get("id") or "unknown"
    default = f"downloaded_{attach_type}_{attach_id}"
    return safe_filename(attachment.get("filename"), default=default)


def download_url_from_response(response: dict[str, Any]) -> str | None:
    """Extracts a direct media download URL from common MAX response shapes."""
    return _find_url(response)


def save_download(
    data: bytes,
    filename: str,
    directory: pathlib.Path | None = None,
) -> pathlib.Path:
    """Saves downloaded bytes under the project downloads directory by default."""
    target_dir = directory or maxlib.paths.project_path(DEFAULT_DOWNLOAD_DIRNAME)
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / safe_filename(filename)
    target_path.write_bytes(data)
    return target_path


def _find_url(value: Any) -> str | None:
    if isinstance(value, dict):
        for key in ("url", "downloadUrl", "sourceUrl", "src", "href"):
            item = value.get(key)
            if isinstance(item, str) and item:
                return item
        for key in ("sources", "urls", "files", "videos", "audios", "info", "items"):
            found = _find_url(value.get(key))
            if found is not None:
                return found
        for item in value.values():
            found = _find_url(item)
            if found is not None:
                return found
    elif isinstance(value, list):
        for item in value:
            found = _find_url(item)
            if found is not None:
                return found
    return None


def upload_target_from_response(
    media_type: str,
    response: dict[str, Any],
) -> UploadTarget:
    """Extracts an upload target from a MAX upload-url response."""
    media_type_upper = media_type.upper()
    if media_type_upper == maxlib.protocol.ATTACHMENT_TYPE_PHOTO:
        url = response.get("url")
        if not isinstance(url, str) or not url:
            raise ValueError("Photo upload response is missing url.")
        return UploadTarget(media_type=media_type_upper, url=url)

    info_list = response.get("info")
    if not isinstance(info_list, list) or not info_list:
        raise ValueError("Upload response is missing info.")
    info = info_list[0]
    if not isinstance(info, dict):
        raise ValueError("Upload response info item must be an object.")

    url = info.get("url")
    token = info.get("token")
    if not isinstance(url, str) or not url:
        raise ValueError("Upload response info is missing url.")
    if not isinstance(token, str) or not token:
        raise ValueError("Upload response info is missing token.")

    if media_type_upper == maxlib.protocol.ATTACHMENT_TYPE_VIDEO:
        media_id = info.get("videoId")
    elif media_type_upper in {
        maxlib.protocol.ATTACHMENT_TYPE_AUDIO,
        maxlib.protocol.ATTACHMENT_TYPE_FILE,
    }:
        media_id = info.get("fileId")
    else:
        raise ValueError(f"Unsupported media_type: {media_type}")

    if media_id is None:
        raise ValueError("Upload response info is missing media id.")
    return UploadTarget(
        media_type=media_type_upper,
        url=url,
        token=token,
        media_id=media_id,
    )


def upload_headers(filename: str, mime_type: str, size: int) -> dict[str, str]:
    """Builds headers used for binary MAX media uploads."""
    return {
        "Content-Type": mime_type,
        "Content-Disposition": f"attachment; filename={urllib.parse.quote(filename)}",
        "Content-Range": f"0-{size - 1}/{size}",
    }


def attachment_from_upload_result(
    target: UploadTarget,
    *,
    filename: str | None = None,
    size: int | None = None,
    upload_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Builds a MAX attachment descriptor after a successful upload."""
    if target.media_type == maxlib.protocol.ATTACHMENT_TYPE_PHOTO:
        if not isinstance(upload_data, dict):
            raise ValueError("Photo upload result is required.")
        photos = upload_data.get("photos")
        if not isinstance(photos, list) or not photos or not isinstance(photos[0], dict):
            raise ValueError("Photo upload result is missing photos.")
        photo_info = photos[0]
        token = photo_info.get("token")
        photo_id = photo_info.get("id")
        if not isinstance(token, str) or not token or photo_id is None:
            raise ValueError("Photo upload result is missing token or id.")
        return maxlib.protocol.photo_attachment(token, photo_id=photo_id)

    if target.token is None or target.media_id is None:
        raise ValueError("Upload target is missing token or media id.")

    if target.media_type == maxlib.protocol.ATTACHMENT_TYPE_VIDEO:
        return maxlib.protocol.video_attachment(target.token, video_id=target.media_id)
    if target.media_type == maxlib.protocol.ATTACHMENT_TYPE_AUDIO:
        return maxlib.protocol.audio_attachment(target.token, audio_id=target.media_id)
    if target.media_type == maxlib.protocol.ATTACHMENT_TYPE_FILE:
        return maxlib.protocol.file_attachment(
            target.token,
            file_id=target.media_id,
            filename=filename,
            size=size,
        )

    raise ValueError(f"Unsupported media_type: {target.media_type}")
