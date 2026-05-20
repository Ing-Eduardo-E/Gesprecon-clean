"""
F4.4 — Tests unitarios PUROS del motor de prestaciones sociales.

Esta suite NO requiere base de datos ni configuración de Django. Importa
únicamente las funciones puras de ``apps.nomina.domain.calculos_prestaciones``
y verifica las reglas legales de prestaciones del sector público colombiano:

  - Decreto Ley 1045/1978 (cesantías, prima vacaciones, prima navidad)
  - Decreto Ley 1042/1978 Art. 59 (prima de servicios)
  - Decreto 330/2018 (prima navidad, bonificación recreación)
  - Decreto 473/2022 + Decreto 620/2025 (bonificación servicios)
  - Ley 50/1990 Art. 99 (intereses sobre cesantías)
  - Ley 1071/2006 (anticipos de cesantías)

Ejecución:

    pytest apps/nomina/tests/unit/test_f44_prestaciones_puras.py -v

Hito: F4.4 — Auditoría del módulo de prestaciones sociales.
"""
from datetime import date
from decimal import Decimal

import pytest

from apps.nomina.domain.calculos_prestaciones import (
    TipoLiquidacion,
    TipoPrestacion,
    calcular_anticipo_cesantias,
    calcular_bonificacion_recreacion,
    calcular_bonificacion_recreacion_proporcional,
    calcular_bonificacion_servicios,
    calcular_bonificacion_servicios_proporcional,
    calcular_cesantias_definitivas,
    calcular_cesantias_proporcional,
    calcular_dias_periodo,
    calcular_dias_vacaciones_pendientes,
    calcular_doceavas_prestaciones,
    calcular_indemnizacion_vacaciones_publica,
    calcular_intereses_cesantias,
    calcular_intereses_cesantias_proporcional,
    calcular_liquidacion_definitiva,
    calcular_periodo_prima_servicios_publico,
    calcular_prima_navidad,
    calcular_prima_navidad_proporcional,
    calcular_prima_servicios,
    calcular_prima_servicios_proporcional,
    calcular_prima_vacaciones,
    calcular_prima_vacaciones_proporcional,
    calcular_salario_promedio,
    calcular_vacaciones,
    redondear_al_100,
)

# Constantes legales de referencia para 2025
SMLMV_2025 = Decimal('1423500')
AUX_TPTE_2025 = Decimal('200000')
UMBRAL_BONIF_2025 = Decimal('2774076')  # Decreto 620/2025


# ═══════════════════════════════════════════════════════════════════
# 1. Utilidades de redondeo y días
# ═══════════════════════════════════════════════════════════════════

class TestRedondeoYDias:
    """Funciones auxiliares: ``redondear_al_100`` y ``calcular_dias_periodo``."""

    def test_redondear_al_100_redondeo_inferior(self):
        assert redondear_al_100(Decimal('154249')) == Decimal('154200')

    def test_redondear_al_100_redondeo_superior(self):
        assert redondear_al_100(Decimal('154250')) == Decimal('154300')

    def test_redondear_al_100_multiplo_exacto(self):
        assert redondear_al_100(Decimal('150000')) == Decimal('150000')

    def test_redondear_al_100_cero(self):
        assert redondear_al_100(Decimal('0')) == Decimal('0')

    def test_dias_periodo_anio_completo(self):
        # 1-ene a 31-dic = 360 días + 1 (incluye ambos extremos)
        dias = calcular_dias_periodo(date(2025, 1, 1), date(2025, 12, 30))
        assert dias == 360

    def test_dias_periodo_mes_completo(self):
        dias = calcular_dias_periodo(date(2025, 6, 1), date(2025, 6, 30))
        assert dias == 30

    def test_dias_periodo_fecha_inicio_mayor_lanza_error(self):
        with pytest.raises(ValueError, match="fecha fin no puede ser menor"):
            calcular_dias_periodo(date(2025, 12, 31), date(2025, 1, 1))

    def test_dias_periodo_mismo_dia(self):
        # Mismo día → 1 día (Decreto 1045 cuenta ambos extremos)
        dias = calcular_dias_periodo(date(2025, 6, 15), date(2025, 6, 15))
        assert dias == 1


