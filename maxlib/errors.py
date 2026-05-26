"""MAX protocol exception types."""

from typing import Any


class MaxProtocolError(Exception):
    """Raised when MAX returns a protocol error frame."""

    def __init__(
        self,
        opcode: int,
        code: str = "unknown",
        message: str = "Unknown error",
        localized_message: str | None = None,
        seq: int | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.opcode = opcode
        self.code = code
        self.localized_message = localized_message
        self.seq = seq
        self.payload = payload or {}

    def __str__(self) -> str:
        return f"[0x{self.opcode:X} {self.code}] {super().__str__()}"


class MaxRequestTimeoutError(TimeoutError):
    """Raised when a MAX websocket request does not receive a response."""


class MaxHttpUploadError(Exception):
    """Raised when an HTTP media upload fails."""


class MaxHttpDownloadError(Exception):
    """Raised when an HTTP media download fails."""


def protocol_error_from_frame(raw_data: dict[str, Any]) -> MaxProtocolError:
    """Builds a `MaxProtocolError` from a raw MAX error frame."""
    payload = raw_data.get("payload")
    if not isinstance(payload, dict):
        payload = {}

    opcode = raw_data.get("opcode")
    if not isinstance(opcode, int):
        opcode = -1

    seq = raw_data.get("seq")
    if not isinstance(seq, int):
        seq = None

    code = payload.get("error") or payload.get("code") or "unknown"
    message = payload.get("message") or "Unknown error"
    localized_message = payload.get("localizedMessage")
    return MaxProtocolError(
        opcode=opcode,
        code=str(code),
        message=str(message),
        localized_message=str(localized_message) if localized_message else None,
        seq=seq,
        payload=payload,
    )
