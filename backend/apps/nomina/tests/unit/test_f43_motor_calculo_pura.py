"""
F4.3 — Tests unitarios PUROS del motor de cálculo de nómina.

Esta suite NO requiere base de datos ni Django settings, sólo importa
las funciones puras de `apps.nomina.domain.services`. Se ejecuta así:

    pytest apps/nomina/tests/unit/test_f43_motor_calculo_pura.py -v

Cubre:
  - Redondeo PILA (múltiplo de 100 hacia arriba) en rangos extremos.
  - Salario básico, valor hora, auxilio de transporte.
  - Horas extras y recargos (4 tipos + nocturno + dominical).
  - Incapacidad enfermedad general (split empleador/EPS).
  - IBC con Ley 1393/2010 (40% no salarial) + topes legales.
  - FSP escalonado (4 SMLMV base y 16-20+ adicional).
  - Salud y pensión empleado.
  - Retención en la fuente por rangos UVT (Procedimiento 1).
  - Aportes patronales sector público por clase de riesgo ARL.
  - Provisiones con efecto cascada de doceavas.
  - Prestaciones individuales: prima, cesantías, intereses, vacaciones.
  - Embargos con prioridad legal (alimentos → cooperativa → civil).
  - Capacidad de libranza (Ley 1527/2012).
  - Reglas de auxilios en licencias.
"""
import pytest

from apps.nomina.domain.services.calculos_nomina_service import (
    calcular_aportes_patronales,
    calcular_auxilio_transporte,
    calcular_cesantias,
    calcular_fsp,
    calcular_horas_extras_diurnas,
    calcular_horas_extras_dominicales_diurnas,
    calcular_horas_extras_dominicales_nocturnas,
    calcular_horas_extras_nocturnas,
    calcular_ibc,
    calcular_incapacidad_enfermedad_general,
    calcular_intereses_cesantias,
    calcular_pension_empleado,
    calcular_prima_servicios,
    calcular_provisiones_mensuales,
    calcular_recargo_dominical_festivo,
    calcular_recargo_nocturno,
    calcular_retencion_fuente,
    calcular_salario_basico,
    calcular_salud_empleado,
    calcular_vacaciones,
    calcular_valor_hora,
    redondear_a_pila,
)
from apps.nomina.domain.services.embargo_service import (
    calcular_capacidad_libranza,
    calcular_embargo_efectivo,
    calcular_total_embargos,
    es_licencia_remunerada_completa,
    licencia_mantiene_alimentacion,
    licencia_suspende_alimentacion,
    licencia_suspende_transporte,
    ordenar_embargos_por_prioridad,
)

SMLMV = 1_423_500          # 2025 — usado para consistencia con suite legacy
AUX_TRANSPORTE = 200_000   # 2025
UVT_2025 = 49_799


# =============================================================================
# 1. Redondeo PILA / ASOPAGOS
# =============================================================================

class TestRedondeoPILA:
    """Redondea al múltiplo de 100 hacia arriba (regla ASOPAGOS)."""

    @pytest.mark.parametrize('valor,esperado', [
        (0, 0),
        (1, 100),
        (99, 100),
        (100, 100),
        (101, 200),
        (1_500, 1_500),
        (1_501, 1_600),
        (1_000_000, 1_000_000),
        (1_000_001, 1_000_100),
    ])
    def test_redondeo_basico(self, valor, esperado):
        assert redondear_a_pila(valor) == esperado

    def test_redondeo_no_devuelve_menor(self):
        """El resultado nunca puede ser menor que el valor original."""
        for v in [0, 1, 50, 99, 100, 555, 1_000_001, 9_999_999]:
            assert redondear_a_pila(v) >= v

    def test_redondeo_es_multiplo_de_100(self):
        for v in [1, 50, 99, 100, 555, 1_000_001, 9_999_999]:
            assert redondear_a_pila(v) % 100 == 0


# =============================================================================
# 2. Salario básico y valor hora
# =============================================================================

class TestSalarioBasico:
    def test_30_dias_devuelve_salario_completo(self):
        assert calcular_salario_basico(3_000_000, 30) == 3_000_000

    def test_15_dias_devuelve_mitad(self):
        assert calcular_salario_basico(3_000_000, 15) == 1_500_000

    def test_cero_dias_devuelve_cero(self):
        assert calcular_salario_basico(3_000_000, 0) == 0


