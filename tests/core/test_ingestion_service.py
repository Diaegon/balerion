"""
[phase-4] red: IngestionService — filter → extract → store pipeline.
"""

import pytest
from balerion.core.models.attachment import Attachment
from balerion.core.models.incoming_message import IncomingMessage
from balerion.core.services.ingestion_service import IngestionService


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------


class FakeStoragePort:
    def __init__(self) -> None:
        self.saved: list[dict] = []
        self._next_id = 1

    async def save(self, record: dict) -> str:
        record = dict(record)
        record["id"] = str(self._next_id)
        self.saved.append(record)
        self._next_id += 1
        return record["id"]

    async def get_by_id(self, record_id: str) -> dict | None:
        return next((r for r in self.saved if r.get("id") == record_id), None)

    async def list_by_state(self, state: str) -> list[dict]:
        return [r for r in self.saved if r.get("state") == state]

    async def update_state(self, record_id: str, state: str) -> None:
        for r in self.saved:
            if r.get("id") == record_id:
                r["state"] = state


class FakeExtractionPort:
    def __init__(self, result: str | None = "extracted") -> None:
        self.calls: list[tuple[bytes, str]] = []
        self._result = result

    def extract(self, data: bytes, mime_type: str) -> str | None:
        self.calls.append((data, mime_type))
        return self._result


def _accepts_all(msg: IncomingMessage) -> bool:
    return True


def _rejects_all(msg: IncomingMessage) -> bool:
    return False


def _make_message(uid: str = "uid1", subject: str = "Test", attachments: list | None = None) -> IncomingMessage:
    return IncomingMessage(
        uid=uid,
        subject=subject,
        sender_email="a@b.com",
        body_text="body",
        attachments=attachments or [],
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestIngestionServiceFilter:
    @pytest.mark.asyncio
    async def test_message_passing_filter_is_stored(self):
        storage = FakeStoragePort()
        svc = IngestionService(
            storage_port=storage,
            extraction_port=FakeExtractionPort(),
            message_filter=_accepts_all,
        )
        await svc.process(_make_message())
        assert len(storage.saved) == 1

    @pytest.mark.asyncio
    async def test_message_failing_filter_is_not_stored(self):
        storage = FakeStoragePort()
        svc = IngestionService(
            storage_port=storage,
            extraction_port=FakeExtractionPort(),
            message_filter=_rejects_all,
        )
        await svc.process(_make_message())
        assert len(storage.saved) == 0

    @pytest.mark.asyncio
    async def test_stored_record_contains_uid(self):
        storage = FakeStoragePort()
        svc = IngestionService(
            storage_port=storage,
            extraction_port=FakeExtractionPort(),
            message_filter=_accepts_all,
        )
        await svc.process(_make_message(uid="msg-42"))
        assert storage.saved[0]["uid"] == "msg-42"

    @pytest.mark.asyncio
    async def test_stored_record_initial_state_is_pending(self):
        storage = FakeStoragePort()
        svc = IngestionService(
            storage_port=storage,
            extraction_port=FakeExtractionPort(),
            message_filter=_accepts_all,
        )
        await svc.process(_make_message())
        assert storage.saved[0]["state"] == "PENDING"


class TestIngestionServiceAttachmentExtraction:
    @pytest.mark.asyncio
    async def test_pdf_attachment_triggers_extraction(self):
        storage = FakeStoragePort()
        extraction = FakeExtractionPort(result="some text")
        pdf = Attachment(filename="spec.pdf", mime_type="application/pdf", data=b"pdf")
        svc = IngestionService(
            storage_port=storage,
            extraction_port=extraction,
            message_filter=_accepts_all,
        )
        await svc.process(_make_message(attachments=[pdf]))
        assert len(extraction.calls) == 1

    @pytest.mark.asyncio
    async def test_image_attachment_does_not_trigger_extraction(self):
        storage = FakeStoragePort()
        extraction = FakeExtractionPort()
        img = Attachment(filename="photo.jpg", mime_type="image/jpeg", data=b"jpg")
        svc = IngestionService(
            storage_port=storage,
            extraction_port=extraction,
            message_filter=_accepts_all,
        )
        await svc.process(_make_message(attachments=[img]))
        assert len(extraction.calls) == 0

    @pytest.mark.asyncio
    async def test_extracted_text_stored_in_record(self):
        storage = FakeStoragePort()
        extraction = FakeExtractionPort(result="kWp: 10")
        pdf = Attachment(filename="spec.pdf", mime_type="application/pdf", data=b"pdf")
        svc = IngestionService(
            storage_port=storage,
            extraction_port=extraction,
            message_filter=_accepts_all,
        )
        await svc.process(_make_message(attachments=[pdf]))
        record = storage.saved[0]
        assert record["attachments_meta"][0]["extracted_text"] == "kWp: 10"

    @pytest.mark.asyncio
    async def test_attachment_meta_stored_for_all_kinds(self):
        storage = FakeStoragePort()
        pdf = Attachment(filename="spec.pdf", mime_type="application/pdf", data=b"pdf")
        img = Attachment(filename="photo.jpg", mime_type="image/jpeg", data=b"jpg")
        svc = IngestionService(
            storage_port=storage,
            extraction_port=FakeExtractionPort(),
            message_filter=_accepts_all,
        )
        await svc.process(_make_message(attachments=[pdf, img]))
        meta = storage.saved[0]["attachments_meta"]
        assert len(meta) == 2
        assert meta[0]["filename"] == "spec.pdf"
        assert meta[0]["kind"] == "PDF"
        assert meta[1]["filename"] == "photo.jpg"
        assert meta[1]["kind"] == "IMAGE"

    @pytest.mark.asyncio
    async def test_attachments_raw_data_not_stored_in_record(self):
        """Raw bytes stay in memory only; DB record must not contain them."""
        storage = FakeStoragePort()
        pdf = Attachment(filename="spec.pdf", mime_type="application/pdf", data=b"heavy-bytes")
        svc = IngestionService(
            storage_port=storage,
            extraction_port=FakeExtractionPort(),
            message_filter=_accepts_all,
        )
        await svc.process(_make_message(attachments=[pdf]))
        record = storage.saved[0]
        assert "data" not in record["attachments_meta"][0]