# ═══════════════════════════════════════════════════════════════════
# 2. Doceavas con efecto cascada (Dec. 1045/1978)
# ═══════════════════════════════════════════════════════════════════

class TestDoceavasCascada:
    """Doceavas en cascada — punto único de cálculo."""

    def test_doceavas_nivel_bajo_50pct(self):
        """Empleado con SMLMV usa 50% en bonificación servicios."""
        r = calcular_doceavas_prestaciones(
            salario_base=SMLMV_2025,
            auxilio_transporte=AUX_TPTE_2025,
            smlmv=SMLMV_2025,
            umbral_bonificacion_servicios=UMBRAL_BONIF_2025,
        )
        assert r['es_nivel_alto'] is False
        assert r['factor_bonificacion'] == Decimal('0.50')
        # 1 423 500 × 0.50 / 12 = 59 312.50
        assert r['doceava_bonificacion'] == Decimal('1423500') * Decimal('0.50') / 12

    def test_doceavas_nivel_alto_35pct(self):
        """Empleado > umbral usa 35% en bonificación."""
        r = calcular_doceavas_prestaciones(
            salario_base=Decimal('5000000'),
            auxilio_transporte=Decimal('0'),
            smlmv=SMLMV_2025,
            umbral_bonificacion_servicios=UMBRAL_BONIF_2025,
        )
        assert r['es_nivel_alto'] is True
        assert r['factor_bonificacion'] == Decimal('0.35')

    def test_doceavas_orden_cascada(self):
        """Cada doceava se suma a la siguiente — efecto cascada."""
        r = calcular_doceavas_prestaciones(
            salario_base=SMLMV_2025,
            auxilio_transporte=AUX_TPTE_2025,
            smlmv=SMLMV_2025,
            umbral_bonificacion_servicios=UMBRAL_BONIF_2025,
        )
        # Cada doceava debe ser estrictamente positiva
        assert r['doceava_bonificacion'] > 0
        assert r['doceava_prima_servicios'] > 0
        assert r['doceava_prima_vacaciones'] > 0
        assert r['doceava_prima_navidad'] > 0
        # Por construcción, prima_navidad incluye más términos → mayor que prima_vacaciones
        assert r['doceava_prima_navidad'] > r['doceava_prima_vacaciones']

    def test_doceavas_sin_umbral_usa_2_smlmv(self):
        """Si no se pasa umbral, usa 2×SMLMV como referencia (compatibilidad)."""
        # 2 × SMLMV = 2 847 000 → 2 500 000 está por debajo → nivel bajo
        r = calcular_doceavas_prestaciones(
            salario_base=Decimal('2500000'),
            auxilio_transporte=Decimal('0'),
            smlmv=SMLMV_2025,
            umbral_bonificacion_servicios=Decimal('0'),
        )
        assert r['es_nivel_alto'] is False

    def test_doceavas_umbral_priorizado_sobre_smlmv(self):
        """El umbral pasado explícitamente prevalece sobre 2×SMLMV."""
        # Salario 3 000 000: < 2×SMLMV (2 847 000... espera, no, está arriba)
        # Usar umbral pequeño: 1 000 000 → siempre nivel alto
        r = calcular_doceavas_prestaciones(
            salario_base=Decimal('1500000'),
            auxilio_transporte=Decimal('0'),
            smlmv=SMLMV_2025,
            umbral_bonificacion_servicios=Decimal('1000000'),
        )
        assert r['es_nivel_alto'] is True


# ═══════════════════════════════════════════════════════════════════
# 3. Funciones proporcionales individuales
# ═══════════════════════════════════════════════════════════════════

