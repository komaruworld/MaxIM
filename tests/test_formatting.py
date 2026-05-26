"""Unit tests for MAX message formatting and element rendering."""

import unittest

import maxlib.formatting


class FormattingHelpersTest(unittest.TestCase):
    def test_format_bytes(self) -> None:
        self.assertEqual(maxlib.formatting.format_bytes(0), "0 B")
        self.assertEqual(maxlib.formatting.format_bytes(100), "100 B")
        self.assertEqual(maxlib.formatting.format_bytes(1024), "1.0 KB")
        self.assertEqual(maxlib.formatting.format_bytes(1024 * 1024), "1.0 MB")
        self.assertEqual(maxlib.formatting.format_bytes(1536 * 1024 * 1024), "1.5 GB")
        self.assertEqual(maxlib.formatting.format_bytes("invalid"), "0 B")
        self.assertEqual(maxlib.formatting.format_bytes(None), "0 B")

    def test_format_uptime(self) -> None:
        self.assertEqual(maxlib.formatting.format_uptime(0), "0:00:00")
        self.assertEqual(maxlib.formatting.format_uptime(59), "0:00:59")
        self.assertEqual(maxlib.formatting.format_uptime(3661), "1:01:01")
        self.assertEqual(maxlib.formatting.format_uptime(86400 + 3600 + 120 + 5), "25:02:05")

    def test_format_ping(self) -> None:
        self.assertEqual(maxlib.formatting.format_ping(0.0005), "500.000 μs")
        self.assertEqual(maxlib.formatting.format_ping(0.05), "50.000 ms")
        self.assertEqual(maxlib.formatting.format_ping(1.2345), "1234.500 ms")

    def test_escape_html(self) -> None:
        self.assertEqual(maxlib.formatting.escape_html("Hello & World <tag>"), "Hello &amp; World &lt;tag&gt;")
        self.assertEqual(maxlib.formatting.escape_html(123), "123")

    def test_render_message_text_strips_styling_markers(self) -> None:
        self.assertEqual(maxlib.formatting.render_message_text("**Bold** and __Underline__"), "Bold and Underline")

    def test_render_message_content_parses_html_styling_tags(self) -> None:
        text, elements = maxlib.formatting.render_message_content("<b>bold</b> and <u>underline</u> and <i>italic</i>")
        self.assertEqual(text, "bold and underline and italic")
        self.assertEqual(
            elements,
            [
                {"type": "STRONG", "length": 4},
                {"type": "UNDERLINE", "from": 9, "length": 9},
                {"type": "EMPHASIS", "from": 23, "length": 6},
            ]
        )

    def test_render_message_content_parses_markdown_markers(self) -> None:
        text, elements = maxlib.formatting.render_message_content("**strong text** __underline text__")
        self.assertEqual(text, "strong text underline text")
        self.assertEqual(
            elements,
            [
                {"type": "STRONG", "length": 11},
                {"type": "UNDERLINE", "from": 12, "length": 14},
            ]
        )

    def test_render_message_content_converts_br_to_newlines(self) -> None:
        text, _ = maxlib.formatting.render_message_content("Line1<br>Line2<br/>Line3")
        self.assertEqual(text, "Line1\nLine2\nLine3")

    def test_render_message_content_ignores_unsupported_tags(self) -> None:
        text, elements = maxlib.formatting.render_message_content("<code>code</code> and <strike>strike</strike>")
        self.assertEqual(text, "code and strike")
        self.assertEqual(elements, [])

    def test_render_message_content_handles_block_quotes(self) -> None:
        text, elements = maxlib.formatting.render_message_content("> This is a quote\n> of multiple lines")
        self.assertEqual(text, "This is a quote\nof multiple lines")
        self.assertEqual(
            elements,
            [
                {"type": "QUOTE", "length": 33}
            ]
        )

    def test_render_message_content_calculates_utf16_lengths_correctly_with_emojis(self) -> None:
        # 🚀 is a surrogate pair (U+1F680), which has length 1 in Python unicode strings but length 2 in UTF-16
        text, elements = maxlib.formatting.render_message_content("**🚀 Rocket**")
        self.assertEqual(text, "🚀 Rocket")
        # 🚀 (2 UTF-16 units) + space (1) + Rocket (6) = 9 total length
        self.assertEqual(
            elements,
            [
                {"type": "STRONG", "length": 9}
            ]
        )


if __name__ == "__main__":
    unittest.main()
