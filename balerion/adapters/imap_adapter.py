"""IMAPIngestAdapter — polls an IMAP mailbox and yields IncomingMessage objects."""

import email as email_lib
import email.header
import email.message
from dataclasses import dataclass, field
from typing import AsyncIterator

from imap_tools import MailBox, AND

from balerion.core.models.attachment import Attachment
from balerion.core.models.incoming_message import IncomingMessage
from balerion.core.ports.ingest_port import IngestPort


def _decode_header(value: str) -> str:
    """Decode RFC2047-encoded header values to plain Unicode."""
    parts = email.header.decode_header(value)
    decoded = []
    for part, charset in parts:
        if isinstance(part, bytes):
            decoded.append(part.decode(charset or "utf-8", errors="replace"))
        else:
            decoded.append(part)
    return "".join(decoded)


def _parse_sender(from_header: str) -> tuple[str | None, str]:
    """Return (display_name, email_address) from a From header."""
    from_header = from_header.strip()
    if "<" in from_header and ">" in from_header:
        name_part, _, addr_part = from_header.partition("<")
        name = name_part.strip().strip('"')
        addr = addr_part.rstrip(">").strip()
        return (name or None, addr)
    return None, from_header


def parse_email_message(uid: str, raw: bytes) -> IncomingMessage:
    """Parse a raw RFC822 email into an IncomingMessage. Pure function, no I/O."""
    msg = email_lib.message_from_bytes(raw)

    subject = _decode_header(msg.get("Subject", ""))
    from_header = _decode_header(msg.get("From", ""))
    sender_name, sender_email = _parse_sender(from_header)

    body_text = ""
    body_html: str | None = None
    attachments: list[Attachment] = []

    for part in msg.walk():
        content_type = part.get_content_type()
        disposition = str(part.get("Content-Disposition", ""))

        if "attachment" in disposition or part.get_filename():
            filename = part.get_filename() or "unnamed"
            data = part.get_payload(decode=True) or b""
            attachments.append(Attachment(filename=filename, mime_type=content_type, data=data))
        elif content_type == "text/plain" and not body_text:
            payload = part.get_payload(decode=True)
            if payload:
                body_text = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
        elif content_type == "text/html" and body_html is None:
            payload = part.get_payload(decode=True)
            if payload:
                body_html = payload.decode(part.get_content_charset() or "utf-8", errors="replace")

    return IncomingMessage(
        uid=uid,
        subject=subject,
        sender_email=sender_email,
        sender_name=sender_name,
        body_text=body_text,
        body_html=body_html,
        received_at=msg.get("Date"),
        attachments=attachments,
    )


@dataclass
class IMAPIngestAdapter(IngestPort):
    host: str
    user: str
    password: str
    port: int = 993
    folder: str = "INBOX"

    async def fetch_new_messages(self) -> AsyncIterator[IncomingMessage]:
        """Connect to IMAP, yield unseen messages, mark them as seen."""
        with MailBox(self.host, self.port).login(self.user, self.password) as mailbox:
            for imap_msg in mailbox.fetch(AND(seen=False), mark_seen=True):
                raw = imap_msg.obj.as_bytes()  # type: ignore[attr-defined]
                uid = str(imap_msg.uid)
                yield parse_email_message(uid=uid, raw=raw)
