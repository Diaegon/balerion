"""Shared fixtures for balerion tests."""

import email as email_lib
import email.mime.multipart
import email.mime.base
import email.mime.text
from email.encoders import encode_base64
from typing import Any

import pytest

from balerion.core.models.attachment import Attachment, AttachmentKind
from balerion.core.models.incoming_message import IncomingMessage
from balerion.core.ports.extraction_port import ExtractionPort
from balerion.core.ports.notification_port import NotificationPort
from balerion.core.ports.storage_port import StoragePort


# ---------------------------------------------------------------------------
# Fake Adapters (reusable across all test modules)
# ---------------------------------------------------------------------------


class FakeNotificationPort(NotificationPort):
    def __init__(self) -> None:
        self.texts: list[tuple[str, str]] = []
        self.photos: list[tuple[str, bytes, str]] = []
        self.documents: list[tuple[str, bytes, str, str]] = []

    async def send_text(self, chat_id: str, text: str) -> None:
        self.texts.append((chat_id, text))

    async def send_photo(self, chat_id: str, data: bytes, caption: str = "") -> None:
        self.photos.append((chat_id, data, caption))

    async def send_document(self, chat_id: str, data: bytes, filename: str, caption: str = "") -> None:
        self.documents.append((chat_id, data, filename, caption))


class FakeStoragePort(StoragePort):
    def __init__(self) -> None:
        self.records: dict[str, dict[str, Any]] = {}
        self._counter = 0

    async def save(self, record: dict[str, Any]) -> str:
        self._counter += 1
        record_id = str(self._counter)
        self.records[record_id] = {"id": record_id, **record}
        return record_id

    async def get_by_id(self, record_id: str) -> dict[str, Any] | None:
        return self.records.get(record_id)

    async def list_by_state(self, state: str) -> list[dict[str, Any]]:
        return [r for r in self.records.values() if r.get("state") == state]

    async def update_state(self, record_id: str, state: str) -> None:
        if record_id in self.records:
            self.records[record_id]["state"] = state


class FakeExtractionPort(ExtractionPort):
    def __init__(self, result: str | None = "extracted text") -> None:
        self.calls: list[tuple[bytes, str]] = []
        self._result = result

    def extract(self, data: bytes, mime_type: str) -> str | None:
        self.calls.append((data, mime_type))
        return self._result


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def fake_notification() -> FakeNotificationPort:
    return FakeNotificationPort()


@pytest.fixture
def fake_storage() -> FakeStoragePort:
    return FakeStoragePort()


@pytest.fixture
def fake_extraction() -> FakeExtractionPort:
    return FakeExtractionPort()


# ---------------------------------------------------------------------------
# RFC822 email builder helper
# ---------------------------------------------------------------------------


def build_raw_email(
    subject: str = "Test Subject",
    from_addr: str = "sender@example.com",
    body_text: str = "Email body",
    attachments: list[tuple[str, str, bytes]] | None = None,
) -> bytes:
    """Build a raw RFC822 email with optional attachments.

    attachments: list of (filename, mime_type, data)
    """
    msg = email.mime.multipart.MIMEMultipart()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = "owner@example.com"
    msg["Message-ID"] = "<test-uid@example.com>"
    msg.attach(email.mime.text.MIMEText(body_text, "plain"))

    for filename, mime_type, data in (attachments or []):
        maintype, subtype = mime_type.split("/", 1)
        part = email.mime.base.MIMEBase(maintype, subtype)
        part.set_payload(data)
        encode_base64(part)
        part.add_header("Content-Disposition", "attachment", filename=filename)
        msg.attach(part)

    return msg.as_bytes()
