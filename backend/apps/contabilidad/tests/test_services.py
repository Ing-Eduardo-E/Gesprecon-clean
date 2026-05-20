"""
Tests unitarios: Servicios del módulo contabilidad

Cubre:
  - MotorContabilidad: generación de comprobantes y asientos
  - Balance débito/crédito en comprobantes generados
  - ConfiguracionContable.obtener_o_crear

Para ejecutar:
    python manage.py test apps.contabilidad.tests.test_services -v 2 --keepdb
"""

from decimal import Decimal
from datetime import date

from django.test import TestCase

from apps.contabilidad.infrastructure.models import (
    TipoComprobante,
    ComprobanteContable,
    AsientoContable,
    EstadoComprobante,
    ConfiguracionContable,
)
from apps.contabilidad.tests.factories import (
    crear_empresa,
    crear_tipo_comprobante,
    crear_comprobante,
    crear_asiento,
    crear_catalogo_contable,
    crear_configuracion_contable,
)


class TestMotorContabilidadAsientosManual(TestCase):
    """
    Pruebas del motor de contabilidad simulando la lógica de generación
    de asientos sin invocar directamente generar_asiento_presupuestal
    (que requiere OP/RP completo).

    En su lugar, verificamos que los asientos creados manualmente
    cumplan las reglas contables de partida doble.
    """

    def setUp(self):
        self.empresa = crear_empresa(tag='MC')
        self.tipo_op = crear_tipo_comprobante(self.empresa, codigo='OP', nombre='Obligacion')
        self.cuenta_gasto = crear_catalogo_contable(
            codigo='511101', denominacion='Gasto Sueldos', clase_contable=5
        )
        self.cuenta_pasivo = crear_catalogo_contable(
            codigo='237005', denominacion='Retenciones Salud', clase_contable=2
        )

    def test_comprobante_contabilizado_con_asientos_balanceados(self):
        """Un comprobante contabilizado con asientos balanceados es válido."""
        comp = crear_comprobante(
            self.empresa, self.tipo_op,
            estado=EstadoComprobante.CONTABILIZADO,
            concepto='Causacion OP test',
        )
        crear_asiento(comp, self.cuenta_gasto, debito=Decimal('5000000.00'))
        crear_asiento(comp, self.cuenta_pasivo, credito=Decimal('5000000.00'))

        self.assertEqual(comp.diferencia, Decimal('0.00'))
        self.assertEqual(comp.total_debito, Decimal('5000000.00'))
        self.assertEqual(comp.total_credito, Decimal('5000000.00'))

    def test_comprobante_desbalanceado_tiene_diferencia_no_cero(self):
        """Un comprobante desbalanceado reporta la diferencia."""
        comp = crear_comprobante(
            self.empresa, self.tipo_op,
            concepto='Desbalanceado test',
        )
        crear_asiento(comp, self.cuenta_gasto, debito=Decimal('3000000.00'))
        crear_asiento(comp, self.cuenta_pasivo, credito=Decimal('2500000.00'))

        self.assertNotEqual(comp.diferencia, Decimal('0.00'))
        self.assertEqual(comp.diferencia, Decimal('500000.00'))

    def test_multiples_asientos_debito_credito(self):
        """Un comprobante con múltiples líneas puede estar balanceado."""
        comp = crear_comprobante(
            self.empresa, self.tipo_op,
            concepto='Multi-linea test',
        )
        cuenta_nomina = crear_catalogo_contable(
            codigo='251101', denominacion='Salarios por Pagar', clase_contable=2
        )
        # Gasto sueldos (débito)
        crear_asiento(comp, self.cuenta_gasto, debito=Decimal('4000000.00'))
        # Retención salud (crédito)
        crear_asiento(comp, self.cuenta_pasivo, credito=Decimal('160000.00'))
        # Neto a pagar (crédito)
        crear_asiento(comp, cuenta_nomina, credito=Decimal('3840000.00'))

        self.assertEqual(comp.total_debito, Decimal('4000000.00'))
        self.assertEqual(
            comp.total_credito,
            Decimal('160000.00') + Decimal('3840000.00'),
        )
        self.assertEqual(comp.diferencia, Decimal('0.00'))

    def test_anulacion_no_afecta_asientos(self):
        """Cambiar estado a ANULADO no borra los asientos."""
        comp = crear_comprobante(
            self.empresa, self.tipo_op,
            estado=EstadoComprobante.CONTABILIZADO,
        )
        crear_asiento(comp, self.cuenta_gasto, debito=Decimal('100000.00'))
        crear_asiento(comp, self.cuenta_pasivo, credito=Decimal('100000.00'))

        comp.estado = EstadoComprobante.ANULADO
        comp.save()

        self.assertEqual(comp.asientos.count(), 2)

    def test_comprobante_sin_asientos_diferencia_cero(self):
        """Un comprobante sin asientos tiene diferencia 0."""
        comp = crear_comprobante(self.empresa, self.tipo_op)
        self.assertEqual(comp.diferencia, Decimal('0.00'))


