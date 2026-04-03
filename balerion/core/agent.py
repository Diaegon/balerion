"""Agent — the main loop that ties ingest, filter, extract, store, and notify together."""

import logging
from collections.abc import Callable
from dataclasses import dataclass

from balerion.core.models.incoming_message import IncomingMessage
from balerion.core.ports.extraction_port import ExtractionPort
from balerion.core.ports.ingest_port import IngestPort
from balerion.core.ports.notification_port import NotificationPort
from balerion.core.ports.storage_port import StoragePort
from balerion.core.services.ingestion_service import IngestionService

logger = logging.getLogger(__name__)


@dataclass
class Agent:
    ingest_port: IngestPort
    notification_port: NotificationPort
    storage_port: StoragePort
    extraction_port: ExtractionPort
    message_filter: Callable[[IncomingMessage], bool]
    owner_chat_id: str

    async def run_once(self) -> None:
        """Fetch all new messages, process each one, notify the owner of matches."""
        service = IngestionService(
            storage_port=self.storage_port,
            extraction_port=self.extraction_port,
            message_filter=self.message_filter,
        )
        async for msg in self.ingest_port.fetch_new_messages():
            try:
                record_id = await service.process(msg)
                if record_id is not None:
                    await self._notify_new_message(msg, record_id)
            except Exception:
                logger.exception("Error processing message uid=%s — skipping", msg.uid)

    async def _notify_new_message(self, msg: IncomingMessage, record_id: str) -> None:
        sender = msg.sender_name or msg.sender_email
        text = (
            f"*New message received* (id: `{record_id}`)\n"
            f"*From:* {sender}\n"
            f"*Subject:* {msg.subject}\n\n"
            f"Reply /review\\_now or /review\\_later"
        )
        await self.notification_port.send_text(self.owner_chat_id, text)