class TestPrestacionesProporcionales:
    """Cálculo proporcional al período de cada prestación."""

    def test_bonificacion_servicios_proporcional_50pct(self):
        # 2 000 000 × 0.50 × 180 / 360 = 500 000
        valor = calcular_bonificacion_servicios_proporcional(
            salario_base=Decimal('2000000'),
            otros_factores_salariales=Decimal('0'),
            es_nivel_alto=False,
            dias_periodo=180,
        )
        assert valor == Decimal('500000')

    def test_bonificacion_servicios_proporcional_35pct(self):
        # 4 000 000 × 0.35 × 360 / 360 = 1 400 000
        valor = calcular_bonificacion_servicios_proporcional(
            salario_base=Decimal('4000000'),
            otros_factores_salariales=Decimal('0'),
            es_nivel_alto=True,
            dias_periodo=360,
        )
        assert valor == Decimal('1400000')

    def test_bonificacion_recreacion_proporcional(self):
        # base × 2 × dias / (30 × 360)  → 1 800 000 × 2 × 360 / 10 800 = 120 000
        valor = calcular_bonificacion_recreacion_proporcional(
            base_prima_vacaciones=Decimal('1800000'),
            dias_periodo=360,
        )
        assert valor == Decimal('120000')

    def test_prima_vacaciones_proporcional_ano_completo(self):
        # (1 423 500 + 200 000) × 15 / 30 = 811 750
        valor = calcular_prima_vacaciones_proporcional(
            salario_base=SMLMV_2025,
            auxilio_transporte=AUX_TPTE_2025,
            doceava_bonificacion=Decimal('0'),
            doceava_prima_servicios=Decimal('0'),
            dias_periodo=360,
        )
        assert valor == Decimal('811750')

    def test_prima_navidad_proporcional_ano_completo(self):
        # Base × 360 / 360 = base
        valor = calcular_prima_navidad_proporcional(
            salario_base=SMLMV_2025,
            otros_factores_salariales=AUX_TPTE_2025,
            doceava_bonificacion=Decimal('0'),
            doceava_prima_servicios=Decimal('0'),
            doceava_prima_vacaciones=Decimal('0'),
            dias_periodo=360,
        )
        assert valor == SMLMV_2025 + AUX_TPTE_2025

    def test_prima_servicios_proporcional_ano_completo(self):
        # (S + AT) × 15 / 30 = 15 días → para SMLMV+AT = 811 750
        valor = calcular_prima_servicios_proporcional(
            salario_base=SMLMV_2025,
            auxilio_transporte=AUX_TPTE_2025,
            otros_factores_salariales=Decimal('0'),
            doceava_bonificacion=Decimal('0'),
            dias_periodo=360,
        )
        assert valor == Decimal('811750')

    def test_cesantias_proporcional_ano_completo(self):
        # Sin doceavas: (S + AT) × 360 / 360 = 1 623 500
        valor = calcular_cesantias_proporcional(
            salario_base=SMLMV_2025,
            auxilio_transporte=AUX_TPTE_2025,
            otros_factores_salariales=Decimal('0'),
            doceava_bonificacion=Decimal('0'),
            doceava_prima_servicios=Decimal('0'),
            doceava_prima_vacaciones=Decimal('0'),
            doceava_prima_navidad=Decimal('0'),
            dias_periodo=360,
        )
        assert valor == Decimal('1623500')

    def test_intereses_cesantias_proporcional_12pct_anual(self):
        # 1 000 000 × 360 × 0.12 / 360 = 120 000
        valor = calcular_intereses_cesantias_proporcional(
            cesantias=Decimal('1000000'),
            dias_periodo=360,
        )
        assert valor == Decimal('120000')

    def test_intereses_cesantias_proporcional_medio_ano(self):
        # 1 000 000 × 180 × 0.12 / 360 = 60 000
        valor = calcular_intereses_cesantias_proporcional(
            cesantias=Decimal('1000000'),
            dias_periodo=180,
        )
        assert valor == Decimal('60000')


# ═══════════════════════════════════════════════════════════════════
# 4. Funciones de cálculo completo (pago)
# ═══════════════════════════════════════════════════════════════════

