"""
[phase-9] red: Solar extraction rules — field parsing from plain text.
"""

import pytest
from balerion.domains.solar.extraction_rules import extract_solar_fields


class TestKwpExtraction:
    def test_kwp_numeric(self):
        fields = extract_solar_fields("Quero instalar um sistema de 10 kWp")
        assert fields["power_kwp"] == "10"

    def test_kwp_decimal(self):
        fields = extract_solar_fields("sistema 7.5kWp residencial")
        assert fields["power_kwp"] == "7.5"

    def test_kwp_without_space(self):
        fields = extract_solar_fields("Projeto: 12kwp comercial")
        assert fields["power_kwp"] == "12"

    def test_kwp_missing_returns_none(self):
        fields = extract_solar_fields("Preciso de painéis solares")
        assert fields["power_kwp"] is None


class TestPhoneExtraction:
    def test_phone_with_country_code(self):
        fields = extract_solar_fields("Meu telefone: +55 11 99999-1234")
        assert fields["phone"] is not None
        assert "99999" in fields["phone"]

    def test_phone_local_format(self):
        fields = extract_solar_fields("Contato: (62) 98888-7777")
        assert fields["phone"] is not None

    def test_phone_missing_returns_none(self):
        fields = extract_solar_fields("Quero um orçamento de energia solar")
        assert fields["phone"] is None


class TestProjectTypeExtraction:
    def test_residential_detected(self):
        fields = extract_solar_fields("instalação residencial de 5kWp")
        assert fields["project_type"] == "residential"

    def test_commercial_detected(self):
        fields = extract_solar_fields("projeto comercial para loja")
        assert fields["project_type"] == "commercial"

    def test_rural_detected(self):
        fields = extract_solar_fields("propriedade rural, fazenda")
        assert fields["project_type"] == "rural"

    def test_project_type_missing_returns_none(self):
        fields = extract_solar_fields("Preciso de um sistema solar")
        assert fields["project_type"] is None


class TestMissingFieldsBehavior:
    def test_all_missing_fields_return_none_not_raise(self):
        fields = extract_solar_fields("")
        assert fields["power_kwp"] is None
        assert fields["phone"] is None
        assert fields["project_type"] is None

    def test_returns_dict_with_expected_keys(self):
        fields = extract_solar_fields("qualquer texto")
        assert "power_kwp" in fields
        assert "phone" in fields
        assert "project_type" in fields
