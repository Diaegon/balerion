"""
[phase-8] red: SQLiteStorageAdapter — persist and retrieve records using an in-memory DB.
"""

import json
import pytest

from balerion.adapters.sqlite_storage import SQLiteStorageAdapter


@pytest.fixture
async def storage() -> SQLiteStorageAdapter:
    adapter = SQLiteStorageAdapter(db_url=":memory:")
    await adapter.initialize()
    return adapter


class TestSaveAndRetrieve:
    @pytest.mark.asyncio
    async def test_save_returns_a_string_id(self, storage):
        record_id = await storage.save({"uid": "msg1", "subject": "Test", "state": "PENDING"})
        assert isinstance(record_id, str)
        assert len(record_id) > 0

    @pytest.mark.asyncio
    async def test_get_by_id_returns_saved_record(self, storage):
        record_id = await storage.save({"uid": "msg1", "subject": "Hello", "state": "PENDING"})
        record = await storage.get_by_id(record_id)
        assert record is not None
        assert record["uid"] == "msg1"
        assert record["subject"] == "Hello"

    @pytest.mark.asyncio
    async def test_get_by_id_returns_none_for_missing(self, storage):
        result = await storage.get_by_id("nonexistent-id")
        assert result is None

    @pytest.mark.asyncio
    async def test_saved_record_includes_its_id(self, storage):
        record_id = await storage.save({"uid": "u1", "state": "PENDING"})
        record = await storage.get_by_id(record_id)
        assert record["id"] == record_id

    @pytest.mark.asyncio
    async def test_multiple_saves_produce_unique_ids(self, storage):
        id1 = await storage.save({"uid": "a", "state": "PENDING"})
        id2 = await storage.save({"uid": "b", "state": "PENDING"})
        assert id1 != id2


class TestListByState:
    @pytest.mark.asyncio
    async def test_list_by_state_returns_matching_records(self, storage):
        await storage.save({"uid": "a", "state": "PENDING"})
        await storage.save({"uid": "b", "state": "PENDING"})
        await storage.save({"uid": "c", "state": "DONE"})
        results = await storage.list_by_state("PENDING")
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_list_by_state_returns_empty_when_none_match(self, storage):
        await storage.save({"uid": "x", "state": "PENDING"})
        results = await storage.list_by_state("DONE")
        assert results == []

    @pytest.mark.asyncio
    async def test_list_by_state_does_not_return_other_states(self, storage):
        await storage.save({"uid": "a", "state": "PENDING"})
        await storage.save({"uid": "b", "state": "IGNORED"})
        results = await storage.list_by_state("PENDING")
        assert all(r["state"] == "PENDING" for r in results)


class TestUpdateState:
    @pytest.mark.asyncio
    async def test_update_state_changes_the_state(self, storage):
        record_id = await storage.save({"uid": "u", "state": "PENDING"})
        await storage.update_state(record_id, "UNDER_REVIEW")
        record = await storage.get_by_id(record_id)
        assert record["state"] == "UNDER_REVIEW"

    @pytest.mark.asyncio
    async def test_update_state_on_nonexistent_id_does_not_raise(self, storage):
        await storage.update_state("ghost-id", "DONE")  # must not raise


class TestAttachmentsMetaRoundtrip:
    @pytest.mark.asyncio
    async def test_attachments_meta_is_stored_and_retrieved_as_list(self, storage):
        meta = [
            {"filename": "spec.pdf", "mime_type": "application/pdf", "kind": "PDF", "size_bytes": 100},
            {"filename": "photo.jpg", "mime_type": "image/jpeg", "kind": "IMAGE", "size_bytes": 50},
        ]
        record_id = await storage.save({"uid": "x", "state": "PENDING", "attachments_meta": meta})
        record = await storage.get_by_id(record_id)
        assert isinstance(record["attachments_meta"], list)
        assert len(record["attachments_meta"]) == 2
        assert record["attachments_meta"][0]["filename"] == "spec.pdf"
        assert record["attachments_meta"][1]["kind"] == "IMAGE"

    @pytest.mark.asyncio
    async def test_attachments_meta_defaults_to_empty_list(self, storage):
        record_id = await storage.save({"uid": "y", "state": "PENDING"})
        record = await storage.get_by_id(record_id)
        assert record["attachments_meta"] == []
