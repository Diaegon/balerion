"""
[phase-11] red: Settings — reads from environment variables, validates required fields.
"""

import pytest
from unittest.mock import patch


class TestSettingsFromEnv:
    def test_settings_reads_telegram_bot_token(self):
        from balerion.core.settings import Settings
        s = Settings(
            telegram_bot_token="test-token",
            telegram_owner_chat_id="12345",
            imap_host="imap.example.com",
            imap_user="user@example.com",
            imap_password="secret",
        )
        assert s.telegram_bot_token == "test-token"

    def test_settings_reads_imap_config(self):
        from balerion.core.settings import Settings
        s = Settings(
            telegram_bot_token="tok",
            telegram_owner_chat_id="123",
            imap_host="imap.gmail.com",
            imap_user="me@gmail.com",
            imap_password="app-pw",
        )
        assert s.imap_host == "imap.gmail.com"
        assert s.imap_user == "me@gmail.com"

    def test_settings_default_imap_port(self):
        from balerion.core.settings import Settings
        s = Settings(
            telegram_bot_token="t",
            telegram_owner_chat_id="1",
            imap_host="h",
            imap_user="u",
            imap_password="p",
        )
        assert s.imap_port == 993

    def test_settings_default_poll_interval(self):
        from balerion.core.settings import Settings
        s = Settings(
            telegram_bot_token="t",
            telegram_owner_chat_id="1",
            imap_host="h",
            imap_user="u",
            imap_password="p",
        )
        assert s.imap_poll_interval_seconds == 300

    def test_settings_default_database_url(self):
        from balerion.core.settings import Settings
        s = Settings(
            telegram_bot_token="t",
            telegram_owner_chat_id="1",
            imap_host="h",
            imap_user="u",
            imap_password="p",
        )
        assert "sqlite" in s.database_url

    def test_settings_default_log_level(self):
        from balerion.core.settings import Settings
        s = Settings(
            telegram_bot_token="t",
            telegram_owner_chat_id="1",
            imap_host="h",
            imap_user="u",
            imap_password="p",
        )
        assert s.log_level == "INFO"

    def test_settings_reads_from_env_vars(self):
        with patch.dict(
            "os.environ",
            {
                "TELEGRAM_BOT_TOKEN": "env-token",
                "TELEGRAM_OWNER_CHAT_ID": "99999",
                "IMAP_HOST": "imap.test.com",
                "IMAP_USER": "env@test.com",
                "IMAP_PASSWORD": "env-pass",
            },
        ):
            # Re-import inside the patched env to get fresh Settings from env
            import importlib
            import balerion.core.settings as settings_module
            importlib.reload(settings_module)
            s = settings_module.Settings()
            assert s.telegram_bot_token == "env-token"
            assert s.imap_host == "imap.test.com"