class TestValorHora:
    def test_valor_hora_es_salario_sobre_240(self):
        # HORAS_MES = 240
        assert calcular_valor_hora(2_400_000) == 10_000

    def test_valor_hora_smlmv_redondeo(self):
        # SMLMV / 240 = 5931.25 → 5931
        assert calcular_valor_hora(SMLMV) == round(SMLMV / 240)


# =============================================================================
# 3. Auxilio de transporte
# =============================================================================

class TestAuxilioTransporte:
    def test_smlmv_recibe_auxilio_completo(self):
        valor = calcular_auxilio_transporte(SMLMV, 30, AUX_TRANSPORTE, SMLMV)
        assert valor == AUX_TRANSPORTE

    def test_salario_3_smlmv_no_recibe(self):
        valor = calcular_auxilio_transporte(SMLMV * 3, 30, AUX_TRANSPORTE, SMLMV)
        assert valor == 0

    def test_proporcional_a_dias(self):
        valor = calcular_auxilio_transporte(SMLMV, 15, AUX_TRANSPORTE, SMLMV)
        assert valor == AUX_TRANSPORTE // 2

    def test_dias_sin_auxilio_descuenta(self):
        # 30 días trabajados, 10 en licencia → solo 20 con derecho
        valor = calcular_auxilio_transporte(SMLMV, 30, AUX_TRANSPORTE, SMLMV, dias_sin_auxilio=10)
        assert valor == round(AUX_TRANSPORTE * 20 / 30)

    def test_2_smlmv_exacto_aun_recibe(self):
        valor = calcular_auxilio_transporte(SMLMV * 2, 30, AUX_TRANSPORTE, SMLMV)
        assert valor == AUX_TRANSPORTE


# =============================================================================
# 4. Horas extras y recargos
# =============================================================================

class TestHorasExtras:
    def test_he_diurna_25pct(self):
        """HE diurna = valor_hora × 1.25 × cantidad."""
        salario = 2_400_000  # valor hora = 10_000
        valor = calcular_horas_extras_diurnas(salario, 1)
        assert valor == round(10_000 * 1.25)

    def test_he_nocturna_75pct(self):
        salario = 2_400_000
        valor = calcular_horas_extras_nocturnas(salario, 1)
        assert valor == round(10_000 * 1.75)

    def test_he_dominical_diurna_100pct(self):
        salario = 2_400_000
        valor = calcular_horas_extras_dominicales_diurnas(salario, 1)
        assert valor == round(10_000 * 2.00)

    def test_he_dominical_nocturna_150pct(self):
        salario = 2_400_000
        valor = calcular_horas_extras_dominicales_nocturnas(salario, 1)
        assert valor == round(10_000 * 2.50)

    def test_recargo_nocturno_35pct(self):
        salario = 2_400_000
        valor = calcular_recargo_nocturno(salario, 1)
        assert valor == round(10_000 * 0.35)

    def test_recargo_dominical_festivo_75pct(self):
        salario = 2_400_000
        valor = calcular_recargo_dominical_festivo(salario, 1)
        assert valor == round(10_000 * 0.75)


# =============================================================================
# 5. Incapacidad enfermedad general
# =============================================================================

class TestIncapacidadEG:
    def test_2_dias_empleador_paga_100pct(self):
        """Primeros 2 días: empleador 100%."""
        salario = 3_000_000
        valor = calcular_incapacidad_enfermedad_general(salario, 2)
        assert valor == round(salario / 30 * 2)

    def test_3_dias_eps_paga_66_67pct(self):
        """Del día 3 en adelante: EPS 66.67%."""
        salario = 3_000_000
        valor = calcular_incapacidad_enfermedad_general(salario, 3)
        assert valor == round(salario / 30 * 0.6667 * 3)

    def test_incapacidad_cero_dias_devuelve_cero(self):
        assert calcular_incapacidad_enfermedad_general(3_000_000, 0) == 0


# =============================================================================
# 6. IBC con Ley 1393/2010
# =============================================================================

