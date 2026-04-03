"""Attachment value object with MIME-based kind classification."""

from dataclasses import dataclass, field
from enum import Enum, auto


class AttachmentKind(Enum):
    PDF = auto()
    IMAGE = auto()
    DOCUMENT = auto()


def _classify_mime(mime_type: str) -> AttachmentKind:
    """Derive AttachmentKind from a MIME type string."""
    mime = mime_type.lower()
    if mime == "application/pdf":
        return AttachmentKind.PDF
    if mime.startswith("image/"):
        return AttachmentKind.IMAGE
    return AttachmentKind.DOCUMENT


@dataclass
class Attachment:
    filename: str
    mime_type: str
    data: bytes = field(default=b"")

    def __post_init__(self) -> None:
        self.kind: AttachmentKind = _classify_mime(self.mime_type)

    @property
    def size_bytes(self) -> int:
        return len(self.data)
