"""SolarDomainPlugin — wires solar-specific filter and extraction into balerion core."""

from balerion.core.models.incoming_message import IncomingMessage
from balerion.core.ports.domain_plugin import DomainPlugin
from balerion.domains.solar.filters import is_solar_request


class SolarDomainPlugin(DomainPlugin):
    @property
    def name(self) -> str:
        return "solar"

    def message_filter(self, msg: IncomingMessage) -> bool:
        return is_solar_request(msg)
