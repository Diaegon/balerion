"""Solar domain filter — determines if an incoming email is a solar project request."""

import re

from balerion.core.models.incoming_message import IncomingMessage

# Keywords that indicate a solar energy project request (Portuguese + English)
_PATTERNS = re.compile(
    r"solar|fotovoltaico|fotovolt[aá]ica|kwp|kw[ph]|painel\s+solar|"
    r"energia\s+solar|usina\s+solar|gera[çc][aã]o\s+distribu[íi]da|"
    r"sistema\s+solar|placa\s+solar",
    re.IGNORECASE,
)


def is_solar_request(msg: IncomingMessage) -> bool:
    """Return True if subject or body contains solar-related keywords."""
    text = f"{msg.subject} {msg.body_text}"
    return bool(_PATTERNS.search(text))
