"""ExtractionService — dispatches text extraction by attachment kind."""

from balerion.core.models.attachment import Attachment, AttachmentKind
from balerion.core.ports.extraction_port import ExtractionPort


class ExtractionService:
    def __init__(self, extraction_port: ExtractionPort) -> None:
        self._port = extraction_port

    def extract(self, attachment: Attachment) -> str | None:
        """Extract text from attachment. Returns None for non-extractable kinds."""
        if attachment.kind == AttachmentKind.PDF:
            return self._port.extract(attachment.data, attachment.mime_type)
        return None