class TestTipoComprobanteConsecutivo(TestCase):
    """Pruebas del manejo de consecutivos en TipoComprobante."""

    def setUp(self):
        self.empresa = crear_empresa(tag='CONS')

    def test_consecutivo_inicia_en_cero(self):
        """El consecutivo inicia en 0."""
        tipo = crear_tipo_comprobante(self.empresa, codigo='TS', nombre='Test')
        self.assertEqual(tipo.consecutivo_actual, 0)

    def test_consecutivo_se_incrementa(self):
        """El consecutivo se puede incrementar secuencialmente."""
        tipo = crear_tipo_comprobante(self.empresa, codigo='TS', nombre='Test')
        for i in range(1, 4):
            tipo.consecutivo_actual += 1
            tipo.save()
            tipo.refresh_from_db()
            self.assertEqual(tipo.consecutivo_actual, i)

    def test_consecutivos_independientes_por_tipo(self):
        """Cada tipo tiene su propio consecutivo independiente."""
        tipo_a = crear_tipo_comprobante(self.empresa, codigo='TA', nombre='Tipo A')
        tipo_b = crear_tipo_comprobante(self.empresa, codigo='TB', nombre='Tipo B')

        tipo_a.consecutivo_actual += 1
        tipo_a.save()

        tipo_b.refresh_from_db()
        self.assertEqual(tipo_a.consecutivo_actual, 1)
        self.assertEqual(tipo_b.consecutivo_actual, 0)


class TestConfiguracionContableService(TestCase):
    """Pruebas del servicio de configuración contable."""

    def setUp(self):
        self.empresa = crear_empresa(tag='CFGS')

    def test_obtener_o_crear_configuracion(self):
        """obtener_o_crear crea nueva configuración."""
        config = ConfiguracionContable.obtener_o_crear(self.empresa)
        self.assertIsNotNone(config)
        self.assertEqual(config.empresa, self.empresa)

    def test_configuracion_sin_cuentas_es_incompleta(self):
        """Sin cuentas asignadas, la configuración está incompleta."""
        config = ConfiguracionContable.obtener_o_crear(self.empresa)
        es_valido, errores = config.validar_configuracion_completa()
        self.assertFalse(es_valido)
        self.assertGreater(len(errores), 0)

    def test_configuracion_completa_con_cuentas_criticas(self):
        """Con banco, gasto_salarios y pasivo_salarios, la configuración es completa."""
        config = ConfiguracionContable.obtener_o_crear(self.empresa)
        config.cuenta_banco_defecto = crear_catalogo_contable(
            codigo='111001', denominacion='Banco', clase_contable=1
        )
        config.cuenta_gasto_salarios = crear_catalogo_contable(
            codigo='511101', denominacion='Sueldos', clase_contable=5
        )
        config.cuenta_pasivo_salarios = crear_catalogo_contable(
            codigo='251101', denominacion='Salarios x Pagar', clase_contable=2
        )
        config.save()

        es_valido, errores = config.validar_configuracion_completa()
        self.assertTrue(es_valido)
        self.assertEqual(len(errores), 0)
