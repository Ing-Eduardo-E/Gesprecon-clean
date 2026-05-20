"""Tests para festivos colombianos. Pure Python — pytest sin Django."""

from datetime import date

from gesprecon_commons import festivos_colombianos as fc


class TestFestivos2026:
    def test_total_festivos_2026(self):
        assert len(fc.obtener_festivos_colombianos(2026)) == 18

    def test_fechas_son_date(self):
        for f in fc.obtener_festivos_colombianos(2026):
            assert isinstance(f, date)

    def test_anio_nuevo(self):
        assert date(2026, 1, 1) in fc.obtener_festivos_colombianos(2026)

    def test_dia_trabajo(self):
        assert date(2026, 5, 1) in fc.obtener_festivos_colombianos(2026)

    def test_independencia(self):
        assert date(2026, 7, 20) in fc.obtener_festivos_colombianos(2026)

    def test_boyaca(self):
        assert date(2026, 8, 7) in fc.obtener_festivos_colombianos(2026)

    def test_navidad(self):
        assert date(2026, 12, 25) in fc.obtener_festivos_colombianos(2026)

    def test_inmaculada(self):
        assert date(2026, 12, 8) in fc.obtener_festivos_colombianos(2026)


class TestPascua:
    def test_pascua_2026(self):
        # Pascua 2026: 5 de abril
        assert fc.calcular_domingo_pascua(2026) == date(2026, 4, 5)

    def test_jueves_viernes_santo_2026(self):
        festivos = fc.obtener_festivos_colombianos(2026)
        assert date(2026, 4, 2) in festivos  # Jueves Santo
        assert date(2026, 4, 3) in festivos  # Viernes Santo

    def test_pascua_2024(self):
        # Pascua 2024: 31 de marzo
        assert fc.calcular_domingo_pascua(2024) == date(2024, 3, 31)

    def test_pascua_2030(self):
        # Pascua 2030: 21 de abril
        assert fc.calcular_domingo_pascua(2030) == date(2030, 4, 21)


class TestLeyEmiliani:
    def test_lunes_no_se_mueve(self):
        # 2026-01-12 lunes
        assert fc.mover_a_siguiente_lunes(date(2026, 1, 12)) == date(2026, 1, 12)

    def test_martes_va_al_lunes_siguiente(self):
        # 2026-01-13 martes → 2026-01-19 lunes
        assert fc.mover_a_siguiente_lunes(date(2026, 1, 13)) == date(2026, 1, 19)

    def test_reyes_2026_lunes(self):
        # 2026-01-06 martes → festivo cae el lunes 12
        festivos = fc.obtener_festivos_colombianos(2026)
        assert date(2026, 1, 12) in festivos


class TestObtenerNombre:
    def test_nombre_anio_nuevo(self):
        assert fc.obtener_nombre_festivo(date(2026, 1, 1)) == "Año Nuevo"

    def test_nombre_navidad(self):
        assert fc.obtener_nombre_festivo(date(2026, 12, 25)) == "Navidad"

    def test_no_festivo_devuelve_none(self):
        assert fc.obtener_nombre_festivo(date(2026, 2, 17)) is None


class TestEsFestivo:
    def test_anio_nuevo_es_festivo(self):
        assert fc.es_festivo_colombiano(date(2026, 1, 1)) is True

    def test_dia_cualquiera_no_festivo(self):
        assert fc.es_festivo_colombiano(date(2026, 2, 17)) is False


class TestDiasHabilesEntreFechas:
    def test_semana_lun_vie_con_festivo_reyes(self):
        # 2026-01-12 (lunes, festivo Reyes Ley Emiliani) a 2026-01-16 (viernes)
        # Hábiles: mar 13, mie 14, jue 15, vie 16 → 4
        n = fc.contar_dias_habiles_entre_fechas(date(2026, 1, 12), date(2026, 1, 16))
        assert n == 4

    def test_semana_sin_festivo(self):
        # 2026-01-19 (lunes) a 2026-01-23 (viernes) — sin festivos → 5
        n = fc.contar_dias_habiles_entre_fechas(date(2026, 1, 19), date(2026, 1, 23))
        assert n == 5

    def test_excluye_festivos(self):
        # 2026-01-05 (lunes) a 2026-01-12 (lunes) — lunes 12 es Reyes
        # Hábiles: lun 5, mar 6, mie 7, jue 8, vie 9 → 5
        n = fc.contar_dias_habiles_entre_fechas(date(2026, 1, 5), date(2026, 1, 12))
        assert n == 5
