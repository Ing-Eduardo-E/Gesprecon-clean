"""
Tests unitarios para `apps.presupuestal.domain.services.modificaciones_rubro_service`.

Como en `test_saldos_rubro_service`, usamos `SimpleTestCase` y `SimpleNamespace`
porque las funciones del servicio son puras (no tocan ORM).
"""
from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from apps.presupuestal.domain.services import modificaciones_rubro_service as svc
from apps.presupuestal.domain.value_objects.estados_modificacion import TipoMovimiento


def _rubro(presupuesto_actual='1000.00', ejecutado='0.00', cdps_certificados='0.00',
           disponible=None, codigo_completo='2.1.01.01'):
    presupuesto_actual = Decimal(presupuesto_actual)
    ejecutado = Decimal(ejecutado)
    cdps_certificados = Decimal(cdps_certificados)
    if disponible is None:
        disponible = presupuesto_actual - ejecutado - cdps_certificados
    return SimpleNamespace(
        presupuesto_actual=presupuesto_actual,
        ejecutado=ejecutado,
        cdps_certificados=cdps_certificados,
        disponible=Decimal(disponible),
        codigo_completo=codigo_completo,
    )


class AumentoTests(SimpleTestCase):
    def test_aumento_incrementa_presupuesto_y_disponible(self):
        r = _rubro('1000.00')
        muto = svc.aplicar_movimiento(r, TipoMovimiento.AUMENTO, Decimal('500.00'))
        self.assertTrue(muto)
        self.assertEqual(r.presupuesto_actual, Decimal('1500.00'))
        self.assertEqual(r.disponible, Decimal('1500.00'))

    def test_credito_incrementa_igual_que_aumento(self):
        r = _rubro('1000.00')
        svc.aplicar_movimiento(r, TipoMovimiento.CREDITO, Decimal('200.00'))
        self.assertEqual(r.presupuesto_actual, Decimal('1200.00'))

    def test_aumento_respeta_invariante_con_ejecutado_y_cdps(self):
        # Bug del use case viejo: olvidaba restar cdps_certificados
        r = _rubro('1000.00', ejecutado='200.00', cdps_certificados='100.00')
        # disponible inicial: 1000 - 200 - 100 = 700
        svc.aplicar_movimiento(r, TipoMovimiento.AUMENTO, Decimal('300.00'))
        self.assertEqual(r.presupuesto_actual, Decimal('1300.00'))
        # disponible nuevo: 1300 - 200 - 100 = 1000
        self.assertEqual(r.disponible, Decimal('1000.00'))


class DisminucionTests(SimpleTestCase):
    def test_disminucion_decrementa_y_recalcula(self):
        r = _rubro('1000.00')
        svc.aplicar_movimiento(r, TipoMovimiento.DISMINUCION, Decimal('300.00'))
        self.assertEqual(r.presupuesto_actual, Decimal('700.00'))
        self.assertEqual(r.disponible, Decimal('700.00'))

    def test_contracredito_es_equivalente(self):
        r = _rubro('1000.00')
        svc.aplicar_movimiento(r, TipoMovimiento.CONTRACREDITO, Decimal('200.00'))
        self.assertEqual(r.presupuesto_actual, Decimal('800.00'))

    def test_disminucion_que_excede_disponible_lanza_validation_error(self):
        r = _rubro('1000.00', ejecutado='400.00', cdps_certificados='200.00')
        # disponible real: 1000 - 400 - 200 = 400. Pedimos 500.
        with self.assertRaises(ValidationError) as ctx:
            svc.aplicar_movimiento(
                r, TipoMovimiento.DISMINUCION, Decimal('500.00'),
                validar_saldo_para_disminucion=True,
            )
        self.assertIn('saldo disponible', str(ctx.exception))

    def test_disminucion_sin_validacion_no_lanza_aunque_exceda(self):
        # En crear_solicitud_use_case la validación previa ya corrió;
        # aquí confirmamos que el flag desactiva el chequeo.
        r = _rubro('1000.00', ejecutado='400.00', cdps_certificados='200.00')
        svc.aplicar_movimiento(
            r, TipoMovimiento.DISMINUCION, Decimal('500.00'),
            validar_saldo_para_disminucion=False,
        )
        self.assertEqual(r.presupuesto_actual, Decimal('500.00'))


class AplazamientosTests(SimpleTestCase):
    def test_aplazamiento_no_muta_presupuesto(self):
        r = _rubro('1000.00')
        muto = svc.aplicar_movimiento(r, TipoMovimiento.APLAZAMIENTO, Decimal('500.00'))
        self.assertFalse(muto)
        self.assertEqual(r.presupuesto_actual, Decimal('1000.00'))
        self.assertEqual(r.disponible, Decimal('1000.00'))

    def test_desaplazamiento_no_muta_presupuesto(self):
        r = _rubro('1000.00')
        muto = svc.aplicar_movimiento(r, TipoMovimiento.DESAPLAZAMIENTO, Decimal('500.00'))
        self.assertFalse(muto)
        self.assertEqual(r.presupuesto_actual, Decimal('1000.00'))


class TipoDesconocidoTests(SimpleTestCase):
    def test_tipo_desconocido_lanza_error(self):
        r = _rubro('1000.00')
        with self.assertRaises(ValidationError) as ctx:
            svc.aplicar_movimiento(r, 'TIPO_QUE_NO_EXISTE', Decimal('100.00'))
        self.assertIn('no reconocido', str(ctx.exception))


class InvarianteTests(SimpleTestCase):
    def test_aumento_y_disminucion_secuenciales_mantienen_invariante(self):
        r = _rubro('1000.00', ejecutado='150.00', cdps_certificados='50.00')
        operaciones = [
            (TipoMovimiento.AUMENTO, Decimal('200.00')),
            (TipoMovimiento.CREDITO, Decimal('100.00')),
            (TipoMovimiento.DISMINUCION, Decimal('50.00')),
            (TipoMovimiento.CONTRACREDITO, Decimal('30.00')),
        ]
        for tipo, monto in operaciones:
            svc.aplicar_movimiento(r, tipo, monto, validar_saldo_para_disminucion=False)
            esperado = (
                r.presupuesto_actual - r.ejecutado - r.cdps_certificados
            ).quantize(Decimal('0.01'))
            self.assertEqual(
                r.disponible,
                esperado,
                msg=f'Invariante rota tras {tipo} {monto}',
            )


class UpdateFieldsConstanteTests(SimpleTestCase):
    def test_lista_contiene_los_3_campos_esperados(self):
        self.assertEqual(
            set(svc.UPDATE_FIELDS_MODIFICACION),
            {'presupuesto_actual', 'disponible', 'updated_at'},
        )
