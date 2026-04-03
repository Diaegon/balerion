"""Settings — all configuration from environment variables via Pydantic Settings."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Telegram
    telegram_bot_token: str = ""
    telegram_owner_chat_id: str = ""

    # IMAP
    imap_host: str = ""
    imap_user: str = ""
    imap_password: str = ""
    imap_port: int = 993
    imap_poll_interval_seconds: int = 300
    imap_folder: str = "INBOX"

    # Database
    database_url: str = "sqlite:///data/balerion.db"

    # Domain plugin (module:ClassName)
    balerion_domain: str = "balerion.domains.solar.plugin:SolarDomainPlugin"

    # Logging
    log_level: str = "INFO"
    log_format: str = "text"  # "text" or "json"
