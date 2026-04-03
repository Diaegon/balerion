"""TelegramNotificationAdapter — sends messages/photos/documents via Telegram Bot API."""

import io
from dataclasses import dataclass

from telegram import Bot

from balerion.core.models.attachment import AttachmentKind
from balerion.core.models.incoming_message import IncomingMessage
from balerion.core.ports.notification_port import NotificationPort


def _format_email_summary(msg: IncomingMessage) -> str:
    sender = f"{msg.sender_name} <{msg.sender_email}>" if msg.sender_name else msg.sender_email
    lines = [
        f"*From:* {sender}",
        f"*Subject:* {msg.subject}",
        "",
        msg.body_text[:3000] + ("..." if len(msg.body_text) > 3000 else ""),
    ]
    return "\n".join(lines)


@dataclass
class TelegramNotificationAdapter(NotificationPort):
    bot: Bot
    owner_chat_id: str

    async def send_text(self, chat_id: str, text: str) -> None:
        await self.bot.send_message(
            chat_id=chat_id,
            text=text[:4096],
            parse_mode="Markdown",
        )

    async def send_photo(self, chat_id: str, data: bytes, caption: str = "") -> None:
        await self.bot.send_photo(
            chat_id=chat_id,
            photo=io.BytesIO(data),
            caption=caption[:1024],
        )

    async def send_document(
        self, chat_id: str, data: bytes, filename: str, caption: str = ""
    ) -> None:
        await self.bot.send_document(
            chat_id=chat_id,
            document=io.BytesIO(data),
            filename=filename,
            caption=caption[:1024],
        )

    async def forward_email(self, chat_id: str, msg: IncomingMessage) -> None:
        """Send the full email content (summary + all attachments) to the owner."""
        await self.send_text(chat_id, _format_email_summary(msg))
        for att in msg.attachments:
            if att.kind == AttachmentKind.IMAGE:
                await self.send_photo(chat_id, att.data, caption=att.filename)
            else:
                await self.send_document(chat_id, att.data, filename=att.filename)
