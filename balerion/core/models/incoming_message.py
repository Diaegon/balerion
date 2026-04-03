"""IncomingMessage value object — normalized representation of any inbound message."""

from dataclasses import dataclass, field

from balerion.core.models.attachment import Attachment


@dataclass
class IncomingMessage:
    uid: str
    subject: str
    sender_email: str
    body_text: str
    sender_name: str | None = None
    body_html: str | None = None
    received_at: str | None = None
    attachments: list[Attachment] = field(default_factory=list)