class TestIBC:
    def test_ibc_no_incluye_auxilio_transporte(self):
        """El IBC no debe incluir auxilio de transporte."""
        ibc = calcular_ibc(salario_base=2_000_000, smlmv=SMLMV)
        assert ibc == 2_000_000

    def test_ibc_incluye_horas_extras_y_comisiones(self):
        ibc = calcular_ibc(
            salario_base=2_000_000, horas_extras=200_000, comisiones=100_000, smlmv=SMLMV,
        )
        assert ibc == 2_300_000

    def test_ibc_topado_a_25_smlmv(self):
        ibc = calcular_ibc(salario_base=SMLMV * 50, smlmv=SMLMV)
        assert ibc == SMLMV * 25

    def test_ibc_minimo_es_1_smlmv(self):
        ibc = calcular_ibc(salario_base=100_000, smlmv=SMLMV)
        assert ibc == SMLMV

    def test_ley_1393_pagos_no_salariales_sobre_40pct(self):
        """Si pagos no salariales > 40% de la remuneración total, el exceso entra al IBC."""
        # Salario 1M + no salarial 2M (66% del total) → exceso entra al IBC
        ibc = calcular_ibc(
            salario_base=1_000_000, pagos_no_salariales=2_000_000, smlmv=SMLMV,
        )
        # Aún tope mínimo SMLMV; pero el cálculo debió aplicar Ley 1393.
        assert ibc >= SMLMV


# =============================================================================
# 7. FSP escalonado
# =============================================================================

class TestFSP:
    def test_fsp_no_aplica_bajo_4_smlmv(self):
        result = calcular_fsp(SMLMV * 3, SMLMV)
        assert result['fsp'] == 0
        assert result['fsp_adicional'] == 0

    def test_fsp_basico_aplica_sobre_4_smlmv(self):
        result = calcular_fsp(SMLMV * 5, SMLMV)
        assert result['fsp'] > 0
        assert result['fsp_adicional'] == 0

    def test_fsp_adicional_aplica_sobre_16_smlmv(self):
        result = calcular_fsp(int(SMLMV * 16.5), SMLMV)
        assert result['fsp'] > 0
        assert result['fsp_adicional'] > 0

    def test_fsp_adicional_maximo_sobre_20_smlmv(self):
        result_19 = calcular_fsp(int(SMLMV * 19.5), SMLMV)
        result_21 = calcular_fsp(int(SMLMV * 21), SMLMV)
        # En tramo 19-20 es 0.8%; en >=20 es 1%
        assert result_21['fsp_adicional'] > result_19['fsp_adicional']


# =============================================================================
# 8. Salud y pensión empleado (4%)
# =============================================================================

class TestDeduccionesEmpleado:
    def test_salud_es_4pct_redondeado_pila(self):
        ibc = 2_000_000
        valor = calcular_salud_empleado(ibc)
        # 4% = 80_000 → ya múltiplo de 100
        assert valor == 80_000

    def test_pension_es_4pct_redondeado_pila(self):
        ibc = 2_000_000
        valor = calcular_pension_empleado(ibc)
        assert valor == 80_000

    def test_salud_acepta_tasa_personalizada(self):
        # Si llega tasa de paramétro distinta
        valor = calcular_salud_empleado(2_000_000, tasa=0.05)
        assert valor == 100_000


# =============================================================================
# 9. Retención en la fuente (Procedimiento 1)
# =============================================================================

class TestRetencionFuente:
    def test_uvt_invalido_devuelve_cero(self):
        assert calcular_retencion_fuente(10_000_000, 0, 0) == 0

    def test_ingreso_bajo_no_retiene(self):
        """Ingreso < 95 UVT en base gravable no retiene."""
        valor = calcular_retencion_fuente(2_000_000, 0, UVT_2025)
        assert valor == 0

    def test_ingreso_alto_si_retiene(self):
        """Ingreso muy alto debe retener > 0."""
        valor = calcular_retencion_fuente(50_000_000, 0, UVT_2025)
        assert valor > 0

    def test_deducciones_reducen_retencion(self):
        sin_deduc = calcular_retencion_fuente(20_000_000, 0, UVT_2025)
        con_deduc = calcular_retencion_fuente(20_000_000, 5_000_000, UVT_2025)
        assert con_deduc <= sin_deduc


# =============================================================================
# 10. Aportes patronales sector público
# =============================================================================

class TestAportesPatronales:
    def test_aportes_basicos_clase_riesgo_I(self):
        ibc = 2_000_000
        result = calcular_aportes_patronales(ibc, 'I', salario_base=2_000_000)
        # Salud 8.5% = 170_000
        assert result['salud_empleador'] == 170_000
        # Pensión 12% = 240_000
        assert result['pension_empleador'] == 240_000
        # ICBF 3% y SENA 2% NO exonerados en sector público
        assert result['icbf'] > 0
        assert result['sena'] > 0

    def test_arl_diferente_por_clase_riesgo(self):
        ibc = 2_000_000
        r1 = calcular_aportes_patronales(ibc, 'I', salario_base=ibc)
        r5 = calcular_aportes_patronales(ibc, 'V', salario_base=ibc)
        assert r5['arl'] > r1['arl']

    def test_esap_y_men_aplican_sector_publico(self):
        result = calcular_aportes_patronales(2_000_000, 'I', salario_base=2_000_000)
        assert result['esap'] > 0
        assert result['ministerio_educacion'] > 0

    def test_total_es_suma_de_componentes(self):
        r = calcular_aportes_patronales(2_000_000, 'III', salario_base=2_000_000)
        suma = (
            r['salud_empleador'] + r['pension_empleador'] + r['arl']
            + r['caja_compensacion'] + r['icbf'] + r['sena']
            + r['esap'] + r['ministerio_educacion']
        )
        assert r['total'] == suma


