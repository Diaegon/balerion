"""NotificationPort — abstract contract for all notification channels."""

from abc import ABC, abstractmethod


class NotificationPort(ABC):
    @abstractmethod
    async def send_text(self, chat_id: str, text: str) -> None:
        """Send a plain text or Markdown message."""
        ...

    @abstractmethod
    async def send_photo(self, chat_id: str, data: bytes, caption: str = "") -> None:
        """Send an image file."""
        ...

    @abstractmethod
    async def send_document(
        self, chat_id: str, data: bytes, filename: str, caption: str = ""
    ) -> None:
        """Send a binary file (PDF, DOCX, etc.)."""
        ...
