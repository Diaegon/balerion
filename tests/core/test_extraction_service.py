"""
[phase-3] red: ExtractionService — dispatches to ExtractionPort by kind,
returns None for IMAGE and DOCUMENT without calling the port.
"""

import pytest
from balerion.core.models.attachment import Attachment, AttachmentKind
from balerion.core.services.extraction_service import ExtractionService


class FakeExtractionPort:
    """Stub ExtractionPort that records calls and returns a fixed result."""

    def __init__(self, result: str | None = "extracted text") -> None:
        self.calls: list[tuple[bytes, str]] = []
        self._result = result

    def extract(self, data: bytes, mime_type: str) -> str | None:
        self.calls.append((data, mime_type))
        return self._result


@pytest.fixture
def port() -> FakeExtractionPort:
    return FakeExtractionPort()


@pytest.fixture
def service(port: FakeExtractionPort) -> ExtractionService:
    return ExtractionService(extraction_port=port)


class TestExtractionServiceWithPDF:
    def test_pdf_attachment_delegates_to_port(self, service: ExtractionService, port: FakeExtractionPort):
        att = Attachment(filename="spec.pdf", mime_type="application/pdf", data=b"pdf-bytes")
        result = service.extract(att)
        assert len(port.calls) == 1
        assert port.calls[0] == (b"pdf-bytes", "application/pdf")

    def test_pdf_returns_port_result(self, service: ExtractionService):
        att = Attachment(filename="spec.pdf", mime_type="application/pdf", data=b"pdf")
        assert service.extract(att) == "extracted text"

    def test_pdf_with_empty_data_still_calls_port(self, service: ExtractionService, port: FakeExtractionPort):
        att = Attachment(filename="empty.pdf", mime_type="application/pdf")
        service.extract(att)
        assert len(port.calls) == 1

    def test_pdf_returns_none_when_port_returns_none(self, port: FakeExtractionPort):
        port._result = None
        svc = ExtractionService(extraction_port=port)
        att = Attachment(filename="broken.pdf", mime_type="application/pdf", data=b"bad")
        assert svc.extract(att) is None


class TestExtractionServiceWithImage:
    def test_image_returns_none(self, service: ExtractionService):
        att = Attachment(filename="photo.jpg", mime_type="image/jpeg", data=b"jpg")
        assert service.extract(att) is None

    def test_image_never_calls_port(self, service: ExtractionService, port: FakeExtractionPort):
        att = Attachment(filename="diagram.png", mime_type="image/png", data=b"png")
        service.extract(att)
        assert len(port.calls) == 0

    def test_any_image_subtype_skipped(self, service: ExtractionService, port: FakeExtractionPort):
        for mime in ("image/jpeg", "image/png", "image/gif", "image/webp"):
            att = Attachment(filename="f", mime_type=mime, data=b"x")
            service.extract(att)
        assert len(port.calls) == 0


class TestExtractionServiceWithDocument:
    def test_document_returns_none(self, service: ExtractionService):
        att = Attachment(filename="archive.zip", mime_type="application/zip", data=b"zip")
        assert service.extract(att) is None

    def test_document_never_calls_port(self, service: ExtractionService, port: FakeExtractionPort):
        att = Attachment(filename="sheet.xlsx", mime_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", data=b"x")
        service.extract(att)
        assert len(port.calls) == 0
