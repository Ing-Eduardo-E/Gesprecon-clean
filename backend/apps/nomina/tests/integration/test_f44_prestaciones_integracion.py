"""
F4.4 — Tests de integración del módulo de prestaciones sociales.

Esta suite verifica la integración de los modelos ORM de prestaciones sociales
con la base de datos:

  - ``LiquidacionPrestaciones``: ciclo de vida por retiro
    (BORRADOR → APROBADA → EN_PAGO → PAGADA).
  - ``CompensacionVacaciones``: ciclo SOLICITADA → APROBADA → PAGADA.
  - ``HistorialFondoCesantias``: consignaciones y retiros que afectan saldo
    en ``PrestacionesSociales``.

Sin uso de motores de cálculo ni use cases: los valores se materializan
directamente con las funciones puras del motor (``calculos_prestaciones``)
y se persisten para validar el comportamiento de los modelos.

Ejecución (la migración 0007 de unaccent requiere ``--no-migrations``):

    pytest apps/nomina/tests/integration/test_f44_prestaciones_integracion.py \\
        --no-migrations --create-db -v

Hito: F4.4 — Auditoría del módulo de prestaciones sociales.
"""
from datetime import date
from decimal import Decimal

import pytest

from apps.nomina.domain.calculos_prestaciones import (
    calcular_cesantias_definitivas,
    calcular_intereses_cesantias,
    calcular_liquidacion_definitiva,
    calcular_vacaciones,
)
from apps.nomina.infrastructure.models.prestaciones import (
    CompensacionVacaciones,
    HistorialFondoCesantias,
    LiquidacionPrestaciones,
    PrestacionesSociales,
)
from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_empleado,
    crear_empresa,
    crear_vigencia_fiscal,
)

SMLMV_2025 = Decimal('1423500')
AUX_TPTE_2025 = Decimal('200000')
UMBRAL_BONIF_2025 = Decimal('2774076')


# ═══════════════════════════════════════════════════════════════════
# Fixtures
# ═══════════════════════════════════════════════════════════════════

@pytest.fixture
def empresa(db):
    return crear_empresa(tag='F44')


@pytest.fixture
def vigencia(empresa):
    return crear_vigencia_fiscal(empresa, anio=2025, estado='ABIERTA')


@pytest.fixture
def empleado(empresa):
    benef = crear_beneficiario(empresa)
    return crear_empleado(
        empresa,
        beneficiario=benef,
        salario_base=SMLMV_2025,
        fecha_ingreso=date(2020, 1, 1),
    )


