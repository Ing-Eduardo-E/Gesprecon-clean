"""Tests del validador de fecha hábil."""

from datetime import date

from gesprecon_commons import ajustar_a_dia_habil, validar_fecha_habil


class TestValidarFechaHabil:
    def test_lunes_no_festivo_valido(self):
        # 2026-01-26 lunes
        r = validar_fecha_habil(date(2026, 1, 26))
        assert r["es_valida"] is True
        assert r["mensaje"] is None

    def test_sabado_invalido(self):
        # 2026-01-10 sábado
        r = validar_fecha_habil(date(2026, 1, 10))
        assert r["es_valida"] is False
        assert "fin de semana" in r["mensaje"]
        assert r["fecha_sugerida"].weekday() < 5

    def test_domingo_invalido(self):
        r = validar_fecha_habil(date(2026, 1, 11))
        assert r["es_valida"] is False

    def test_festivo_nacional_invalido(self):
        # 2026-01-01 Año Nuevo
        r = validar_fecha_habil(date(2026, 1, 1))
        assert r["es_valida"] is False
        assert "Año Nuevo" in r["mensaje"]

    def test_callback_festivo_empresa(self):
        # 2026-01-26 lunes: no festivo nacional. Forzamos festivo empresa.
        def lookup(fecha, empresa_id):
            if fecha == date(2026, 1, 26):
                return "Aniversario Empresa"
            return None

        r = validar_fecha_habil(
            date(2026, 1, 26),
            empresa_id="emp-1",
            festivo_empresa_lookup=lookup,
        )
        assert r["es_valida"] is False
        assert "Aniversario Empresa" in r["mensaje"]


class TestAjustarADiaHabil:
    def test_sabado_va_a_martes_si_lunes_es_festivo(self):
        # 2026-01-10 sábado → 2026-01-12 lunes (Reyes, Ley Emiliani) → martes 13
        assert ajustar_a_dia_habil(date(2026, 1, 10)) == date(2026, 1, 13)

    def test_dia_habil_se_queda(self):
        assert ajustar_a_dia_habil(date(2026, 1, 26)) == date(2026, 1, 26)

    def test_direccion_anterior(self):
        # 2026-01-11 domingo → 2026-01-09 viernes
        assert ajustar_a_dia_habil(date(2026, 1, 11), direccion="anterior") == date(2026, 1, 9)
