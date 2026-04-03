"""ConversationFSM — owner workflow state machine."""

from enum import Enum, auto
from typing import Any


class FSMState(Enum):
    IDLE = auto()
    AWAITING_REVIEW_DECISION = auto()
    PRESENTING_EMAIL = auto()
    AWAITING_CLIENT_DECISION = auto()
    EXTRACTION_IN_PROGRESS = auto()
    AWAITING_CONFIRMATION = auto()


class FSMEvent(Enum):
    NEW_EMAIL = auto()
    REVIEW_NOW = auto()
    REVIEW_LATER = auto()
    EMAIL_PRESENTED = auto()
    CREATE_CLIENT = auto()
    IGNORE = auto()
    EXTRACTION_DONE = auto()
    CONFIRMED = auto()


class InvalidTransitionError(Exception):
    pass


# Declarative transition table: {(current_state, event): next_state}
_TRANSITIONS: dict[tuple[FSMState, FSMEvent], FSMState] = {
    (FSMState.IDLE, FSMEvent.NEW_EMAIL): FSMState.AWAITING_REVIEW_DECISION,
    (FSMState.AWAITING_REVIEW_DECISION, FSMEvent.REVIEW_NOW): FSMState.PRESENTING_EMAIL,
    (FSMState.AWAITING_REVIEW_DECISION, FSMEvent.REVIEW_LATER): FSMState.IDLE,
    (FSMState.PRESENTING_EMAIL, FSMEvent.EMAIL_PRESENTED): FSMState.AWAITING_CLIENT_DECISION,
    (FSMState.AWAITING_CLIENT_DECISION, FSMEvent.CREATE_CLIENT): FSMState.EXTRACTION_IN_PROGRESS,
    (FSMState.AWAITING_CLIENT_DECISION, FSMEvent.IGNORE): FSMState.IDLE,
    (FSMState.EXTRACTION_IN_PROGRESS, FSMEvent.EXTRACTION_DONE): FSMState.AWAITING_CONFIRMATION,
    (FSMState.AWAITING_CONFIRMATION, FSMEvent.CONFIRMED): FSMState.IDLE,
}

_CLEARS_CONTEXT: set[FSMState] = {FSMState.IDLE}


class ConversationFSM:
    def __init__(self) -> None:
        self._state = FSMState.IDLE
        self._context: dict[str, Any] = {}

    @classmethod
    def from_state(cls, state: FSMState, context: dict[str, Any] | None = None) -> "ConversationFSM":
        """Restore FSM from a persisted state (e.g. after a restart)."""
        instance = cls()
        instance._state = state
        instance._context = dict(context or {})
        return instance

    @property
    def state(self) -> FSMState:
        return self._state

    def trigger(self, event: FSMEvent) -> FSMState:
        """Apply an event and advance state. Raises InvalidTransitionError if not allowed."""
        key = (self._state, event)
        next_state = _TRANSITIONS.get(key)
        if next_state is None:
            raise InvalidTransitionError(
                f"No transition from {self._state.name} on event {event.name}"
            )
        self._state = next_state
        if next_state in _CLEARS_CONTEXT:
            self._context.clear()
        return self._state

    def set_context(self, key: str, value: Any) -> None:
        self._context[key] = value

    def get_context(self, key: str) -> Any | None:
        return self._context.get(key)