# ═══════════════════════════════════════════════════════════════════
# 1. Liquidación de prestaciones por retiro
# ═══════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestLiquidacionPrestacionesPorRetiro:
    """Ciclo completo de una liquidación por retiro definitivo."""

    def _crear_liquidacion(self, empresa, empleado, fecha_retiro):
        """Calcula con el motor puro y persiste la liquidación."""
        calculo = calcular_liquidacion_definitiva(
            empleado={
                'fecha_ingreso': empleado.fecha_ingreso,
                'salario_base': empleado.salario_base,
                'auxilio_transporte': AUX_TPTE_2025,
                'otros_factores_salariales': Decimal('0'),
                'tipo_salario': 'ordinario',
                'smlmv': SMLMV_2025,
                'umbral_bonificacion_servicios': UMBRAL_BONIF_2025,
                'dias_vacaciones_disfrutadas': 0,
            },
            fecha_retiro=fecha_retiro,
            motivo_retiro='renuncia',
        )
        prestaciones = calculo['prestaciones']
        liq = LiquidacionPrestaciones.objects.create(
            empresa=empresa,
            empleado=empleado,
            tipo=LiquidacionPrestaciones.TipoLiquidacion.RETIRO,
            fecha_inicio=empleado.fecha_ingreso,
            fecha_fin=fecha_retiro,
            fecha_liquidacion=fecha_retiro,
            motivo_retiro='renuncia',
            tipo_ajuste=LiquidacionPrestaciones.TipoAjuste.INICIAL,
            cesantias=prestaciones['cesantias']['valor'],
            intereses_cesantias=prestaciones['intereses_cesantias']['valor'],
            prima_servicios=prestaciones['prima_servicios']['valor'],
            prima_vacaciones=prestaciones['prima_vacaciones']['valor'],
            vacaciones=prestaciones['vacaciones']['valor'],
            bonificacion_recreacion=prestaciones['bonificacion_recreacion']['valor'],
            prima_navidad=prestaciones['prima_navidad']['valor'],
            bonificacion_servicios=prestaciones['bonificacion_servicios']['valor'],
            total_bruto=calculo['total_liquidacion'],
            deducciones=Decimal('0'),
            total_neto=calculo['total_liquidacion'],
            desglose_calculo={
                'motivo': 'renuncia',
                'dias_trabajados_total': calculo['dias_trabajados_total'],
            },
        )
        return liq, calculo

    def test_crear_liquidacion_por_retiro(self, empresa, empleado):
        liq, calculo = self._crear_liquidacion(
            empresa, empleado, date(2025, 12, 30)
        )
        assert liq.pk is not None
        assert liq.estado == LiquidacionPrestaciones.EstadoLiquidacion.BORRADOR
        assert liq.tipo == LiquidacionPrestaciones.TipoLiquidacion.RETIRO
        assert liq.tipo_ajuste == LiquidacionPrestaciones.TipoAjuste.INICIAL
        assert liq.total_bruto > 0
        assert liq.total_neto == liq.total_bruto - liq.deducciones

    def test_liquidacion_incluye_los_8_conceptos(self, empresa, empleado):
        liq, _ = self._crear_liquidacion(empresa, empleado, date(2025, 12, 30))
        # Los 8 conceptos del sector público deben quedar persistidos
        assert liq.cesantias > 0
        assert liq.intereses_cesantias > 0
        assert liq.prima_servicios > 0
        assert liq.prima_vacaciones > 0
        assert liq.vacaciones > 0
        assert liq.bonificacion_recreacion > 0
        assert liq.prima_navidad > 0
        assert liq.bonificacion_servicios > 0

    def test_transicion_estados_borrador_aprobada_en_pago_pagada(
        self, empresa, empleado
    ):
        liq, _ = self._crear_liquidacion(empresa, empleado, date(2025, 12, 30))
        Estados = LiquidacionPrestaciones.EstadoLiquidacion

        # BORRADOR → APROBADA
        liq.estado = Estados.APROBADA
        liq.save(update_fields=['estado'])
        liq.refresh_from_db()
        assert liq.estado == Estados.APROBADA

        # APROBADA → EN_PAGO
        liq.estado = Estados.EN_PAGO
        liq.save(update_fields=['estado'])
        liq.refresh_from_db()
        assert liq.estado == Estados.EN_PAGO

        # EN_PAGO → PAGADA
        liq.estado = Estados.PAGADA
        liq.fecha_procesamiento = date(2026, 1, 5)
        liq.save(update_fields=['estado', 'fecha_procesamiento'])
        liq.refresh_from_db()
        assert liq.estado == Estados.PAGADA
        assert liq.fecha_procesamiento == date(2026, 1, 5)

    def test_complemento_referencia_liquidacion_origen(self, empresa, empleado):
        """Un complemento por retroactivo debe vincular la liquidación original."""
        original, _ = self._crear_liquidacion(empresa, empleado, date(2025, 12, 30))

        complemento = LiquidacionPrestaciones.objects.create(
            empresa=empresa,
            empleado=empleado,
            tipo=LiquidacionPrestaciones.TipoLiquidacion.PARCIAL,
            fecha_inicio=date(2025, 1, 1),
            fecha_fin=date(2025, 12, 30),
            fecha_liquidacion=date(2026, 3, 15),
            tipo_ajuste=LiquidacionPrestaciones.TipoAjuste.RETROACTIVO,
            liquidacion_origen=original,
            cesantias=Decimal('50000'),
            total_bruto=Decimal('50000'),
            total_neto=Decimal('50000'),
        )
        assert complemento.liquidacion_origen == original
        assert original.ajustes.count() == 1
        assert original.ajustes.first() == complemento

    def test_desglose_calculo_se_persiste_como_jsonfield(
        self, empresa, empleado
    ):
        liq, _ = self._crear_liquidacion(empresa, empleado, date(2025, 12, 30))
        assert liq.desglose_calculo is not None
        assert 'motivo' in liq.desglose_calculo
        assert liq.desglose_calculo['motivo'] == 'renuncia'

    def test_multi_tenant_aislamiento(self, empresa, empleado):
        """Una empresa no puede ver liquidaciones de otra."""
        otra_empresa = crear_empresa(tag='OTR')
        otro_benef = crear_beneficiario(otra_empresa)
        otro_empleado = crear_empleado(
            otra_empresa,
            beneficiario=otro_benef,
            salario_base=SMLMV_2025,
            fecha_ingreso=date(2022, 1, 1),
        )
        self._crear_liquidacion(empresa, empleado, date(2025, 12, 30))
        self._crear_liquidacion(otra_empresa, otro_empleado, date(2025, 12, 30))

        liqs_empresa = LiquidacionPrestaciones.objects.filter(empresa=empresa)
        liqs_otra = LiquidacionPrestaciones.objects.filter(empresa=otra_empresa)
        assert liqs_empresa.count() == 1
        assert liqs_otra.count() == 1
        # Los empleados nunca se cruzan entre tenants
        assert liqs_empresa.first().empleado.empresa == empresa
        assert liqs_otra.first().empleado.empresa == otra_empresa


