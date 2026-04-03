"""IngestPort — abstract contract for all message ingestion sources."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from balerion.core.models.incoming_message import IncomingMessage


class IngestPort(ABC):
    @abstractmethod
    async def fetch_new_messages(self) -> AsyncIterator[IncomingMessage]:
        """Yield new, unprocessed messages from the source."""
        ...
