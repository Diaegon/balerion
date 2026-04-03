"""
[phase-10] red: Agent main loop integration — full pipeline with fake adapters.
"""

import pytest
from collections.abc import AsyncIterator

from balerion.core.agent import Agent
from balerion.core.models.attachment import Attachment
from balerion.core.models.incoming_message import IncomingMessage
from balerion.core.ports.ingest_port import IngestPort
from tests.conftest import FakeNotificationPort, FakeStoragePort, FakeExtractionPort


# ---------------------------------------------------------------------------
# Fake IngestPort
# ---------------------------------------------------------------------------


class FakeIngestPort(IngestPort):
    def __init__(self, messages: list[IncomingMessage]) -> None:
        self._messages = messages

    async def fetch_new_messages(self) -> AsyncIterator[IncomingMessage]:
        for msg in self._messages:
            yield msg


class ErrorOnSecondIngestPort(IngestPort):
    """Yields one good message, raises on the second, yields a third."""
    def __init__(self) -> None:
        self._calls = 0

    async def fetch_new_messages(self) -> AsyncIterator[IncomingMessage]:
        self._calls += 1
        if self._calls == 1:
            yield IncomingMessage(uid="good-1", subject="Solar project", sender_email="a@b.com", body_text="body")
        elif self._calls == 2:
            raise RuntimeError("IMAP connection lost")
        else:
            yield IncomingMessage(uid="good-3", subject="Another solar", sender_email="b@c.com", body_text="body2")


def _solar_filter(msg: IncomingMessage) -> bool:
    return "solar" in msg.subject.lower() or "solar" in msg.body_text.lower()


def _reject_all(msg: IncomingMessage) -> bool:
    return False


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestAgentProcessesEmails:
    @pytest.mark.asyncio
    async def test_matching_email_is_stored(self):
        storage = FakeStoragePort()
        ingest = FakeIngestPort([
            IncomingMessage(uid="1", subject="Solar system quote", sender_email="a@b.com", body_text="10kWp"),
        ])
        agent = Agent(
            ingest_port=ingest,
            notification_port=FakeNotificationPort(),
            storage_port=storage,
            extraction_port=FakeExtractionPort(),
            message_filter=_solar_filter,
            owner_chat_id="owner-123",
        )
        await agent.run_once()
        assert len(storage.records) == 1

    @pytest.mark.asyncio
    async def test_matching_email_triggers_notification(self):
        notification = FakeNotificationPort()
        ingest = FakeIngestPort([
            IncomingMessage(uid="1", subject="Solar project", sender_email="a@b.com", body_text="body"),
        ])
        agent = Agent(
            ingest_port=ingest,
            notification_port=notification,
            storage_port=FakeStoragePort(),
            extraction_port=FakeExtractionPort(),
            message_filter=_solar_filter,
            owner_chat_id="owner-123",
        )
        await agent.run_once()
        assert len(notification.texts) >= 1

    @pytest.mark.asyncio
    async def test_non_matching_email_is_not_stored(self):
        storage = FakeStoragePort()
        ingest = FakeIngestPort([
            IncomingMessage(uid="1", subject="Weekly newsletter", sender_email="a@b.com", body_text="news"),
        ])
        agent = Agent(
            ingest_port=ingest,
            notification_port=FakeNotificationPort(),
            storage_port=storage,
            extraction_port=FakeExtractionPort(),
            message_filter=_solar_filter,
            owner_chat_id="owner-123",
        )
        await agent.run_once()
        assert len(storage.records) == 0

    @pytest.mark.asyncio
    async def test_non_matching_email_sends_no_notification(self):
        notification = FakeNotificationPort()
        ingest = FakeIngestPort([
            IncomingMessage(uid="1", subject="Spam email", sender_email="a@b.com", body_text="buy now"),
        ])
        agent = Agent(
            ingest_port=ingest,
            notification_port=notification,
            storage_port=FakeStoragePort(),
            extraction_port=FakeExtractionPort(),
            message_filter=_reject_all,
            owner_chat_id="owner-123",
        )
        await agent.run_once()
        assert len(notification.texts) == 0

    @pytest.mark.asyncio
    async def test_multiple_matching_emails_all_stored(self):
        storage = FakeStoragePort()
        ingest = FakeIngestPort([
            IncomingMessage(uid="1", subject="Solar quote 1", sender_email="a@b.com", body_text="body"),
            IncomingMessage(uid="2", subject="Solar quote 2", sender_email="b@c.com", body_text="body"),
        ])
        agent = Agent(
            ingest_port=ingest,
            notification_port=FakeNotificationPort(),
            storage_port=storage,
            extraction_port=FakeExtractionPort(),
            message_filter=_solar_filter,
            owner_chat_id="owner-123",
        )
        await agent.run_once()
        assert len(storage.records) == 2

    @pytest.mark.asyncio
    async def test_stored_record_state_is_pending(self):
        storage = FakeStoragePort()
        ingest = FakeIngestPort([
            IncomingMessage(uid="1", subject="Solar energy", sender_email="a@b.com", body_text="body"),
        ])
        agent = Agent(
            ingest_port=ingest,
            notification_port=FakeNotificationPort(),
            storage_port=storage,
            extraction_port=FakeExtractionPort(),
            message_filter=_solar_filter,
            owner_chat_id="owner-123",
        )
        await agent.run_once()
        record = list(storage.records.values())[0]
        assert record["state"] == "PENDING"

    @pytest.mark.asyncio
    async def test_email_with_pdf_attachment_has_extraction_in_meta(self):
        storage = FakeStoragePort()
        pdf = Attachment(filename="spec.pdf", mime_type="application/pdf", data=b"pdf-content")
        ingest = FakeIngestPort([
            IncomingMessage(
                uid="1", subject="Solar project", sender_email="a@b.com",
                body_text="see attached", attachments=[pdf]
            ),
        ])
        agent = Agent(
            ingest_port=ingest,
            notification_port=FakeNotificationPort(),
            storage_port=storage,
            extraction_port=FakeExtractionPort(result="10 kWp"),
            message_filter=_solar_filter,
            owner_chat_id="owner-123",
        )
        await agent.run_once()
        record = list(storage.records.values())[0]
        assert record["attachments_meta"][0]["extracted_text"] == "10 kWp"