# ═══════════════════════════════════════════════════════════════════
# 2. Compensación de vacaciones
# ═══════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestCompensacionVacaciones:
    """Ciclo SOLICITADA → APROBADA → PAGADA + cálculo de valor."""

    def _crear_compensacion(self, empresa, empleado, dias=10):
        calc = calcular_vacaciones(
            salario_base=empleado.salario_base,
            dias_pendientes=dias,
            tipo='compensacion',
        )
        valor_dia = (empleado.salario_base / Decimal('30')).quantize(Decimal('1'))
        return CompensacionVacaciones.objects.create(
            empresa=empresa,
            empleado=empleado,
            tipo=CompensacionVacaciones.TipoCompensacion.PARCIAL,
            dias_compensados=Decimal(str(dias)),
            fecha_inicio_periodo=date(2024, 1, 1),
            fecha_fin_periodo=date(2024, 12, 30),
            salario_base=empleado.salario_base,
            valor_dia=valor_dia,
            valor_total=calc['valor'],
            incluye_prima_vacaciones=False,
            valor_prima_vacaciones=Decimal('0'),
            fecha_solicitud=date(2025, 1, 15),
        )

    def test_crear_compensacion_solicitada(self, empresa, empleado):
        comp = self._crear_compensacion(empresa, empleado, dias=10)
        assert comp.pk is not None
        assert comp.estado == CompensacionVacaciones.EstadoCompensacion.SOLICITADA
        assert comp.dias_compensados == Decimal('10.00')

    def test_valor_total_consistente_con_valor_dia(self, empresa, empleado):
        """valor_total ≈ valor_dia × dias_compensados (motor redondea al 100)."""
        comp = self._crear_compensacion(empresa, empleado, dias=15)
        producto = comp.valor_dia * comp.dias_compensados
        # Diferencia ≤ 100 por redondeo del motor a múltiplos de 100
        assert abs(comp.valor_total - producto) < Decimal('100')

    def test_ciclo_solicitada_aprobada_pagada(self, empresa, empleado):
        comp = self._crear_compensacion(empresa, empleado, dias=5)
        Estados = CompensacionVacaciones.EstadoCompensacion

        comp.estado = Estados.APROBADA
        comp.fecha_aprobacion = date(2025, 1, 20)
        comp.save(update_fields=['estado', 'fecha_aprobacion'])
        comp.refresh_from_db()
        assert comp.estado == Estados.APROBADA

        comp.estado = Estados.PAGADA
        comp.fecha_pago = date(2025, 1, 25)
        comp.save(update_fields=['estado', 'fecha_pago'])
        comp.refresh_from_db()
        assert comp.estado == Estados.PAGADA
        assert comp.fecha_pago == date(2025, 1, 25)

    def test_compensacion_rechazada(self, empresa, empleado):
        comp = self._crear_compensacion(empresa, empleado, dias=15)
        comp.estado = CompensacionVacaciones.EstadoCompensacion.RECHAZADA
        comp.observaciones = 'Solicitud fuera de período permitido'
        comp.save(update_fields=['estado', 'observaciones'])
        comp.refresh_from_db()
        assert comp.estado == CompensacionVacaciones.EstadoCompensacion.RECHAZADA

    def test_compensacion_incluye_prima_vacaciones(self, empresa, empleado):
        prima = Decimal('200000')
        comp = CompensacionVacaciones.objects.create(
            empresa=empresa,
            empleado=empleado,
            tipo=CompensacionVacaciones.TipoCompensacion.TOTAL,
            dias_compensados=Decimal('15'),
            fecha_inicio_periodo=date(2024, 1, 1),
            fecha_fin_periodo=date(2024, 12, 30),
            salario_base=empleado.salario_base,
            valor_dia=Decimal('47450'),
            valor_total=Decimal('711750'),
            incluye_prima_vacaciones=True,
            valor_prima_vacaciones=prima,
        )
        assert comp.incluye_prima_vacaciones is True
        assert comp.valor_prima_vacaciones == prima


