import unittest

import maxlib.errors
import maxlib.protocol


class ErrorHelpersTest(unittest.TestCase):
    def test_protocol_error_from_frame_parses_error_payload(self) -> None:
        error = maxlib.errors.protocol_error_from_frame(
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

        self.assertEqual(error.seq, 3)
        self.assertEqual(error.opcode, maxlib.protocol.OPCODE_SEND_MESSAGE)
        self.assertEqual(error.code, "chat.not.found")
        self.assertEqual(error.localized_message, "Чат не найден")
        self.assertEqual(str(error), "[0x40 chat.not.found] Chat not found")

    def test_protocol_error_from_frame_tolerates_missing_payload(self) -> None:
        error = maxlib.errors.protocol_error_from_frame({"opcode": "bad"})

        self.assertIsNone(error.seq)
        self.assertEqual(error.opcode, -1)
        self.assertEqual(error.code, "unknown")
        self.assertEqual(str(error), "[0x-1 unknown] Unknown error")


if __name__ == "__main__":
    unittest.main()