class TestPrestacionesCompletas:
    """Cálculo de prestación con detalle de fórmula."""

    def test_cesantias_definitivas_estructura(self):
        r = calcular_cesantias_definitivas(
            salario_promedio=Decimal('2000000'),
            auxilio_transporte=Decimal('200000'),
            dias_trabajados=360,
            otros_factores_salariales=Decimal('0'),
        )
        assert r['tipo'] == TipoPrestacion.CESANTIAS
        assert r['dias_trabajados'] == 360
        # (2 000 000 + 200 000) × 360 / 360 = 2 200 000 → redondeado al 100 → 2 200 000
        assert r['valor'] == Decimal('2200000')
        assert 'formula' in r

    def test_intereses_cesantias_12pct(self):
        r = calcular_intereses_cesantias(
            cesantias_acumuladas=Decimal('2200000'),
            dias_periodo=360,
        )
        assert r['tipo'] == TipoPrestacion.INTERESES_CESANTIAS
        assert r['tasa'] == Decimal('0.12')
        # 2 200 000 × 0.12 = 264 000
        assert r['valor'] == Decimal('264000')

    def test_prima_servicios_publico_formula(self):
        """Sector público: 15 días / 360 = (base × dias) / 720."""
        r = calcular_prima_servicios(
            salario_base=SMLMV_2025,
            auxilio_transporte=AUX_TPTE_2025,
            dias_periodo=360,
            sector='publico',
        )
        assert r['sector'] == 'publico'
        # (1 423 500 + 200 000) × 360 × 15 / 10 800 = 811 750
        assert r['valor'] == Decimal('811800')  # redondeado al 100

    def test_prima_navidad_30_dias(self):
        """Prima de navidad = 1 mes de salario por año."""
        r = calcular_prima_navidad(
            salario_base=SMLMV_2025,
            otros_factores_salariales=Decimal('0'),
            dias_anio=360,
        )
        # 1 423 500 × 360 / 360 = 1 423 500
        assert r['valor'] == Decimal('1423500')

    def test_prima_vacaciones_15_dias(self):
        r = calcular_prima_vacaciones(
            salario_base=SMLMV_2025,
            auxilio_transporte=AUX_TPTE_2025,
            dias_anio=360,
        )
        # (1 423 500 + 200 000) × 360 × 15 / 10 800 = 811 750 → 811 800
        assert r['valor'] == Decimal('811800')

    def test_bonificacion_servicios_50pct_si_bajo_umbral(self):
        r = calcular_bonificacion_servicios(
            salario_base=Decimal('2000000'),
            otros_factores_salariales=Decimal('0'),
            dias_anio=360,
            umbral_50pct=UMBRAL_BONIF_2025,
        )
        assert r['nivel_salarial'] == 'bajo'
        assert r['porcentaje'] == Decimal('0.50')
        # 2 000 000 × 0.50 = 1 000 000
        assert r['valor'] == Decimal('1000000')

    def test_bonificacion_servicios_35pct_si_sobre_umbral(self):
        r = calcular_bonificacion_servicios(
            salario_base=Decimal('5000000'),
            otros_factores_salariales=Decimal('0'),
            dias_anio=360,
            umbral_50pct=UMBRAL_BONIF_2025,
        )
        assert r['nivel_salarial'] == 'alto'
        assert r['porcentaje'] == Decimal('0.35')

    def test_bonificacion_servicios_requiere_umbral_explicito(self):
        with pytest.raises(ValueError, match='umbral_50pct'):
            calcular_bonificacion_servicios(
                salario_base=SMLMV_2025,
                otros_factores_salariales=Decimal('0'),
                dias_anio=360,
                umbral_50pct=None,
            )

    def test_bonificacion_recreacion_2_dias(self):
        r = calcular_bonificacion_recreacion(
            salario_base=Decimal('1800000'),
            auxilio_transporte=Decimal('0'),
            dias_anio=360,
        )
        # 1 800 000 × 360 × 2 / 10 800 = 120 000
        assert r['valor'] == Decimal('120000')

    def test_vacaciones_disfrute(self):
        r = calcular_vacaciones(
            salario_base=Decimal('1800000'),
            dias_pendientes=15,
            tipo='disfrute',
        )
        # 1 800 000 × 15 / 30 = 900 000
        assert r['valor'] == Decimal('900000')
        assert r['tipo_liquidacion'] == 'disfrute'

    def test_vacaciones_compensacion(self):
        r = calcular_vacaciones(
            salario_base=SMLMV_2025,
            dias_pendientes=15,
            tipo='compensacion',
        )
        assert r['tipo_liquidacion'] == 'compensacion'
        assert r['valor'] > 0


