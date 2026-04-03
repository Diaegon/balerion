"""Balerion entrypoint — wires the domain plugin, adapters, and runs the agent loop."""

import asyncio
import importlib
import logging
import sys

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram import Bot

from balerion.adapters.imap_adapter import IMAPIngestAdapter
from balerion.adapters.pdfplumber_extraction import PdfplumberExtractionAdapter
from balerion.adapters.sqlite_storage import SQLiteStorageAdapter
from balerion.adapters.telegram_adapter import TelegramNotificationAdapter
from balerion.core.agent import Agent
from balerion.core.ports.domain_plugin import DomainPlugin
from balerion.core.settings import Settings


def _setup_logging(settings: Settings) -> None:
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    if settings.log_format == "json":
        import structlog
        structlog.configure(wrapper_class=structlog.make_filtering_bound_logger(level))
    else:
        logging.basicConfig(
            stream=sys.stdout,
            level=level,
            format="%(asctime)s %(levelname)s %(name)s — %(message)s",
        )


def _load_domain_plugin(spec: str) -> DomainPlugin:
    """Load a DomainPlugin from a 'module:ClassName' string."""
    module_path, _, class_name = spec.partition(":")
    module = importlib.import_module(module_path)
    cls = getattr(module, class_name)
    return cls()


async def _run(settings: Settings) -> None:
    _setup_logging(settings)
    logger = logging.getLogger("balerion.main")

    domain_plugin = _load_domain_plugin(settings.balerion_domain)
    logger.info("Loaded domain plugin: %s", domain_plugin.name)

    # Storage
    db_path = settings.database_url.replace("sqlite:///", "")
    storage = SQLiteStorageAdapter(db_url=db_path)
    await storage.initialize()

    # Adapters
    bot = Bot(token=settings.telegram_bot_token)
    notification = TelegramNotificationAdapter(bot=bot, owner_chat_id=settings.telegram_owner_chat_id)
    ingest = IMAPIngestAdapter(
        host=settings.imap_host,
        user=settings.imap_user,
        password=settings.imap_password,
        port=settings.imap_port,
        folder=settings.imap_folder,
    )
    extraction = PdfplumberExtractionAdapter()

    agent = Agent(
        ingest_port=ingest,
        notification_port=notification,
        storage_port=storage,
        extraction_port=extraction,
        message_filter=domain_plugin.message_filter,
        owner_chat_id=settings.telegram_owner_chat_id,
    )

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        agent.run_once,
        trigger="interval",
        seconds=settings.imap_poll_interval_seconds,
        id="poll_imap",
    )
    scheduler.start()
    logger.info(
        "Balerion started. Polling every %ds. Domain: %s",
        settings.imap_poll_interval_seconds,
        domain_plugin.name,
    )

    # Run first poll immediately, then let the scheduler take over
    await agent.run_once()

    try:
        await asyncio.Event().wait()  # run forever until interrupted
    finally:
        scheduler.shutdown()
        await storage.close()


def main() -> None:
    settings = Settings()
    asyncio.run(_run(settings))


if __name__ == "__main__":
    main()
