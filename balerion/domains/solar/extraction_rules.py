"""Solar domain extraction rules — parse structured fields from plain text."""

import re
from typing import Any

# All patterns are compiled once at module load
PATTERNS = {
    "power_kwp": re.compile(r"(\d+(?:[.,]\d+)?)\s*kwp", re.IGNORECASE),
    "phone": re.compile(
        r"(\+?\d{1,3}[\s.-]?)?(\(?\d{2}\)?[\s.-]?)(\d{4,5}[\s.-]?\d{4})"
    ),
    "project_type_residential": re.compile(r"residen\w+", re.IGNORECASE),
    "project_type_commercial": re.compile(r"comercial|commercial", re.IGNORECASE),
    "project_type_rural": re.compile(r"rural|fazenda|s[íi]tio|chácara", re.IGNORECASE),
}


def extract_solar_fields(text: str) -> dict[str, Any]:
    """Extract known solar project fields from plain text. Missing fields → None."""
    fields: dict[str, Any] = {
        "power_kwp": None,
        "phone": None,
        "project_type": None,
    }

    # Power in kWp
    m = PATTERNS["power_kwp"].search(text)
    if m:
        fields["power_kwp"] = m.group(1).replace(",", ".")

    # Phone number
    m = PATTERNS["phone"].search(text)
    if m:
        fields["phone"] = m.group(0).strip()

    # Project type — checked in order of specificity
    if PATTERNS["project_type_rural"].search(text):
        fields["project_type"] = "rural"
    elif PATTERNS["project_type_commercial"].search(text):
        fields["project_type"] = "commercial"
    elif PATTERNS["project_type_residential"].search(text):
        fields["project_type"] = "residential"

    return fields
