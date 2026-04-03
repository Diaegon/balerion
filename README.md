# Balerion

A reusable base framework for building **AI-less automation agents** in Python.

Balerion monitors a communication channel (email, for now), applies domain-specific filtering, extracts structured data, and lets an owner manage everything through a chat interface — no dashboards, no web app, just a bot conversation.

The solar energy domain is the first use case, but the framework is designed so you can plug in any domain without touching the core.

---

## How it works

```
Email arrives
     │
     ▼
IMAP Adapter fetches new messages
     │
     ▼
Domain filter decides: is this relevant?
     │
     ├── No  → discard silently
     │
     └── Yes → extract text from PDFs/attachments
                    │
                    ▼
               Save record to database (state: PENDING)
                    │
                    ▼
               Notify owner on Telegram:
               "New message from X. /review_now or /review_later"
                    │
          ┌─────────┴──────────┐
          │                    │
    /review_now          /review_later
          │                    │
          ▼                    ▼
  Send full email          Stay PENDING
  (body + all              (owner can list
  attachments)             with /pending)
          │
          ▼
  Owner: /create_client or /ignore
          │
          ▼
  Extract structured fields
  Save client to database
  Send Markdown summary to owner
```

The owner controls everything via Telegram commands. There is no web UI.

---

## Architecture

Balerion is built around a **ports & adapters** pattern with a strict boundary between the framework core and domain-specific logic.

```
balerion/
├── core/           # Framework — domain-agnostic, never imports from domains/
│   ├── ports/      # Abstract interfaces (IngestPort, NotificationPort, etc.)
│   ├── models/     # Shared value objects (IncomingMessage, Attachment)
│   ├── services/   # IngestionService, ExtractionService
│   ├── fsm.py      # Owner conversation state machine
│   └── agent.py    # Main loop: poll → filter → extract → store → notify
│
├── adapters/       # Concrete implementations of the ports
│   ├── imap_adapter.py           # Reads email via IMAP
│   ├── telegram_adapter.py       # Sends messages/photos/documents via Telegram
│   ├── sqlite_storage.py         # Persists records to SQLite
│   └── pdfplumber_extraction.py  # Extracts text from PDFs
│
└── domains/
    └── solar/      # Solar energy domain plugin
        ├── plugin.py             # Wires the domain into the framework
        ├── filters.py            # Keyword filter for solar-related emails
        └── extraction_rules.py  # Regex rules for kWp, phone, project type, etc.
```

### Adding a new domain

Create `balerion/domains/<name>/plugin.py` with a class that extends `DomainPlugin`:

```python
from balerion.core.ports.domain_plugin import DomainPlugin
from balerion.core.models.incoming_message import IncomingMessage

class MyDomainPlugin(DomainPlugin):
    @property
    def name(self) -> str:
        return "my-domain"

    def message_filter(self, msg: IncomingMessage) -> bool:
        return "keyword" in msg.subject.lower()
```

Then set `BALERION_DOMAIN=balerion.domains.<name>.plugin:MyDomainPlugin` in your `.env`. No changes to the framework core needed.

---

## Tech stack

| Concern | Library |
|---|---|
| Language | Python 3.12+ |
| Package manager | [uv](https://github.com/astral-sh/uv) |
| Email ingestion | [imap-tools](https://github.com/ikvk/imap_tools) |
| Notification | [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) v21+ |
| PDF extraction | [pdfplumber](https://github.com/jsvine/pdfplumber) (MIT) |
| Database | SQLite (dev) / PostgreSQL (prod, optional) |
| Scheduler | APScheduler |
| Config | pydantic-settings |
| Logging | structlog |
| Tests | pytest + pytest-asyncio + pytest-cov |

---

## Getting started

### Requirements

- Python 3.12+
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A Telegram bot token ([create one with BotFather](https://core.telegram.org/bots#botfather))
- An email account with IMAP access (Gmail: use an app password)

### Setup

```bash
git clone https://github.com/your-username/balerion.git
cd balerion
uv sync
cp .env.example .env
# Edit .env with your credentials
```

### Run

```bash
uv run python -m balerion.main
```

### Run with Docker (development)

```bash
docker compose -f docker-compose.dev.yml up
```

### Run with Docker (production)

```bash
cp .env.example .env.prod
# Edit .env.prod with production credentials
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml logs -f agent
```

### Deploy on a VPS without Docker

```bash
# Install uv, clone repo, create .env
# Then create a systemd service:
sudo nano /etc/systemd/system/balerion.service
```

```ini
[Unit]
Description=Balerion Automation Agent
After=network.target

[Service]
Type=simple
User=balerion
WorkingDirectory=/opt/balerion
EnvironmentFile=/opt/balerion/.env
ExecStart=uv run python -m balerion.main
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
systemctl enable --now balerion
journalctl -u balerion -f
```

---

## Tests

```bash
uv run pytest                                       # all tests
uv run pytest --cov=balerion --cov-fail-under=90   # with coverage gate
```

The project follows strict TDD: every feature is written test-first. Coverage gate is 90%.

---

## Configuration

Copy `.env.example` to `.env` and fill in your values:

| Variable | Description | Default |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Your Telegram bot token | required |
| `TELEGRAM_OWNER_CHAT_ID` | Your Telegram chat ID | required |
| `IMAP_HOST` | IMAP server hostname | required |
| `IMAP_USER` | Email address | required |
| `IMAP_PASSWORD` | Email password or app password | required |
| `IMAP_PORT` | IMAP port | `993` |
| `IMAP_POLL_INTERVAL_SECONDS` | How often to check for new email | `300` |
| `DATABASE_URL` | SQLite or PostgreSQL URL | `sqlite:///data/balerion.db` |
| `BALERION_DOMAIN` | Domain plugin to load | `balerion.domains.solar.plugin:SolarDomainPlugin` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `LOG_FORMAT` | `text` or `json` | `text` |

---

## Contributing

Pull requests and ideas are welcome. If you have a use case for a new domain plugin, a new ingest adapter (webhooks, forms, WhatsApp), or improvements to the framework — open an issue or send a PR.

To contribute:

1. Fork the repo
2. Create a branch: `git checkout -b feature/your-feature`
3. Follow TDD: write the failing test first, then implement
4. Run `uv run pytest --cov=balerion --cov-fail-under=90` — must pass
5. Open a pull request

All contributions are welcome regardless of experience level.

---

## License

This project is released under the [MIT License](LICENSE) — free to use, modify, and distribute.