# ═══════════════════════════════════════════════════════════════════
# 5. Prima de servicios sector público (Dec. 1042 Art. 59)
# ═══════════════════════════════════════════════════════════════════

class TestPeriodoPrimaServiciosPublico:
    """Período 1-jul (año anterior) → 30-jun (año actual)."""

    def test_periodo_estandar_jul_jun(self):
        ini, fin, dias = calcular_periodo_prima_servicios_publico(
            fecha_referencia=date(2025, 7, 15),
            fecha_ingreso=date(2020, 1, 1),
        )
        assert ini == date(2024, 7, 1)
        assert fin == date(2025, 6, 30)
        assert dias == 360  # año laboral completo

    def test_periodo_ingreso_durante_el_periodo(self):
        """Empleado que ingresó después de 1-jul recibe proporcional."""
        ini, fin, dias = calcular_periodo_prima_servicios_publico(
            fecha_referencia=date(2025, 7, 15),
            fecha_ingreso=date(2025, 1, 1),
        )
        assert ini == date(2025, 1, 1)
        assert fin == date(2025, 6, 30)
        assert dias == 180  # medio año

    def test_periodo_con_retiro(self):
        """Si retiro < 30-jun, el período se corta en la fecha de retiro."""
        ini, fin, dias = calcular_periodo_prima_servicios_publico(
            fecha_referencia=date(2025, 7, 15),
            fecha_ingreso=date(2020, 1, 1),
            fecha_retiro=date(2025, 3, 31),
        )
        assert fin == date(2025, 3, 31)
        assert dias > 0
        assert dias < 360


# ═══════════════════════════════════════════════════════════════════
# 6. Salario promedio ponderado
# ═══════════════════════════════════════════════════════════════════

class TestSalarioPromedio:

    def test_salario_unico_periodo(self):
        historial = [{
            'fecha_inicio': date(2025, 1, 1),
            'fecha_fin': date(2025, 12, 30),
            'salario_base': Decimal('2000000'),
        }]
        promedio = calcular_salario_promedio(
            historial, date(2025, 1, 1), date(2025, 12, 30)
        )
        assert promedio == Decimal('2000000')

    def test_salario_dos_periodos_iguales(self):
        """Mismo número de días en ambos salarios → promedio aritmético."""
        historial = [
            {
                'fecha_inicio': date(2025, 1, 1),
                'fecha_fin': date(2025, 6, 30),
                'salario_base': Decimal('2000000'),
            },
            {
                'fecha_inicio': date(2025, 7, 1),
                'fecha_fin': date(2025, 12, 30),
                'salario_base': Decimal('2400000'),
            },
        ]
        promedio = calcular_salario_promedio(
            historial, date(2025, 1, 1), date(2025, 12, 30)
        )
        # Aproximadamente (2 000 000 + 2 400 000) / 2 = 2 200 000
        assert abs(promedio - Decimal('2200000')) < Decimal('15000')

    def test_salario_sin_historial(self):
        promedio = calcular_salario_promedio(
            [], date(2025, 1, 1), date(2025, 12, 30)
        )
        assert promedio == Decimal('0')


# ═══════════════════════════════════════════════════════════════════
# 7. Indemnización vacaciones sector público (DAFP)
# ═══════════════════════════════════════════════════════════════════

