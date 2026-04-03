"""
[phase-2] red: Port ABCs — assert they are abstract and expose the correct interface.
"""

import inspect
import pytest

from balerion.core.ports.ingest_port import IngestPort
from balerion.core.ports.notification_port import NotificationPort
from balerion.core.ports.storage_port import StoragePort
from balerion.core.ports.extraction_port import ExtractionPort
from balerion.core.ports.domain_plugin import DomainPlugin


class TestIngestPort:
    def test_cannot_be_instantiated_directly(self):
        with pytest.raises(TypeError):
            IngestPort()  # type: ignore[abstract]

    def test_has_fetch_new_messages_abstract_method(self):
        assert "fetch_new_messages" in {
            name for name, _ in inspect.getmembers(IngestPort, predicate=inspect.isfunction)
        }


class TestNotificationPort:
    def test_cannot_be_instantiated_directly(self):
        with pytest.raises(TypeError):
            NotificationPort()  # type: ignore[abstract]

    def test_has_send_text_method(self):
        assert hasattr(NotificationPort, "send_text")

    def test_has_send_photo_method(self):
        assert hasattr(NotificationPort, "send_photo")

    def test_has_send_document_method(self):
        assert hasattr(NotificationPort, "send_document")

    def test_all_three_send_methods_are_abstract(self):
        abstract_methods = getattr(NotificationPort, "__abstractmethods__", set())
        assert "send_text" in abstract_methods
        assert "send_photo" in abstract_methods
        assert "send_document" in abstract_methods


class TestStoragePort:
    def test_cannot_be_instantiated_directly(self):
        with pytest.raises(TypeError):
            StoragePort()  # type: ignore[abstract]

    def test_has_required_abstract_methods(self):
        abstract_methods = getattr(StoragePort, "__abstractmethods__", set())
        assert "save" in abstract_methods
        assert "get_by_id" in abstract_methods
        assert "list_by_state" in abstract_methods
        assert "update_state" in abstract_methods


class TestExtractionPort:
    def test_cannot_be_instantiated_directly(self):
        with pytest.raises(TypeError):
            ExtractionPort()  # type: ignore[abstract]

    def test_has_extract_abstract_method(self):
        abstract_methods = getattr(ExtractionPort, "__abstractmethods__", set())
        assert "extract" in abstract_methods


class TestDomainPlugin:
    def test_cannot_be_instantiated_directly(self):
        with pytest.raises(TypeError):
            DomainPlugin()  # type: ignore[abstract]

    def test_has_message_filter_abstract_method(self):
        abstract_methods = getattr(DomainPlugin, "__abstractmethods__", set())
        assert "message_filter" in abstract_methods

    def test_has_name_property(self):
        assert "name" in {
            name for name, _ in inspect.getmembers(DomainPlugin)
        }
