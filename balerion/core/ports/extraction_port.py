"""ExtractionPort — abstract contract for text extraction from file bytes."""

from abc import ABC, abstractmethod


class ExtractionPort(ABC):
    @abstractmethod
    def extract(self, data: bytes, mime_type: str) -> str | None:
        """Extract plain text from binary file data. Returns None if extraction fails."""
        ...
