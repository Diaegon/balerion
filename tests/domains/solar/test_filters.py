"""
[phase-9] red: Solar domain filter — keyword-based email relevance detection.
"""

import pytest
from balerion.core.models.incoming_message import IncomingMessage
from balerion.domains.solar.filters import is_solar_request


def _msg(subject: str = "", body: str = "") -> IncomingMessage:
    return IncomingMessage(
        uid="x", subject=subject, sender_email="a@b.com", body_text=body
    )


class TestSolarFilter:
    def test_solar_keyword_in_subject_passes(self):
        assert is_solar_request(_msg(subject="Solar energy project request")) is True

    def test_fotovoltaico_keyword_passes(self):
        assert is_solar_request(_msg(subject="Sistema fotovoltaico")) is True

    def test_energia_solar_in_body_passes(self):
        assert is_solar_request(_msg(body="Preciso de um orçamento de energia solar")) is True

    def test_kwp_in_body_passes(self):
        assert is_solar_request(_msg(body="Gostaria de instalar 8 kWp")) is True

    def test_painel_solar_passes(self):
        assert is_solar_request(_msg(body="painéis solares para minha casa")) is True

    def test_unrelated_email_fails(self):
        assert is_solar_request(_msg(subject="Meeting tomorrow", body="Please confirm attendance")) is False

    def test_empty_email_fails(self):
        assert is_solar_request(_msg()) is False

    def test_filter_is_case_insensitive_uppercase(self):
        assert is_solar_request(_msg(subject="SOLAR ENERGY SYSTEM")) is True

    def test_filter_is_case_insensitive_mixed(self):
        assert is_solar_request(_msg(body="Sistema FotoVoltaico residencial")) is True

    def test_usina_solar_passes(self):
        assert is_solar_request(_msg(subject="Usina solar 50kWp")) is True

    def test_geração_distribuída_passes(self):
        assert is_solar_request(_msg(body="projeto de geração distribuída")) is True
