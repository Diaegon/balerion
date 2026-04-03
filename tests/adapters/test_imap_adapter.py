"""
[phase-6] red: IMAPIngestAdapter — parses RFC822 messages into IncomingMessage,
classifies attachment kinds correctly, handles errors gracefully.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from balerion.core.models.attachment import AttachmentKind
from balerion.adapters.imap_adapter import IMAPIngestAdapter, parse_email_message
from tests.conftest import build_raw_email


# ---------------------------------------------------------------------------
# parse_email_message — pure function, no I/O
# ---------------------------------------------------------------------------


class TestParseEmailMessage:
    def test_parses_subject(self):
        raw = build_raw_email(subject="Solar project 10kWp")
        msg = parse_email_message(uid="1", raw=raw)
        assert msg.subject == "Solar project 10kWp"

    def test_parses_sender_email(self):
        raw = build_raw_email(from_addr="client@example.com")
        msg = parse_email_message(uid="1", raw=raw)
        assert msg.sender_email == "client@example.com"

    def test_parses_sender_name_when_present(self):
        raw = build_raw_email(from_addr="João Silva <joao@example.com>")
        msg = parse_email_message(uid="1", raw=raw)
        assert msg.sender_name == "João Silva"
        assert msg.sender_email == "joao@example.com"

    def test_parses_body_text(self):
        raw = build_raw_email(body_text="I need a solar system")
        msg = parse_email_message(uid="1", raw=raw)
        assert "I need a solar system" in msg.body_text

    def test_uid_is_stored(self):
        raw = build_raw_email()
        msg = parse_email_message(uid="msg-99", raw=raw)
        assert msg.uid == "msg-99"

    def test_no_attachments_yields_empty_list(self):
        raw = build_raw_email()
        msg = parse_email_message(uid="1", raw=raw)
        assert msg.attachments == []

    def test_pdf_attachment_classified_as_pdf(self):
        raw = build_raw_email(
            attachments=[("spec.pdf", "application/pdf", b"fake-pdf-content")]
        )
        msg = parse_email_message(uid="1", raw=raw)
        assert len(msg.attachments) == 1
        assert msg.attachments[0].kind == AttachmentKind.PDF
        assert msg.attachments[0].filename == "spec.pdf"

    def test_jpeg_attachment_classified_as_image(self):
        raw = build_raw_email(
            attachments=[("photo.jpg", "image/jpeg", b"fake-jpg")]
        )
        msg = parse_email_message(uid="1", raw=raw)
        assert msg.attachments[0].kind == AttachmentKind.IMAGE

    def test_png_attachment_classified_as_image(self):
        raw = build_raw_email(
            attachments=[("diagram.png", "image/png", b"fake-png")]
        )
        msg = parse_email_message(uid="1", raw=raw)
        assert msg.attachments[0].kind == AttachmentKind.IMAGE

    def test_zip_attachment_classified_as_document(self):
        raw = build_raw_email(
            attachments=[("data.zip", "application/zip", b"fake-zip")]
        )
        msg = parse_email_message(uid="1", raw=raw)
        assert msg.attachments[0].kind == AttachmentKind.DOCUMENT

    def test_multiple_attachments_parsed(self):
        raw = build_raw_email(
            attachments=[
                ("spec.pdf", "application/pdf", b"pdf"),
                ("photo.jpg", "image/jpeg", b"jpg"),
                ("data.zip", "application/zip", b"zip"),
            ]
        )
        msg = parse_email_message(uid="1", raw=raw)
        assert len(msg.attachments) == 3
        kinds = [a.kind for a in msg.attachments]
        assert AttachmentKind.PDF in kinds
        assert AttachmentKind.IMAGE in kinds
        assert AttachmentKind.DOCUMENT in kinds

    def test_attachment_data_bytes_are_preserved(self):
        payload = b"real-pdf-content"
        raw = build_raw_email(
            attachments=[("doc.pdf", "application/pdf", payload)]
        )
        msg = parse_email_message(uid="1", raw=raw)
        assert msg.attachments[0].data == payload


class TestIMAPIngestAdapterConfig:
    def test_adapter_requires_host_user_password(self):
        """Adapter must raise if required credentials are missing."""
        with pytest.raises(TypeError):
            IMAPIngestAdapter()  # type: ignore[call-arg]

    def test_adapter_accepts_required_config(self):
        adapter = IMAPIngestAdapter(host="imap.example.com", user="u@example.com", password="pw")
        assert adapter is not None
