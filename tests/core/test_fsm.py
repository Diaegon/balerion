"""
[phase-5] red: ConversationFSM — states, valid transitions, invalid transitions.
"""

import pytest
from balerion.core.fsm import ConversationFSM, FSMState, FSMEvent, InvalidTransitionError


class TestFSMInitialState:
    def test_initial_state_is_idle(self):
        fsm = ConversationFSM()
        assert fsm.state == FSMState.IDLE


class TestFSMValidTransitions:
    def test_new_email_from_idle_goes_to_awaiting_review(self):
        fsm = ConversationFSM()
        fsm.trigger(FSMEvent.NEW_EMAIL)
        assert fsm.state == FSMState.AWAITING_REVIEW_DECISION

    def test_review_now_goes_to_presenting_email(self):
        fsm = ConversationFSM()
        fsm.trigger(FSMEvent.NEW_EMAIL)
        fsm.trigger(FSMEvent.REVIEW_NOW)
        assert fsm.state == FSMState.PRESENTING_EMAIL

    def test_email_presented_goes_to_awaiting_client_decision(self):
        fsm = ConversationFSM()
        fsm.trigger(FSMEvent.NEW_EMAIL)
        fsm.trigger(FSMEvent.REVIEW_NOW)
        fsm.trigger(FSMEvent.EMAIL_PRESENTED)
        assert fsm.state == FSMState.AWAITING_CLIENT_DECISION

    def test_create_client_goes_to_extraction_in_progress(self):
        fsm = ConversationFSM()
        fsm.trigger(FSMEvent.NEW_EMAIL)
        fsm.trigger(FSMEvent.REVIEW_NOW)
        fsm.trigger(FSMEvent.EMAIL_PRESENTED)
        fsm.trigger(FSMEvent.CREATE_CLIENT)
        assert fsm.state == FSMState.EXTRACTION_IN_PROGRESS

    def test_extraction_done_goes_to_awaiting_confirmation(self):
        fsm = ConversationFSM()
        fsm.trigger(FSMEvent.NEW_EMAIL)
        fsm.trigger(FSMEvent.REVIEW_NOW)
        fsm.trigger(FSMEvent.EMAIL_PRESENTED)
        fsm.trigger(FSMEvent.CREATE_CLIENT)
        fsm.trigger(FSMEvent.EXTRACTION_DONE)
        assert fsm.state == FSMState.AWAITING_CONFIRMATION

    def test_confirmed_goes_back_to_idle(self):
        fsm = ConversationFSM()
        fsm.trigger(FSMEvent.NEW_EMAIL)
        fsm.trigger(FSMEvent.REVIEW_NOW)
        fsm.trigger(FSMEvent.EMAIL_PRESENTED)
        fsm.trigger(FSMEvent.CREATE_CLIENT)
        fsm.trigger(FSMEvent.EXTRACTION_DONE)
        fsm.trigger(FSMEvent.CONFIRMED)
        assert fsm.state == FSMState.IDLE

    def test_review_later_from_awaiting_review_goes_to_idle(self):
        fsm = ConversationFSM()
        fsm.trigger(FSMEvent.NEW_EMAIL)
        fsm.trigger(FSMEvent.REVIEW_LATER)
        assert fsm.state == FSMState.IDLE

    def test_ignore_from_awaiting_client_decision_goes_to_idle(self):
        fsm = ConversationFSM()
        fsm.trigger(FSMEvent.NEW_EMAIL)
        fsm.trigger(FSMEvent.REVIEW_NOW)
        fsm.trigger(FSMEvent.EMAIL_PRESENTED)
        fsm.trigger(FSMEvent.IGNORE)
        assert fsm.state == FSMState.IDLE


class TestFSMInvalidTransitions:
    def test_review_now_from_idle_raises(self):
        fsm = ConversationFSM()
        with pytest.raises(InvalidTransitionError):
            fsm.trigger(FSMEvent.REVIEW_NOW)

    def test_create_client_from_idle_raises(self):
        fsm = ConversationFSM()
        with pytest.raises(InvalidTransitionError):
            fsm.trigger(FSMEvent.CREATE_CLIENT)

    def test_new_email_from_awaiting_review_raises(self):
        """Cannot queue a second email while one is in review."""
        fsm = ConversationFSM()
        fsm.trigger(FSMEvent.NEW_EMAIL)
        with pytest.raises(InvalidTransitionError):
            fsm.trigger(FSMEvent.NEW_EMAIL)

    def test_extraction_done_from_idle_raises(self):
        fsm = ConversationFSM()
        with pytest.raises(InvalidTransitionError):
            fsm.trigger(FSMEvent.EXTRACTION_DONE)

    def test_confirmed_from_idle_raises(self):
        fsm = ConversationFSM()
        with pytest.raises(InvalidTransitionError):
            fsm.trigger(FSMEvent.CONFIRMED)


class TestFSMContext:
    def test_context_can_be_set_and_retrieved(self):
        fsm = ConversationFSM()
        fsm.set_context("email_id", "42")
        assert fsm.get_context("email_id") == "42"

    def test_context_missing_key_returns_none(self):
        fsm = ConversationFSM()
        assert fsm.get_context("nonexistent") is None

    def test_context_is_cleared_on_return_to_idle(self):
        fsm = ConversationFSM()
        fsm.set_context("email_id", "99")
        fsm.trigger(FSMEvent.NEW_EMAIL)
        fsm.trigger(FSMEvent.REVIEW_LATER)
        assert fsm.get_context("email_id") is None

    def test_state_can_be_restored_from_persisted_value(self):
        fsm = ConversationFSM.from_state(FSMState.AWAITING_REVIEW_DECISION, context={"email_id": "5"})
        assert fsm.state == FSMState.AWAITING_REVIEW_DECISION
        assert fsm.get_context("email_id") == "5"
