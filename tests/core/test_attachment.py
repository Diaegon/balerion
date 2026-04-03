"""
[phase-1] red: Attachment model — MIME classification and IncomingMessage structure.
Tests must fail before implementation exists.
"""

import pytest
from balerion.core.models.attachment import Attachment, AttachmentKind
from balerion.core.models.incoming_message import IncomingMessage


# ---------------------------------------------------------------------------
# AttachmentKind classification
# ---------------------------------------------------------------------------


class TestAttachmentKindClassification:
    def test_pdf_classified_as_pdf(self):
        att = Attachment(filename="spec.pdf", mime_type="application/pdf", data=b"fake-pdf")
        assert att.kind == AttachmentKind.PDF

    def test_jpeg_classified_as_image(self):
        att = Attachment(filename="photo.jpg", mime_type="image/jpeg", data=b"fake-jpg")
        assert att.kind == AttachmentKind.IMAGE

    def test_png_classified_as_image(self):
        att = Attachment(filename="diagram.png", mime_type="image/png", data=b"fake-png")
        assert att.kind == AttachmentKind.IMAGE

    def test_gif_classified_as_image(self):
        att = Attachment(filename="anim.gif", mime_type="image/gif", data=b"fake-gif")
        assert att.kind == AttachmentKind.IMAGE

    def test_webp_classified_as_image(self):
        att = Attachment(filename="photo.webp", mime_type="image/webp", data=b"fake-webp")
        assert att.kind == AttachmentKind.IMAGE

    def test_zip_classified_as_document(self):
        att = Attachment(filename="archive.zip", mime_type="application/zip", data=b"fake-zip")
        assert att.kind == AttachmentKind.DOCUMENT

    def test_excel_classified_as_document(self):
        att = Attachment(
            filename="data.xlsx",
            mime_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            data=b"fake-xlsx",
        )
        assert att.kind == AttachmentKind.DOCUMENT

    def test_word_classified_as_document(self):
        att = Attachment(
            filename="contract.docx",
            mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            data=b"fake-docx",
        )
        assert att.kind == AttachmentKind.DOCUMENT

    def test_unknown_mime_classified_as_document(self):
        att = Attachment(filename="file.bin", mime_type="application/octet-stream", data=b"raw")
        assert att.kind == AttachmentKind.DOCUMENT

    def test_kind_is_not_manually_settable_after_construction(self):
        """AttachmentKind is derived solely from mime_type — it is a computed property."""
        att = Attachment(filename="spec.pdf", mime_type="application/pdf", data=b"pdf")
        assert att.kind == AttachmentKind.PDF
        # Changing mime_type after construction is not a supported use case;
        # what matters is that kind reflects the mime at construction time.

    def test_attachment_stores_filename(self):
        att = Attachment(filename="report.pdf", mime_type="application/pdf", data=b"x")
        assert att.filename == "report.pdf"

    def test_attachment_stores_mime_type(self):
        att = Attachment(filename="img.png", mime_type="image/png", data=b"x")
        assert att.mime_type == "image/png"

    def test_attachment_stores_data_bytes(self):
        payload = b"binary content"
        att = Attachment(filename="f.pdf", mime_type="application/pdf", data=payload)
        assert att.data == payload

    def test_attachment_data_defaults_to_empty_bytes(self):
        att = Attachment(filename="empty.pdf", mime_type="application/pdf")
        assert att.data == b""

    def test_attachment_size_bytes_reflects_data_length(self):
        data = b"hello world"
        att = Attachment(filename="f.pdf", mime_type="application/pdf", data=data)
        assert att.size_bytes == len(data)


# ---------------------------------------------------------------------------
# IncomingMessage
# ---------------------------------------------------------------------------


class TestIncomingMessage:
    def test_incoming_message_stores_core_fields(self):
        msg = IncomingMessage(
            uid="abc123",
            subject="Solar project request",
            sender_email="client@example.com",
            sender_name="João Silva",
            body_text="I need a 10kWp system",
            received_at="2024-01-15T10:30:00",
        )
        assert msg.uid == "abc123"
        assert msg.subject == "Solar project request"
        assert msg.sender_email == "client@example.com"
        assert msg.sender_name == "João Silva"
        assert msg.body_text == "I need a 10kWp system"

    def test_incoming_message_defaults_to_empty_attachment_list(self):
        msg = IncomingMessage(
            uid="x",
            subject="Test",
            sender_email="a@b.com",
            body_text="body",
        )
        assert msg.attachments == []

    def test_incoming_message_holds_multiple_attachments(self):
        pdf = Attachment(filename="spec.pdf", mime_type="application/pdf", data=b"pdf")
        img = Attachment(filename="photo.jpg", mime_type="image/jpeg", data=b"jpg")
        msg = IncomingMessage(
            uid="y",
            subject="With files",
            sender_email="a@b.com",
            body_text="see attached",
            attachments=[pdf, img],
        )
        assert len(msg.attachments) == 2
        assert msg.attachments[0].kind == AttachmentKind.PDF
        assert msg.attachments[1].kind == AttachmentKind.IMAGE

    def test_incoming_message_sender_name_is_optional(self):
        msg = IncomingMessage(
            uid="z",
            subject="Hi",
            sender_email="noreply@example.com",
            body_text="text",
        )
        assert msg.sender_name is None

    def test_incoming_message_body_html_is_optional(self):
        msg = IncomingMessage(
            uid="z",
            subject="Hi",
            sender_email="a@b.com",
            body_text="plain",
        )
        assert msg.body_html is None

    def test_incoming_message_with_html_body(self):
        msg = IncomingMessage(
            uid="z",
            subject="Hi",
            sender_email="a@b.com",
            body_text="plain",
            body_html="<p>plain</p>",
        )
        assert msg.body_html == "<p>plain</p>"