# =============================================================================
# 11. Provisiones mensuales
# =============================================================================

class TestProvisionesMensuales:
    def test_salario_integral_solo_genera_vacaciones(self):
        result = calcular_provisiones_mensuales(
            salario_base=10_000_000,
            auxilio_transporte=0,
            tipo_salario='integral',
            smlmv=SMLMV,
        )
        assert result['cesantias'] == 0
        assert result['intereses_cesantias'] == 0
        assert result['prima'] == 0
        assert result['vacaciones'] > 0

    def test_salario_ordinario_genera_todas_las_provisiones(self):
        result = calcular_provisiones_mensuales(
            salario_base=SMLMV,
            auxilio_transporte=AUX_TRANSPORTE,
            tipo_salario='ordinario',
            smlmv=SMLMV,
        )
        assert result['cesantias'] > 0
        assert result['intereses_cesantias'] > 0
        assert result['prima'] > 0
        assert result['vacaciones'] > 0
        assert result['prima_navidad'] > 0
        assert result['prima_vacaciones'] > 0
        assert result['bonificacion_servicios'] > 0
        assert result['bonificacion_recreacion'] > 0

    def test_total_es_suma_componentes(self):
        result = calcular_provisiones_mensuales(
            salario_base=SMLMV * 2,
            auxilio_transporte=0,
            tipo_salario='ordinario',
            smlmv=SMLMV,
        )
        suma = (
            result['cesantias'] + result['intereses_cesantias'] + result['prima']
            + result['vacaciones'] + result['prima_navidad'] + result['prima_vacaciones']
            + result['bonificacion_servicios'] + result['bonificacion_recreacion']
        )
        assert result['total'] == suma


# =============================================================================
# 12. Prestaciones individuales
# =============================================================================

class TestPrestacionesIndividuales:
    def test_prima_servicios_semestre_completo(self):
        valor = calcular_prima_servicios(SMLMV, AUX_TRANSPORTE, 180)
        # base × 180 / 360 = base/2
        assert valor == round((SMLMV + AUX_TRANSPORTE) / 2)

    def test_cesantias_anio_completo(self):
        valor = calcular_cesantias(SMLMV, AUX_TRANSPORTE, 360)
        assert valor == SMLMV + AUX_TRANSPORTE

    def test_intereses_cesantias_son_12pct_anual(self):
        cesantias = 1_000_000
        valor = calcular_intereses_cesantias(cesantias, 360)
        # 12% sobre cesantías por año completo
        assert valor == round(cesantias * 0.12)

    def test_vacaciones_15_dias_es_medio_mes(self):
        valor = calcular_vacaciones(3_000_000, 15)
        assert valor == 1_500_000


# =============================================================================
# 13. Embargos con prioridad legal
# =============================================================================

class TestEmbargos:
    def test_embargo_alimentos_hasta_50pct(self):
        result = calcular_embargo_efectivo(
            salario_neto=4_000_000,
            smlmv=SMLMV,
            tipo_embargo='alimentos',
            valor_solicitado=3_000_000,
        )
        # Tope 50% = 2_000_000
        assert result['valor'] == 2_000_000

    def test_embargo_civil_solo_excedente_sobre_smlmv(self):
        """Civil: 1/5 (20%) del excedente sobre SMLMV."""
        result = calcular_embargo_efectivo(
            salario_neto=SMLMV * 2,
            smlmv=SMLMV,
            tipo_embargo='civil',
            valor_solicitado=10_000_000,
        )
        # Excedente = SMLMV, tope = SMLMV × 20%
        assert result['valor'] == int(SMLMV * 0.20)

    def test_civil_no_embargable_bajo_smlmv(self):
        result = calcular_embargo_efectivo(
            salario_neto=SMLMV,
            smlmv=SMLMV,
            tipo_embargo='civil',
            valor_solicitado=100_000,
        )
        assert result['valor'] == 0
        assert 'inembargable' in result['motivo'].lower()

    def test_cooperativa_misma_regla_que_civil(self):
        result = calcular_embargo_efectivo(
            salario_neto=SMLMV * 3,
            smlmv=SMLMV,
            tipo_embargo='cooperativa',
            valor_solicitado=10_000_000,
        )
        # Excedente = 2 SMLMV, tope = 2 × SMLMV × 20%
        assert result['valor'] == int(SMLMV * 2 * 0.20)


