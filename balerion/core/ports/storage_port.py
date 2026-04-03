"""StoragePort — abstract contract for persisting domain records."""

from abc import ABC, abstractmethod
from typing import Any


class StoragePort(ABC):
    @abstractmethod
    async def save(self, record: dict[str, Any]) -> str:
        """Persist a record and return its generated ID."""
        ...

    @abstractmethod
    async def get_by_id(self, record_id: str) -> dict[str, Any] | None:
        """Retrieve a record by ID. Returns None if not found."""
        ...

    @abstractmethod
    async def list_by_state(self, state: str) -> list[dict[str, Any]]:
        """Return all records matching the given state."""
        ...

    @abstractmethod
    async def update_state(self, record_id: str, state: str) -> None:
        """Update the state of an existing record."""
        ...