class TestIndemnizacionVacaciones:

    def test_indemnizacion_minimo_15_dias(self):
        """Aun si calendario < 15, paga mínimo 15 días."""
        r = calcular_indemnizacion_vacaciones_publica(
            salario_base=SMLMV_2025,
            fecha_inicio_vacaciones=date(2026, 3, 10),
            fecha_aniversario=date(2026, 3, 16),  # 6 días calendario
        )
        assert r['dias_calendario'] == 6
        assert r['dias_a_pagar'] == 15
        assert r['dias_extra'] == 0

    def test_indemnizacion_paga_dias_calendario(self):
        """Si calendario > 15, paga calendario completo."""
        r = calcular_indemnizacion_vacaciones_publica(
            salario_base=SMLMV_2025,
            fecha_inicio_vacaciones=date(2026, 2, 23),
            fecha_aniversario=date(2026, 3, 16),  # 21 días calendario
        )
        assert r['dias_calendario'] == 21
        assert r['dias_a_pagar'] == 21
        assert r['dias_extra'] == 6

    def test_indemnizacion_aniversario_anterior_lanza_error(self):
        with pytest.raises(ValueError):
            calcular_indemnizacion_vacaciones_publica(
                salario_base=SMLMV_2025,
                fecha_inicio_vacaciones=date(2026, 3, 20),
                fecha_aniversario=date(2026, 3, 16),
            )


# ═══════════════════════════════════════════════════════════════════
# 8. Días de vacaciones causadas vs pendientes
# ═══════════════════════════════════════════════════════════════════

class TestDiasVacacionesPendientes:

    def test_15_dias_por_anio(self):
        r = calcular_dias_vacaciones_pendientes(
            fecha_ingreso=date(2024, 1, 1),
            fecha_corte=date(2024, 12, 30),
            dias_disfrutados=0,
        )
        assert r['dias_causados'] == 15
        assert r['dias_pendientes'] == 15

    def test_resta_dias_disfrutados(self):
        r = calcular_dias_vacaciones_pendientes(
            fecha_ingreso=date(2024, 1, 1),
            fecha_corte=date(2024, 12, 30),
            dias_disfrutados=10,
        )
        assert r['dias_pendientes'] == 5

    def test_pendientes_no_negativos(self):
        """Si se disfrutaron más de los causados, pendientes = 0."""
        r = calcular_dias_vacaciones_pendientes(
            fecha_ingreso=date(2024, 1, 1),
            fecha_corte=date(2024, 6, 30),  # solo 6 meses
            dias_disfrutados=15,  # ya disfrutó más de lo causado
        )
        assert r['dias_pendientes'] == 0


# ═══════════════════════════════════════════════════════════════════
# 9. Anticipo de cesantías (Ley 1071/2006)
# ═══════════════════════════════════════════════════════════════════

class TestAnticipoCesantias:

    def test_anticipo_vivienda_50pct(self):
        r = calcular_anticipo_cesantias(
            cesantias_acumuladas=Decimal('2000000'),
            porcentaje_solicitado=Decimal('50'),
            motivo='vivienda',
        )
        assert r['tipo'] == TipoLiquidacion.ANTICIPO
        assert r['valor_anticipo'] == Decimal('1000000')
        assert r['cesantias_restantes'] == Decimal('1000000')

    def test_anticipo_educacion_100pct(self):
        r = calcular_anticipo_cesantias(
            cesantias_acumuladas=Decimal('2000000'),
            porcentaje_solicitado=Decimal('100'),
            motivo='educacion',
        )
        assert r['valor_anticipo'] == Decimal('2000000')
        assert r['cesantias_restantes'] == Decimal('0')

    def test_anticipo_motivo_invalido(self):
        with pytest.raises(ValueError, match='Motivo inválido'):
            calcular_anticipo_cesantias(
                cesantias_acumuladas=Decimal('2000000'),
                porcentaje_solicitado=Decimal('50'),
                motivo='viaje',
            )

    def test_anticipo_porcentaje_invalido(self):
        with pytest.raises(ValueError, match='porcentaje'):
            calcular_anticipo_cesantias(
                cesantias_acumuladas=Decimal('2000000'),
                porcentaje_solicitado=Decimal('0'),
                motivo='vivienda',
            )
        with pytest.raises(ValueError, match='porcentaje'):
            calcular_anticipo_cesantias(
                cesantias_acumuladas=Decimal('2000000'),
                porcentaje_solicitado=Decimal('150'),
                motivo='vivienda',
            )


