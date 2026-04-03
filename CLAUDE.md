# CLAUDE.md — Balerion Project Rules

## What is Balerion

Balerion is a **reusable base framework for AI-less automation agents**.
It is not a solar-energy application. The solar domain is the first concrete
use case and lives in `balerion/domains/solar/`.

New use cases are added by creating `balerion/domains/<name>/plugin.py`
and pointing `BALERION_DOMAIN` env var at it.
The `balerion/core/` package must never be modified to accommodate a new domain.

---

## MANDATORY: Test-Driven Development

**This rule is absolute. There are no exceptions.**

> Write the failing test first. Run it. It must fail.
> Then write minimum code to pass. Then refactor. In that order, always.

### The cycle

1. **RED** — Write a test for the behaviour to add. Run it. It must fail.
   If it passes without implementation, the test is wrong — fix it.
2. **GREEN** — Write the minimum production code to make the test pass.
   Do not write more code than the test requires.
3. **REFACTOR** — Clean up without changing behaviour. Tests must stay green.

### Rules

- No production code file may be created or modified unless a failing test
  already exists for the behaviour being added.
- Tests mirror the `balerion/` package structure under `tests/`.
- Every public function, method, and class must have at least one test.
- Coverage gate: `pytest --cov=balerion --cov-fail-under=90`.
- Fake/stub adapters (not mocks with `.assert_called`) are preferred for
  service-layer tests. Mocks are acceptable for adapter-layer tests.

### Commit convention

- `[phase-N] red: add test for X`
- `[phase-N] green: implement X`
- `[phase-N] refactor: clean up X`

Do not mix red/green/refactor in a single commit.

---

## Architecture Rules

### Core / Domain Separation

- `balerion/core/` has **zero** imports from `balerion/domains/`.
  Verify: `grep -r "from balerion.domains" balerion/core/` must return empty.
- `balerion/adapters/` implements ports from `balerion/core/ports/`.
  Adapters must not import domain logic.
- `balerion/domains/<name>/` may import from `core/` and `adapters/` freely.

### Attachment Handling

- `AttachmentKind` is derived from MIME type at construction. Never set manually.
- `ExtractionService` must never call the extraction port for IMAGE kind.
- `TelegramNotificationAdapter.forward_email` must call `send_photo` for IMAGE
  and `send_document` for all others.

### No Web Server

- This project has no HTTP server, no REST API, no web UI.
- Do not add `fastapi`, `flask`, `uvicorn`, or any ASGI/WSGI dependency.
- The only entrypoint is `python -m balerion.main`.

### AI Usage

- AI/LLM calls are MINIMIZED. Do not add any without explicit request.
- The only approved AI use is an optional, off-by-default fallback in
  `ExtractionService` when structured extraction fails.

### Settings

- All config comes from environment variables via `balerion/core/settings.py`.
- No hardcoded credentials, IDs, or URLs anywhere in the codebase.
- `.env` is gitignored. `.env.example` is committed with placeholder values.

---

## Running the Project

### Development (direct)

```bash
uv sync
cp .env.example .env   # fill in real values
uv run pytest          # must be green before running
uv run python -m balerion.main
```

### Development (Docker)

```bash
docker compose -f docker-compose.dev.yml up
```

### Production (Docker on VPS)

```bash
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml logs -f agent
```

### Production (systemd on VPS)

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
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Then: `systemctl enable --now balerion` / logs: `journalctl -u balerion -f`

---

## Test Commands

```bash
uv run pytest                                       # all tests
uv run pytest tests/core/                           # core only
uv run pytest tests/domains/solar/                  # solar domain only
uv run pytest --cov=balerion --cov-fail-under=90    # with coverage gate
uv run ruff check balerion/                         # lint
uv run mypy balerion/                               # type check
```

---

## Domain Plugin Contract

To add a new domain, create `balerion/domains/<name>/plugin.py`:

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

Set `BALERION_DOMAIN=balerion.domains.<name>.plugin:MyDomainPlugin` in `.env`.
Zero changes to `core/` are needed.

---

## Repository Layout

```
balerion/core/           — framework: ports (ABCs), services, FSM, settings
balerion/adapters/       — concrete I/O: IMAP, Telegram, SQLite, pdfplumber
balerion/domains/solar/  — solar domain plugin: filter, extraction rules
tests/                   — mirrors balerion/ structure; fakes live in conftest.py
```

## Domain Language

- **Email / Message** — raw incoming item, not yet acted upon
- **Client** — a registered lead saved to the database (solar domain term)
- **Owner** — the single authorized Telegram user controlling the workflow
- **Draft** — unconfirmed extracted data before becoming a Client record
- **Conversation** — active FSM session tied to one email

## Out of Scope (do not implement unless explicitly asked)

- Document generation / templating
- Multi-user support or authentication
- Web UI or REST API
- Proactive email sending (agent reads only, never sends email)
- Any AI/LLM beyond the optional ExtractionService fallback
