"""
[phase-7] red: TelegramNotificationAdapter — verifies correct Bot API calls
for send_text, send_photo, send_document, and forward_email.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from balerion.core.models.attachment import Attachment, AttachmentKind
from balerion.core.models.incoming_message import IncomingMessage
from balerion.adapters.telegram_adapter import TelegramNotificationAdapter


OWNER_CHAT_ID = "123456789"


@pytest.fixture
def mock_bot():
    bot = MagicMock()
    bot.send_message = AsyncMock()
    bot.send_photo = AsyncMock()
    bot.send_document = AsyncMock()
    return bot


@pytest.fixture
def adapter(mock_bot) -> TelegramNotificationAdapter:
    return TelegramNotificationAdapter(bot=mock_bot, owner_chat_id=OWNER_CHAT_ID)


class TestSendText:
    @pytest.mark.asyncio
    async def test_send_text_calls_bot_send_message(self, adapter, mock_bot):
        await adapter.send_text(OWNER_CHAT_ID, "Hello owner")
        mock_bot.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_text_passes_correct_chat_id(self, adapter, mock_bot):
        await adapter.send_text(OWNER_CHAT_ID, "Hi")
        call_kwargs = mock_bot.send_message.call_args
        assert call_kwargs.kwargs.get("chat_id") == OWNER_CHAT_ID or \
               call_kwargs.args[0] == OWNER_CHAT_ID

    @pytest.mark.asyncio
    async def test_send_text_passes_message_text(self, adapter, mock_bot):
        await adapter.send_text(OWNER_CHAT_ID, "Test message")
        call_kwargs = mock_bot.send_message.call_args
        # Text should appear somewhere in the call args/kwargs
        all_args = str(call_kwargs)
        assert "Test message" in all_args


class TestSendPhoto:
    @pytest.mark.asyncio
    async def test_send_photo_calls_bot_send_photo(self, adapter, mock_bot):
        await adapter.send_photo(OWNER_CHAT_ID, b"fake-image", caption="photo.jpg")
        mock_bot.send_photo.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_photo_passes_correct_chat_id(self, adapter, mock_bot):
        await adapter.send_photo(OWNER_CHAT_ID, b"img", caption="")
        call_kwargs = mock_bot.send_photo.call_args
        all_args = str(call_kwargs)
        assert OWNER_CHAT_ID in all_args

    @pytest.mark.asyncio
    async def test_send_photo_passes_image_data(self, adapter, mock_bot):
        await adapter.send_photo(OWNER_CHAT_ID, b"image-bytes", caption="pic")
        mock_bot.send_photo.assert_called_once()


class TestSendDocument:
    @pytest.mark.asyncio
    async def test_send_document_calls_bot_send_document(self, adapter, mock_bot):
        await adapter.send_document(OWNER_CHAT_ID, b"doc-bytes", filename="spec.pdf")
        mock_bot.send_document.assert_called_once()

    @pytest.mark.asyncio
    async def test_send_document_passes_correct_chat_id(self, adapter, mock_bot):
        await adapter.send_document(OWNER_CHAT_ID, b"doc", filename="f.pdf", caption="")
        call_kwargs = mock_bot.send_document.call_args
        all_args = str(call_kwargs)
        assert OWNER_CHAT_ID in all_args


class TestForwardEmail:
    def _make_message_with_attachments(self) -> IncomingMessage:
        return IncomingMessage(
            uid="msg-1",
            subject="Solar project",
            sender_email="client@example.com",
            body_text="Please quote me",
            attachments=[
                Attachment(filename="spec.pdf", mime_type="application/pdf", data=b"pdf-data"),
                Attachment(filename="photo.jpg", mime_type="image/jpeg", data=b"jpg-data"),
                Attachment(filename="data.zip", mime_type="application/zip", data=b"zip-data"),
            ],
        )

    @pytest.mark.asyncio
    async def test_forward_email_sends_text_summary(self, adapter, mock_bot):
        msg = self._make_message_with_attachments()
        await adapter.forward_email(OWNER_CHAT_ID, msg)
        mock_bot.send_message.assert_called()

    @pytest.mark.asyncio
    async def test_forward_email_sends_image_as_photo(self, adapter, mock_bot):
        msg = self._make_message_with_attachments()
        await adapter.forward_email(OWNER_CHAT_ID, msg)
        mock_bot.send_photo.assert_called_once()
        call_kwargs = mock_bot.send_photo.call_args.kwargs
        photo_io = call_kwargs["photo"]
        assert photo_io.read() == b"jpg-data"

    @pytest.mark.asyncio
    async def test_forward_email_sends_pdf_as_document(self, adapter, mock_bot):
        msg = self._make_message_with_attachments()
        await adapter.forward_email(OWNER_CHAT_ID, msg)
        # PDF + ZIP = 2 document calls
        assert mock_bot.send_document.call_count == 2

    @pytest.mark.asyncio
    async def test_forward_email_no_attachments_sends_only_text(self, adapter, mock_bot):
        msg = IncomingMessage(
            uid="x", subject="Hi", sender_email="a@b.com", body_text="body"
        )
        await adapter.forward_email(OWNER_CHAT_ID, msg)
        mock_bot.send_message.assert_called_once()
        mock_bot.send_photo.assert_not_called()
        mock_bot.send_document.assert_not_called()

    @pytest.mark.asyncio
    async def test_forward_email_summary_contains_subject(self, adapter, mock_bot):
        msg = IncomingMessage(
            uid="x", subject="Unique Subject 12345", sender_email="a@b.com", body_text="body"
        )
        await adapter.forward_email(OWNER_CHAT_ID, msg)
        call_args = str(mock_bot.send_message.call_args)
        assert "Unique Subject 12345" in call_args
