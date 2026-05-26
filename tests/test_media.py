import pathlib
import tempfile
import unittest

import maxlib.media


class MediaHelpersTest(unittest.IsolatedAsyncioTestCase):
    def test_filename_helpers_handle_urls_and_paths(self) -> None:
        self.assertTrue(maxlib.media.is_remote_source("https://example.com/a.jpg"))
        self.assertFalse(maxlib.media.is_remote_source("/tmp/a.jpg"))
        self.assertEqual(
            maxlib.media.filename_from_source("https://example.com/path/photo%201.jpg"),
            "photo 1.jpg",
        )
        self.assertEqual(maxlib.media.filename_from_source("https://example.com/"), "downloaded_file")
        self.assertEqual(maxlib.media.safe_filename("../secret.txt"), "secret.txt")
        self.assertEqual(maxlib.media.safe_filename(""), "downloaded_file")

    async def test_fetch_media_source_reads_local_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = pathlib.Path(temp_dir) / "sample.bin"
            path.write_bytes(b"payload")

            data, filename = await maxlib.media.fetch_media_source(str(path))

        self.assertEqual(data, b"payload")
        self.assertEqual(filename, "sample.bin")

    def test_download_attachment_helpers(self) -> None:
        attaches = [
            {"type": "STICKER", "id": "sticker"},
            {"type": "FILE", "id": "file-id", "filename": "../report.txt"},
        ]

        attachment = maxlib.media.supported_download_attachment(attaches)

        self.assertEqual(attachment["id"], "file-id")
        self.assertEqual(maxlib.media.download_filename_for_attachment(attachment), "report.txt")
        self.assertIsNone(maxlib.media.supported_download_attachment([{"type": "STICKER"}]))
        self.assertEqual(
            maxlib.media.download_filename_for_attachment({"type": "PHOTO", "id": "42"}),
            "downloaded_photo_42",
        )

    def test_download_target_helpers_parse_message_and_validate_attachment(self) -> None:
        message = {
            "attaches": [
                {"type": "STICKER", "id": "sticker"},
                {"type": "VIDEO", "id": "video-id", "token": "video-token"},
            ],
        }

        attachment = maxlib.media.supported_download_attachment_from_message(message)
        target = maxlib.media.download_target_from_message(message)

        self.assertEqual(attachment["id"], "video-id")
        self.assertEqual(target.media_type, "VIDEO")
        self.assertEqual(target.media_id, "video-id")
        self.assertEqual(target.token, "video-token")
        self.assertEqual(target.filename, "downloaded_video_video-id")
        self.assertIsNone(maxlib.media.supported_download_attachment_from_message({"attaches": "bad"}))
        self.assertIsNone(maxlib.media.download_target_from_message({"attaches": []}))
        with self.assertRaises(ValueError):
            maxlib.media.download_target_from_attachment({"type": "STICKER", "id": "sticker"})
        with self.assertRaises(ValueError):
            maxlib.media.download_target_from_attachment({"type": "FILE"})

    def test_download_url_from_response_handles_common_shapes(self) -> None:
        self.assertEqual(
            maxlib.media.download_url_from_response({"url": "https://cdn.example/file"}),
            "https://cdn.example/file",
        )
        self.assertEqual(
            maxlib.media.download_url_from_response(
                {"sources": [{"type": "mp4", "url": "https://cdn.example/video"}]}
            ),
            "https://cdn.example/video",
        )
        self.assertEqual(
            maxlib.media.download_url_from_response(
                {"payload": {"info": [{"downloadUrl": "https://cdn.example/nested"}]}}
            ),
            "https://cdn.example/nested",
        )
        self.assertIsNone(maxlib.media.download_url_from_response({"ok": True}))

    def test_save_download_writes_under_target_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            target = maxlib.media.save_download(
                b"payload",
                "../unsafe.bin",
                directory=pathlib.Path(temp_dir),
            )

            self.assertEqual(target.name, "unsafe.bin")
            self.assertEqual(target.parent, pathlib.Path(temp_dir))
            self.assertEqual(target.read_bytes(), b"payload")

    def test_upload_target_from_response_parses_photo(self) -> None:
        target = maxlib.media.upload_target_from_response(
            "PHOTO",
            {"url": "https://upload.example/photo"},
        )

        self.assertEqual(target.media_type, "PHOTO")
        self.assertEqual(target.url, "https://upload.example/photo")
        self.assertIsNone(target.token)
        self.assertIsNone(target.media_id)

    def test_upload_target_from_response_parses_video_and_file(self) -> None:
        video_target = maxlib.media.upload_target_from_response(
            "VIDEO",
            {"info": [{"url": "https://upload.example/video", "videoId": "v1", "token": "vt"}]},
        )
        file_target = maxlib.media.upload_target_from_response(
            "FILE",
            {"info": [{"url": "https://upload.example/file", "fileId": "f1", "token": "ft"}]},
        )

        self.assertEqual(video_target.media_id, "v1")
        self.assertEqual(video_target.token, "vt")
        self.assertEqual(file_target.media_id, "f1")
        self.assertEqual(file_target.token, "ft")

    def test_upload_target_from_response_validates_shape(self) -> None:
        with self.assertRaises(ValueError):
            maxlib.media.upload_target_from_response("PHOTO", {})
        with self.assertRaises(ValueError):
            maxlib.media.upload_target_from_response("FILE", {"info": []})
        with self.assertRaises(ValueError):
            maxlib.media.upload_target_from_response(
                "VIDEO",
                {"info": [{"url": "u", "token": "t"}]},
            )
        with self.assertRaises(ValueError):
            maxlib.media.upload_target_from_response("STICKER", {"info": [{"url": "u", "token": "t"}]})

    def test_upload_headers_quote_filename_and_range(self) -> None:
        self.assertEqual(
            maxlib.media.upload_headers("hello world.txt", "text/plain", 11),
            {
                "Content-Type": "text/plain",
                "Content-Disposition": "attachment; filename=hello%20world.txt",
                "Content-Range": "0-10/11",
            },
        )

    def test_attachment_from_upload_result_builds_descriptors(self) -> None:
        photo = maxlib.media.UploadTarget("PHOTO", "https://upload.example/photo")
        video = maxlib.media.UploadTarget("VIDEO", "https://upload.example/video", token="vt", media_id="v1")
        audio = maxlib.media.UploadTarget("AUDIO", "https://upload.example/audio", token="at", media_id="a1")
        file = maxlib.media.UploadTarget("FILE", "https://upload.example/file", token="ft", media_id="f1")

        self.assertEqual(
            maxlib.media.attachment_from_upload_result(
                photo,
                upload_data={"photos": [{"id": "p1", "token": "pt"}]},
            ),
            {"type": "PHOTO", "token": "pt", "id": "p1"},
        )
        self.assertEqual(
            maxlib.media.attachment_from_upload_result(video),
            {"type": "VIDEO", "token": "vt", "id": "v1"},
        )
        self.assertEqual(
            maxlib.media.attachment_from_upload_result(audio),
            {"type": "AUDIO", "token": "at", "id": "a1"},
        )
        self.assertEqual(
            maxlib.media.attachment_from_upload_result(file, filename="report.txt", size=12),
            {"type": "FILE", "filename": "report.txt", "size": 12, "token": "ft", "id": "f1"},
        )

    def test_attachment_from_upload_result_validates_required_data(self) -> None:
        with self.assertRaises(ValueError):
            maxlib.media.attachment_from_upload_result(
                maxlib.media.UploadTarget("PHOTO", "https://upload.example/photo"),
            )
        with self.assertRaises(ValueError):
            maxlib.media.attachment_from_upload_result(
                maxlib.media.UploadTarget("FILE", "https://upload.example/file"),
            )


if __name__ == "__main__":
    unittest.main()