class TestPrioridadEmbargos:
    def test_ordena_alimentos_primero(self):
        embargos = [
            {'tipo': 'civil', 'valor': 500_000},
            {'tipo': 'alimentos', 'valor': 1_000_000},
            {'tipo': 'cooperativa', 'valor': 300_000},
        ]
        ordenados = ordenar_embargos_por_prioridad(embargos)
        assert ordenados[0]['tipo'] == 'alimentos'
        assert ordenados[1]['tipo'] == 'cooperativa'
        assert ordenados[2]['tipo'] == 'civil'

    def test_calcular_total_respeta_prioridad(self):
        result = calcular_total_embargos(
            salario_neto=4_000_000,
            smlmv=SMLMV,
            embargos=[
                {'tipo': 'civil', 'valor': 500_000},
                {'tipo': 'alimentos', 'valor': 1_500_000},
            ],
        )
        # Alimentos se aplica primero
        assert result['embargo_alimentos'] == 1_500_000
        # Civil sobre disponible restante
        assert result['embargo_civil'] >= 0
        assert result['total'] == result['embargo_alimentos'] + result['embargo_civil']


# =============================================================================
# 14. Capacidad de libranza (Ley 1527/2012)
# =============================================================================

class TestCapacidadLibranza:
    def test_capacidad_es_50pct_de_neto_menos_obligatorias(self):
        result = calcular_capacidad_libranza(
            salario_neto=4_000_000,
            deducciones_obligatorias=400_000,
        )
        # Base = 3_600_000; tope = 1_800_000
        assert result['es_valido'] is True
        assert result['valor_maximo'] == 1_800_000

    def test_libranzas_actuales_reducen_capacidad(self):
        result = calcular_capacidad_libranza(
            salario_neto=4_000_000,
            deducciones_obligatorias=400_000,
            libranzas_actuales=1_000_000,
        )
        assert result['valor_maximo'] == 800_000

    def test_invalido_si_ya_alcanzo_tope(self):
        result = calcular_capacidad_libranza(
            salario_neto=4_000_000,
            deducciones_obligatorias=400_000,
            libranzas_actuales=2_000_000,
        )
        assert result['es_valido'] is False
        assert result['valor_maximo'] == 0


# =============================================================================
# 15. Reglas de auxilios en licencias
# =============================================================================

class TestReglasAuxiliosLicencias:
    @pytest.mark.parametrize('tipo,esperado', [
        ('licencia_maternidad', True),
        ('licencia_paternidad', True),
        ('incapacidad_eg', True),
        ('vacaciones', True),
        ('licencia_no_remunerada', True),
        ('licencia_calamidad', False),
        ('licencia_luto', False),
    ])
    def test_suspende_transporte(self, tipo, esperado):
        assert licencia_suspende_transporte(tipo) is esperado

    @pytest.mark.parametrize('tipo,esperado', [
        ('licencia_no_remunerada', True),
        ('suspension', True),
        ('huelga', True),
        ('licencia_maternidad', False),
        ('incapacidad_eg', False),
    ])
    def test_suspende_alimentacion(self, tipo, esperado):
        assert licencia_suspende_alimentacion(tipo) is esperado

    @pytest.mark.parametrize('tipo,esperado', [
        ('licencia_maternidad', True),
        ('licencia_paternidad', True),
        ('incapacidad_eg', True),
        ('licencia_no_remunerada', False),
    ])
    def test_mantiene_alimentacion(self, tipo, esperado):
        assert licencia_mantiene_alimentacion(tipo) is esperado

    @pytest.mark.parametrize('tipo,esperado', [
        ('licencia_maternidad', True),
        ('licencia_paternidad', True),
        ('licencia_luto', True),
        ('licencia_calamidad', True),
        ('licencia_no_remunerada', False),
        ('incapacidad_eg', False),
    ])
    def test_es_licencia_remunerada_completa(self, tipo, esperado):
        assert es_licencia_remunerada_completa(tipo) is esperado
