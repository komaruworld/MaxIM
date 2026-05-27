import unittest

import maxlib.links


class LinkHelpersTest(unittest.TestCase):
    def test_normalize_link_accepts_paths_and_urls(self) -> None:
        self.assertEqual(
            maxlib.links.normalize_link("/140442136"),
            "https://web.max.ru/140442136",
        )
        self.assertEqual(
            maxlib.links.normalize_link("140442136"),
            "https://web.max.ru/140442136",
        )
        self.assertEqual(
            maxlib.links.normalize_link("https://web.max.ru/140442136"),
            "https://web.max.ru/140442136",
        )
        with self.assertRaises(ValueError):
            maxlib.links.normalize_link("")

    def test_parse_link_extracts_chat_and_message_ids(self) -> None:
        parsed = maxlib.links.parse_link("https://web.max.ru/140442136?messageId=116642650903431438")

        self.assertEqual(parsed.raw, "https://web.max.ru/140442136?messageId=116642650903431438")
        self.assertEqual(parsed.normalized, "https://web.max.ru/140442136?messageId=116642650903431438")
        self.assertEqual(parsed.path_parts, ("140442136",))
        self.assertEqual(parsed.chat_id, "140442136")
        self.assertEqual(parsed.message_id, "116642650903431438")
        self.assertIsNone(parsed.invite_token)

    def test_parse_link_supports_chat_path_aliases_and_invites(self) -> None:
        self.assertEqual(maxlib.links.chat_id_from_link("/chat/-1779825605730"), "-1779825605730")
        self.assertEqual(maxlib.links.chat_id_from_link("/chats/140442136"), "140442136")
        self.assertEqual(maxlib.links.invite_token_from_link("/join/abcdef"), "abcdef")
        self.assertEqual(maxlib.links.invite_token_from_link("/invite/token"), "token")
        self.assertEqual(maxlib.links.invite_token_from_link("/bot?start=payload"), "payload")

    def test_is_max_web_link_checks_known_hosts(self) -> None:
        self.assertTrue(maxlib.links.is_max_web_link("https://web.max.ru/140442136"))
        self.assertTrue(maxlib.links.is_max_web_link("https://max.ru/join/token"))
        self.assertTrue(maxlib.links.is_max_web_link("/140442136"))
        self.assertFalse(maxlib.links.is_max_web_link("https://example.com/140442136"))
        self.assertFalse(maxlib.links.is_max_web_link(""))

    def test_link_payload_from_resolve_response_unwraps_common_shapes(self) -> None:
        self.assertEqual(
            maxlib.links.link_payload_from_resolve_response({"payload": {"chatId": "chat"}}),
            {"chatId": "chat"},
        )
        self.assertEqual(
            maxlib.links.link_payload_from_resolve_response({"result": {"chatId": "chat"}}),
            {"chatId": "chat"},
        )
        self.assertEqual(
            maxlib.links.link_payload_from_resolve_response({"chatId": "chat"}),
            {"chatId": "chat"},
        )

    def test_contact_id_from_dialog_link_uses_viewer_xor_chat_id(self) -> None:
        self.assertEqual(
            maxlib.links.contact_id_from_dialog_link("https://web.max.ru/140442136", 67598148),
            "207195484",
        )
        self.assertIsNone(maxlib.links.contact_id_from_dialog_link("https://web.max.ru/join/abc", 67598148))


if __name__ == "__main__":
    unittest.main()
