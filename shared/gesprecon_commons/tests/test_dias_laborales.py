"""Tests de días laborales y cronogramas."""

from datetime import date
from decimal import Decimal

from gesprecon_commons import (
    CONFIG_DEFAULT_DIAS_LABORALES,
    CONFIGURACIONES_HORARIO,
    ajustar_a_dia_laboral,
    calcular_dias_trabajados_mes,
    calcular_fecha_pago_rango,
    es_dia_laboral,
    generar_cronograma_inteligente,
    generar_fechas_cronograma,
    obtener_resumen_dias_laborales,
    obtener_ultimo_dia_mes,
    obtener_ultimos_dias_habiles_mes,
)


class TestEsDiaLaboral:
    def test_lunes_no_festivo(self):
        assert es_dia_laboral(date(2026, 1, 26)) is True

    def test_sabado_default_lun_vie(self):
        assert es_dia_laboral(date(2026, 1, 10)) is False

    def test_sabado_con_lun_sab(self):
        assert es_dia_laboral(date(2026, 1, 10), CONFIGURACIONES_HORARIO["LUN_SAB"]) is True

    def test_festivo_no_es_laboral(self):
        assert es_dia_laboral(date(2026, 1, 1)) is False

    def test_skip_festivos(self):
        # con verificar_festivos=False, año nuevo (jueves) sería laboral
        assert es_dia_laboral(date(2026, 1, 1), verificar_festivos=False) is True


class TestAjustarADiaLaboral:
    def test_siguiente_desde_sabado_salta_festivo(self):
        # 2026-01-10 sábado → lunes 12 es Reyes (festivo) → martes 13
        assert ajustar_a_dia_laboral(date(2026, 1, 10)) == date(2026, 1, 13)

    def test_anterior_desde_domingo(self):
        assert ajustar_a_dia_laboral(date(2026, 1, 11), direccion="anterior") == date(2026, 1, 9)


class TestUltimoDiaMes:
    def test_enero(self):
        assert obtener_ultimo_dia_mes(2026, 1) == 31

    def test_febrero_no_bisiesto(self):
        assert obtener_ultimo_dia_mes(2026, 2) == 28

    def test_febrero_bisiesto(self):
        assert obtener_ultimo_dia_mes(2024, 2) == 29

    def test_diciembre(self):
        assert obtener_ultimo_dia_mes(2026, 12) == 31


class TestCalcularFechaPagoRango:
    def test_rango_normal(self):
        # En enero 2026 entre 25-30: el 26 es lunes hábil
        fecha = calcular_fecha_pago_rango(2026, 1, 25, 30)
        assert fecha.day >= 25 and fecha.day <= 30
        assert es_dia_laboral(fecha)

    def test_nunca_pasa_al_mes_siguiente(self):
        fecha = calcular_fecha_pago_rango(2026, 1, 25, 31)
        assert fecha.month == 1


class TestUltimosDiasHabilesMes:
    def test_dos_dias(self):
        dias = obtener_ultimos_dias_habiles_mes(2026, 1, cantidad_dias=2)
        assert len(dias) == 2
        assert all(es_dia_laboral(d) for d in dias)
        assert dias[0] > dias[1]  # del más reciente al más antiguo


class TestGenerarFechasCronograma:
    def test_mensual_3_cuotas(self):
        cronograma = generar_fechas_cronograma(date(2026, 1, 15), 3, "MENSUAL")
        assert len(cronograma) == 3
        assert cronograma[0]["mes"] == 2
        assert cronograma[1]["mes"] == 3
        assert cronograma[2]["mes"] == 4

    def test_unico_pago(self):
        cronograma = generar_fechas_cronograma(date(2026, 5, 10), 1, "UNICO_PAGO")
        assert len(cronograma) == 1
        assert cronograma[0]["mes"] == 5


class TestCalcularDiasTrabajadosMes:
    def test_inicio_dia_1_es_mes_completo(self):
        dt, dm, es_completo = calcular_dias_trabajados_mes(date(2026, 3, 1), 2026, 3)
        assert es_completo is True
        assert dt == dm == 31

    def test_inicio_dia_3_es_mes_completo(self):
        dt, dm, es_completo = calcular_dias_trabajados_mes(date(2026, 3, 3), 2026, 3)
        assert es_completo is True
        assert dt == 31

    def test_inicio_dia_15_proporcional(self):
        dt, dm, es_completo = calcular_dias_trabajados_mes(date(2026, 3, 15), 2026, 3)
        assert es_completo is False
        assert dt == 17  # 31 - 15 + 1
        assert dm == 31


class TestGenerarCronogramaInteligente:
    def test_contrato_3_meses_mensual_simple(self):
        cuotas = generar_cronograma_inteligente(
            fecha_contrato=date(2026, 3, 1),
            duracion_meses=3,
            valor_total=Decimal("3000000"),
            vigencia_fiscal=2026,
        )
        # 3 cuotas porque inicio el día 1 → primer mes completo
        assert len(cuotas) == 3
        total = sum((c["valor_cuota"] for c in cuotas), Decimal("0"))
        assert total == Decimal("3000000")

    def test_anticipo_genera_cuota_extra(self):
        cuotas = generar_cronograma_inteligente(
            fecha_contrato=date(2026, 3, 1),
            duracion_meses=3,
            valor_total=Decimal("3000000"),
            vigencia_fiscal=2026,
            tiene_anticipo=True,
            valor_anticipo=Decimal("300000"),
        )
        # 1 anticipo + 3 cuotas
        assert len(cuotas) == 4
        assert cuotas[0]["descripcion"] == "Anticipo"
        total = sum((c["valor_cuota"] for c in cuotas), Decimal("0"))
        assert total == Decimal("3000000")

    def test_no_pasa_de_vigencia(self):
        cuotas = generar_cronograma_inteligente(
            fecha_contrato=date(2026, 10, 1),
            duracion_meses=6,
            valor_total=Decimal("6000000"),
            vigencia_fiscal=2026,
        )
        # Aunque duración pide 6 meses, todas las cuotas deben caer ≤ dic 2026
        for c in cuotas:
            assert c["fecha_pago"].year <= 2026
            assert c["fecha_pago"].month <= 12


class TestObtenerResumen:
    def test_lun_vie(self):
        assert obtener_resumen_dias_laborales(CONFIG_DEFAULT_DIAS_LABORALES) == "Lunes a Viernes"

    def test_lun_sab(self):
        assert (
            obtener_resumen_dias_laborales(CONFIGURACIONES_HORARIO["LUN_SAB"]) == "Lunes a Sábado"
        )

    def test_ningun_dia(self):
        assert obtener_resumen_dias_laborales({"lunes": False}) == "Ningún día configurado"
