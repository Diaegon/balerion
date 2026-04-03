"""IngestionService — filter → extract → store pipeline."""

from collections.abc import Callable
from typing import Any

from balerion.core.models.attachment import AttachmentKind
from balerion.core.models.incoming_message import IncomingMessage
from balerion.core.ports.extraction_port import ExtractionPort
from balerion.core.ports.storage_port import StoragePort
from balerion.core.services.extraction_service import ExtractionService


class IngestionService:
    def __init__(
        self,
        storage_port: StoragePort,
        extraction_port: ExtractionPort,
        message_filter: Callable[[IncomingMessage], bool],
    ) -> None:
        self._storage = storage_port
        self._extractor = ExtractionService(extraction_port)
        self._filter = message_filter

    async def process(self, msg: IncomingMessage) -> str | None:
        """Process an incoming message. Returns the stored record ID or None if filtered out."""
        if not self._filter(msg):
            return None

        attachments_meta = self._build_attachments_meta(msg)
        record: dict[str, Any] = {
            "uid": msg.uid,
            "subject": msg.subject,
            "sender_email": msg.sender_email,
            "sender_name": msg.sender_name,
            "body_text": msg.body_text,
            "body_html": msg.body_html,
            "received_at": msg.received_at,
            "state": "PENDING",
            "attachments_meta": attachments_meta,
        }
        return await self._storage.save(record)

    def _build_attachments_meta(self, msg: IncomingMessage) -> list[dict[str, Any]]:
        meta = []
        for att in msg.attachments:
            extracted_text = self._extractor.extract(att)
            meta.append({
                "filename": att.filename,
                "mime_type": att.mime_type,
                "kind": att.kind.name,
                "size_bytes": att.size_bytes,
                "extracted_text": extracted_text,
            })
        return meta
