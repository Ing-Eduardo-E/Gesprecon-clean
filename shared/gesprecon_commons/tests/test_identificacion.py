"""Tests de tipos de identificación y dígito de verificación NIT (DIAN)."""

import pytest
from gesprecon_commons import (
    TIPOS_IDENTIFICACION,
    TIPOS_VALIDOS,
    calcular_dv_nit,
    es_tipo_valido,
    formatear_nit,
    validar_nit_con_dv,
)


class TestTiposIdentificacion:
    def test_catalogo_contiene_minimos(self):
        codigos = {c for c, _ in TIPOS_IDENTIFICACION}
        for esperado in ("CC", "TI", "CE", "PAS", "NIT", "RUT", "DNI", "OTRO"):
            assert esperado in codigos

    def test_validos_consistente(self):
        codigos = {c for c, _ in TIPOS_IDENTIFICACION}
        assert codigos == set(TIPOS_VALIDOS)

    def test_es_tipo_valido(self):
        assert es_tipo_valido("NIT") is True
        assert es_tipo_valido("INVALIDO") is False


class TestCalcularDvNit:
    # Casos reales DIAN (DV calculados manualmente con algoritmo oficial)
    @pytest.mark.parametrize(
        "nit,dv_esperado",
        [
            ("900123456", 8),
            ("800197268", 4),  # Ecopetrol
            ("899999003", 1),  # ICBF
            ("860007590", 6),  # DIAN
            ("830093327", 2),
        ],
    )
    def test_dv_conocidos(self, nit, dv_esperado):
        assert calcular_dv_nit(nit) == dv_esperado

    def test_acepta_con_puntos(self):
        assert calcular_dv_nit("900.123.456") == 8

    def test_acepta_con_guion(self):
        assert calcular_dv_nit("900-123-456") == 8

    def test_rechaza_no_numerico(self):
        with pytest.raises(ValueError):
            calcular_dv_nit("abc123")

    def test_rechaza_muy_largo(self):
        with pytest.raises(ValueError):
            calcular_dv_nit("1" * 20)


class TestFormatearNit:
    def test_con_dv(self):
        assert formatear_nit("900123456") == "900123456-8"

    def test_sin_dv(self):
        assert formatear_nit("900123456", incluir_dv=False) == "900123456"

    def test_con_puntos_se_limpia(self):
        assert formatear_nit("900.123.456") == "900123456-8"


class TestValidarNitConDv:
    def test_valido(self):
        assert validar_nit_con_dv("900123456-8") is True

    def test_invalido_dv(self):
        assert validar_nit_con_dv("900123456-9") is False

    def test_sin_guion(self):
        assert validar_nit_con_dv("9001234561") is False

    def test_no_numerico(self):
        assert validar_nit_con_dv("ABC-1") is False
