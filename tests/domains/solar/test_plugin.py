"""
[phase-10] red: SolarDomainPlugin — satisfies DomainPlugin contract.
"""

import pytest
from balerion.core.models.incoming_message import IncomingMessage
from balerion.core.ports.domain_plugin import DomainPlugin
from balerion.domains.solar.plugin import SolarDomainPlugin


def _msg(subject: str = "", body: str = "") -> IncomingMessage:
    return IncomingMessage(uid="x", subject=subject, sender_email="a@b.com", body_text=body)


class TestSolarDomainPlugin:
    def test_is_domain_plugin(self):
        plugin = SolarDomainPlugin()
        assert isinstance(plugin, DomainPlugin)

    def test_name_is_solar(self):
        plugin = SolarDomainPlugin()
        assert plugin.name == "solar"

    def test_message_filter_passes_solar_email(self):
        plugin = SolarDomainPlugin()
        assert plugin.message_filter(_msg(subject="Sistema solar residencial")) is True

    def test_message_filter_rejects_unrelated_email(self):
        plugin = SolarDomainPlugin()
        assert plugin.message_filter(_msg(subject="Meeting invite", body="See you tomorrow")) is False