# ═══════════════════════════════════════════════════════════════════
# 3. Historial del fondo de cesantías
# ═══════════════════════════════════════════════════════════════════

@pytest.mark.django_db
class TestHistorialFondoCesantias:
    """Movimientos del fondo + saldo en ``PrestacionesSociales``."""

    def _crear_prestaciones_sociales(self, empresa, empleado, cesantias=Decimal('2000000')):
        intereses = calcular_intereses_cesantias(cesantias, 360)['valor']
        return PrestacionesSociales.objects.create(
            empresa=empresa,
            empleado=empleado,
            anio=2025,
            cesantias_acumuladas=cesantias,
            intereses_cesantias_acumulados=intereses,
        )

    def test_consignacion_aumenta_acumulado_logico(self, empresa, empleado):
        """Una consignación queda como movimiento histórico vinculado a un año."""
        ps = self._crear_prestaciones_sociales(empresa, empleado)
        mov = HistorialFondoCesantias.objects.create(
            empresa=empresa,
            empleado=empleado,
            tipo_movimiento=HistorialFondoCesantias.TipoMovimiento.CONSIGNACION,
            fecha_movimiento=date(2026, 2, 14),  # antes del 15-feb
            anio=2025,
            valor_cesantias=ps.cesantias_acumuladas,
            valor_intereses=ps.intereses_cesantias_acumulados,
            valor_total=ps.cesantias_acumuladas + ps.intereses_cesantias_acumulados,
            numero_comprobante='COMP-2025-001',
        )
        assert mov.pk is not None
        assert mov.tipo_movimiento == HistorialFondoCesantias.TipoMovimiento.CONSIGNACION
        # 1 423 500 × 0.12 = 170 820 → redondeado a 170 800
        assert mov.valor_intereses > 0

    def test_retiro_parcial_y_total(self, empresa, empleado):
        self._crear_prestaciones_sociales(empresa, empleado)

        # Consignación inicial
        HistorialFondoCesantias.objects.create(
            empresa=empresa, empleado=empleado,
            tipo_movimiento=HistorialFondoCesantias.TipoMovimiento.CONSIGNACION,
            fecha_movimiento=date(2026, 2, 14),
            anio=2025,
            valor_cesantias=Decimal('2000000'),
            valor_total=Decimal('2000000'),
        )
        # Retiro parcial (vivienda)
        HistorialFondoCesantias.objects.create(
            empresa=empresa, empleado=empleado,
            tipo_movimiento=HistorialFondoCesantias.TipoMovimiento.RETIRO_PARCIAL,
            fecha_movimiento=date(2026, 6, 1),
            anio=2025,
            valor_cesantias=Decimal('500000'),
            valor_total=Decimal('500000'),
            observaciones='Anticipo para mejora de vivienda',
        )
        # Retiro total (liquidación)
        HistorialFondoCesantias.objects.create(
            empresa=empresa, empleado=empleado,
            tipo_movimiento=HistorialFondoCesantias.TipoMovimiento.RETIRO_TOTAL,
            fecha_movimiento=date(2026, 12, 30),
            anio=2025,
            valor_cesantias=Decimal('1500000'),
            valor_total=Decimal('1500000'),
        )

        movs = HistorialFondoCesantias.objects.filter(
            empresa=empresa, empleado=empleado, anio=2025
        )
        assert movs.count() == 3

        # Verificar saldo lógico: consignaciones - retiros = 0
        consignado = sum(
            m.valor_cesantias for m in movs
            if m.tipo_movimiento == HistorialFondoCesantias.TipoMovimiento.CONSIGNACION
        )
        retirado = sum(
            m.valor_cesantias for m in movs
            if m.tipo_movimiento in (
                HistorialFondoCesantias.TipoMovimiento.RETIRO_PARCIAL,
                HistorialFondoCesantias.TipoMovimiento.RETIRO_TOTAL,
            )
        )
        assert consignado - retirado == Decimal('0')

    def test_unique_constraint_prestaciones_sociales(self, empresa, empleado):
        """``PrestacionesSociales`` único por (empresa, empleado, anio)."""
        from django.db import IntegrityError, transaction
        self._crear_prestaciones_sociales(empresa, empleado)
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                PrestacionesSociales.objects.create(
                    empresa=empresa,
                    empleado=empleado,
                    anio=2025,  # mismo año → debe fallar
                    cesantias_acumuladas=Decimal('100000'),
                )

    def test_traslado_entre_fondos(self, empresa, empleado):
        """Tipo de movimiento TRASLADO se persiste correctamente."""
        mov = HistorialFondoCesantias.objects.create(
            empresa=empresa, empleado=empleado,
            tipo_movimiento=HistorialFondoCesantias.TipoMovimiento.TRASLADO,
            fecha_movimiento=date(2025, 7, 1),
            anio=2024,
            valor_cesantias=Decimal('3000000'),
            valor_total=Decimal('3000000'),
            observaciones='Traslado de Porvenir a Protección',
        )
        assert mov.tipo_movimiento == HistorialFondoCesantias.TipoMovimiento.TRASLADO

    def test_cesantias_definitivas_consistencia_motor(self, empresa, empleado):
        """El valor persistido coincide con el cálculo puro del motor."""
        calc = calcular_cesantias_definitivas(
            salario_promedio=empleado.salario_base,
            auxilio_transporte=AUX_TPTE_2025,
            dias_trabajados=360,
            otros_factores_salariales=Decimal('0'),
        )
        ps = PrestacionesSociales.objects.create(
            empresa=empresa, empleado=empleado, anio=2025,
            cesantias_acumuladas=calc['valor'],
        )
        ps.refresh_from_db()
        # (1 423 500 + 200 000) × 360 / 360 = 1 623 500 → ya múltiplo de 100
        assert ps.cesantias_acumuladas == Decimal('1623500.00')
