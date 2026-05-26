import json
import pathlib
import tempfile
import unittest

import maxlib.session


class SessionTest(unittest.TestCase):
    def test_session_from_mapping_accepts_legacy_shape(self) -> None:
        session = maxlib.session.session_from_mapping(
            {
                "token": "token-value",
                "viewerId": "67598148",
                "deviceId": "device-value",
            }
        )

        self.assertEqual(session.token, "token-value")
        self.assertEqual(session.viewer_id, "67598148")
        self.assertEqual(session.device_id, "device-value")
        self.assertEqual(
            session.to_json_dict(),
            {
                "token": "token-value",
                "viewerId": "67598148",
                "deviceId": "device-value",
            },
        )

    def test_session_from_mapping_accepts_numeric_viewer_id(self) -> None:
        session = maxlib.session.session_from_mapping(
            {
                "token": "token-value",
                "viewerId": 67598148,
                "deviceId": "device-value",
            }
        )

        self.assertEqual(session.viewer_id, "67598148")

    def test_session_from_mapping_rejects_missing_values(self) -> None:
        with self.assertRaises(ValueError):
            maxlib.session.session_from_mapping({"token": "token-value"})

    def test_load_and_save_session_round_trip(self) -> None:
        session = maxlib.session.Session(
            token="token-value",
            viewer_id="67598148",
            device_id="device-value",
        )

        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "session.json"
            maxlib.session.save_session(session, path)
            loaded = maxlib.session.load_session(path)

        self.assertEqual(loaded, session)

    def test_load_session_rejects_bad_json_shape(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / "session.json"
            path.write_text("[]", encoding="utf-8")

            with self.assertRaises(ValueError):
                maxlib.session.load_session(path)

    def test_session_from_local_storage(self) -> None:
        session = maxlib.session.session_from_local_storage(
            {
                "__oneme_auth": json.dumps(
                    {
                        "token": "token-value",
                        "viewerId": "67598148",
                    }
                ),
                "__oneme_device_id": "device-value",
            }
        )

        self.assertEqual(
            session,
            maxlib.session.Session(
                token="token-value",
                viewer_id="67598148",
                device_id="device-value",
            ),
        )

    def test_session_from_local_storage_accepts_numeric_viewer_id(self) -> None:
        session = maxlib.session.session_from_local_storage(
            {
                "__oneme_auth": json.dumps(
                    {
                        "token": "token-value",
                        "viewerId": 67598148,
                    }
                ),
                "__oneme_device_id": "device-value",
            }
        )

        self.assertEqual(session.viewer_id, "67598148")

    def test_session_from_local_storage_rejects_invalid_auth_json(self) -> None:
        with self.assertRaises(ValueError):
            maxlib.session.session_from_local_storage(
                {
                    "__oneme_auth": "not-json",
                    "__oneme_device_id": "device-value",
                }
            )


if __name__ == "__main__":
    unittest.main()