# ═══════════════════════════════════════════════════════════════════
# 10. Liquidación definitiva (orquestación completa)
# ═══════════════════════════════════════════════════════════════════

class TestLiquidacionDefinitiva:
    """``calcular_liquidacion_definitiva`` orquesta los 8 conceptos."""

    def _empleado(self, **overrides):
        base = {
            'fecha_ingreso': date(2020, 1, 1),
            'salario_base': SMLMV_2025,
            'auxilio_transporte': AUX_TPTE_2025,
            'otros_factores_salariales': Decimal('0'),
            'tipo_salario': 'ordinario',
            'smlmv': SMLMV_2025,
            'umbral_bonificacion_servicios': UMBRAL_BONIF_2025,
            'dias_vacaciones_disfrutadas': 0,
        }
        base.update(overrides)
        return base

    def test_estructura_completa(self):
        r = calcular_liquidacion_definitiva(
            empleado=self._empleado(),
            fecha_retiro=date(2025, 12, 30),
            motivo_retiro='renuncia',
        )
        # Debe contener los 8 conceptos
        esperados = {
            'bonificacion_servicios', 'prima_servicios', 'prima_vacaciones',
            'prima_navidad', 'vacaciones', 'cesantias', 'intereses_cesantias',
            'bonificacion_recreacion',
        }
        assert esperados.issubset(r['prestaciones'].keys())
        assert r['total_liquidacion'] > 0

    def test_smlmv_requerido(self):
        """``smlmv`` es obligatorio en el dict de empleado."""
        emp = self._empleado()
        del emp['smlmv']
        with pytest.raises(ValueError, match='smlmv'):
            calcular_liquidacion_definitiva(
                empleado=emp,
                fecha_retiro=date(2025, 12, 30),
                motivo_retiro='renuncia',
            )

    def test_salario_integral_solo_vacaciones(self):
        """Salario integral: solo se liquidan vacaciones compensadas."""
        r = calcular_liquidacion_definitiva(
            empleado=self._empleado(
                tipo_salario='integral',
                salario_base=Decimal('14000000'),  # >13 SMLMV
            ),
            fecha_retiro=date(2025, 12, 30),
            motivo_retiro='renuncia',
        )
        assert list(r['prestaciones'].keys()) == ['vacaciones']
        assert r['total_liquidacion'] == r['prestaciones']['vacaciones']['valor']

    def test_total_es_suma_de_conceptos(self):
        r = calcular_liquidacion_definitiva(
            empleado=self._empleado(),
            fecha_retiro=date(2025, 12, 30),
            motivo_retiro='renuncia',
        )
        suma = sum(p['valor'] for p in r['prestaciones'].values())
        assert r['total_liquidacion'] == suma

    def test_cesantias_acumulan_desde_ingreso(self):
        """Cesantías toman ``dias_trabajados_total`` desde fecha_ingreso."""
        r = calcular_liquidacion_definitiva(
            empleado=self._empleado(fecha_ingreso=date(2020, 1, 1)),
            fecha_retiro=date(2025, 12, 30),
            motivo_retiro='renuncia',
        )
        # ≈ 6 años × 360 días = 2160 días
        assert r['dias_trabajados_total'] >= 2100

    def test_intereses_proporcionales_al_anio_actual(self):
        """Intereses de cesantías usan SOLO los días del año actual."""
        r = calcular_liquidacion_definitiva(
            empleado=self._empleado(),
            fecha_retiro=date(2025, 6, 30),
            motivo_retiro='renuncia',
        )
        # dias_anio_actual ≈ 180
        assert r['dias_anio_actual'] <= 180
        # intereses están entre 0 y 12% sobre cesantías
        intereses = r['prestaciones']['intereses_cesantias']['valor']
        assert intereses > 0
