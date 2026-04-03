"""DomainPlugin — abstract contract for pluggable domain logic."""

from abc import ABC, abstractmethod

from balerion.core.models.incoming_message import IncomingMessage


class DomainPlugin(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Human-readable name for this domain (e.g. 'solar')."""
        ...

    @abstractmethod
    def message_filter(self, msg: IncomingMessage) -> bool:
        """Return True if this message belongs to this domain and should be processed."""
        ...
