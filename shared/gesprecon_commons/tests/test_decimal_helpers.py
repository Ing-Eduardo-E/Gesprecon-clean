"""Tests de helpers monetarios."""

from decimal import Decimal

from gesprecon_commons import CENTAVO, CERO, m2, m2_str, redondear, to_decimal


class TestToDecimal:
    def test_none_es_cero(self):
        assert to_decimal(None) == CERO

    def test_int(self):
        assert to_decimal(100) == Decimal("100.00")

    def test_float_sin_ruido_ieee754(self):
        # 0.1 + 0.2 == 0.30000000000000004 en float; queremos 0.30
        assert to_decimal(0.1 + 0.2) == Decimal("0.30")

    def test_string(self):
        assert to_decimal("123.456") == Decimal("123.46")  # ROUND_HALF_UP

    def test_round_half_up(self):
        assert to_decimal("0.005") == Decimal("0.01")  # exactly half → up

    def test_decimal_input(self):
        assert to_decimal(Decimal("99.999")) == Decimal("100.00")

    def test_input_invalido(self):
        assert to_decimal("no es numero") == CERO

    def test_decimales_personalizados(self):
        assert to_decimal("123.456789", decimales=4) == Decimal("123.4568")


class TestRedondear:
    def test_redondear_alias_to_decimal(self):
        assert redondear(Decimal("1.005"), 2) == Decimal("1.01")


class TestM2:
    def test_m2_devuelve_float(self):
        v = m2("1.005")
        assert isinstance(v, float)
        assert v == 1.01

    def test_m2_str(self):
        assert m2_str("1.5") == "1.50"
        assert m2_str(None) == "0.00"


class TestCentavo:
    def test_centavo_es_decimal_0_01(self):
        assert CENTAVO == Decimal("0.01")
