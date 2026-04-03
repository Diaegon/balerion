"""SQLiteStorageAdapter — persists domain records to SQLite via aiosqlite."""

import json
import uuid
from typing import Any

import aiosqlite

from balerion.core.ports.storage_port import StoragePort

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS records (
    id            TEXT PRIMARY KEY,
    uid           TEXT,
    subject       TEXT,
    sender_email  TEXT,
    sender_name   TEXT,
    body_text     TEXT,
    body_html     TEXT,
    received_at   TEXT,
    state         TEXT NOT NULL DEFAULT 'PENDING',
    attachments_meta TEXT NOT NULL DEFAULT '[]',
    extra_json    TEXT NOT NULL DEFAULT '{}'
)
"""

_KNOWN_KEYS = frozenset({
    "uid", "subject", "sender_email", "sender_name",
    "body_text", "body_html", "received_at", "state", "attachments_meta",
})


class SQLiteStorageAdapter(StoragePort):
    def __init__(self, db_url: str) -> None:
        self._db_url = db_url
        self._conn: aiosqlite.Connection | None = None

    async def initialize(self) -> None:
        """Open a persistent connection and create the schema."""
        self._conn = await aiosqlite.connect(self._db_url)
        self._conn.row_factory = aiosqlite.Row
        await self._conn.execute(_CREATE_TABLE)
        await self._conn.commit()

    async def close(self) -> None:
        if self._conn:
            await self._conn.close()
            self._conn = None

    def _db(self) -> aiosqlite.Connection:
        if self._conn is None:
            raise RuntimeError("SQLiteStorageAdapter not initialized. Call await adapter.initialize() first.")
        return self._conn

    async def save(self, record: dict[str, Any]) -> str:
        record_id = str(uuid.uuid4())
        attachments_meta = json.dumps(record.get("attachments_meta", []))
        extra = {k: v for k, v in record.items() if k not in _KNOWN_KEYS}

        await self._db().execute(
            """
            INSERT INTO records
                (id, uid, subject, sender_email, sender_name, body_text,
                 body_html, received_at, state, attachments_meta, extra_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id,
                record.get("uid"),
                record.get("subject"),
                record.get("sender_email"),
                record.get("sender_name"),
                record.get("body_text"),
                record.get("body_html"),
                record.get("received_at"),
                record.get("state", "PENDING"),
                attachments_meta,
                json.dumps(extra),
            ),
        )
        await self._db().commit()
        return record_id

    async def get_by_id(self, record_id: str) -> dict[str, Any] | None:
        cursor = await self._db().execute("SELECT * FROM records WHERE id = ?", (record_id,))
        row = await cursor.fetchone()
        return self._row_to_dict(row) if row else None

    async def list_by_state(self, state: str) -> list[dict[str, Any]]:
        cursor = await self._db().execute("SELECT * FROM records WHERE state = ?", (state,))
        rows = await cursor.fetchall()
        return [self._row_to_dict(row) for row in rows]

    async def update_state(self, record_id: str, state: str) -> None:
        await self._db().execute("UPDATE records SET state = ? WHERE id = ?", (state, record_id))
        await self._db().commit()

    @staticmethod
    def _row_to_dict(row: aiosqlite.Row) -> dict[str, Any]:
        d = dict(row)
        d["attachments_meta"] = json.loads(d.get("attachments_meta") or "[]")
        extra = json.loads(d.pop("extra_json", "{}") or "{}")
        d.update(extra)
        return d
