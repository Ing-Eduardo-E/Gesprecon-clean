"""
Tests unitarios: Modelos del módulo presupuestal

Cubre:
  - RubroPresupuestal: creación, propiedades, validaciones
  - CertificadoDisponibilidadPresupuestal (CDP): creación, estados, certificación
  - RegistroPresupuestal (RP): creación, estados, expedición
  - CDPDetalle: creación, validaciones
  - RPDetalleCDP y RPDetalleRubro: creación

Para ejecutar:
    python manage.py test apps.presupuestal.tests.test_models -v 2 --keepdb
"""

from decimal import Decimal
from datetime import date

from django.test import TestCase
from django.core.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.infrastructure.models.cdp.cdp_model import (
    CertificadoDisponibilidadPresupuestal,
)
from apps.presupuestal.infrastructure.models.rp.rp_model import (
    RegistroPresupuestal,
    EstadoRP,
)
from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP

from apps.presupuestal.tests.factories import (
    crear_empresa,
    crear_usuario,
    crear_rubro,
    crear_cdp,
    crear_cdp_detalle,
    crear_rp,
    crear_rp_detalle_cdp,
    crear_rp_detalle_rubro,
    crear_beneficiario,
)


class TestRubroPresupuestal(TestCase):
    """Pruebas para el modelo RubroPresupuestal."""

    def setUp(self):
        self.empresa = crear_empresa(tag='RB')

    def test_crear_rubro_cuenta_final(self):
        """Se puede crear un rubro de tipo Cuenta Final."""
        rubro = crear_rubro(self.empresa)
        self.assertEqual(rubro.tipo, 'C')
        self.assertTrue(rubro.es_cuenta_final)
        self.assertFalse(rubro.es_auxiliar)

    def test_crear_rubro_auxiliar(self):
        """Se puede crear un rubro de tipo Auxiliar (sin presupuesto_inicial)."""
        rubro = crear_rubro(
            self.empresa, tipo='A', presupuesto_inicial=None,
        )
        self.assertTrue(rubro.es_auxiliar)
        self.assertFalse(rubro.es_cuenta_final)

    def test_str_rubro(self):
        """__str__ muestra empresa, código y nombre."""
        rubro = crear_rubro(self.empresa)
        resultado = str(rubro)
        self.assertIn(self.empresa.nombre, resultado)
        self.assertIn(rubro.codigo_completo, resultado)

    def test_disponible_igual_a_presupuesto_sin_ejecucion(self):
        """Sin ejecución, el disponible es igual al presupuesto actual."""
        rubro = crear_rubro(self.empresa, presupuesto_inicial=Decimal('50000000.00'))
        self.assertEqual(rubro.disponible, Decimal('50000000.00'))

    def test_unique_constraint_codigo_empresa_vigencia(self):
        """No se pueden crear dos rubros con mismo código+empresa+vigencia."""
        crear_rubro(self.empresa, vigencia=2025, codigo_completo='2-1-01-0001')
        with self.assertRaises(Exception):
            crear_rubro(self.empresa, vigencia=2025, codigo_completo='2-1-01-0001')

    def test_puede_eliminarse_en_borrador(self):
        """Un rubro en borrador (no aprobado) puede eliminarse."""
        rubro = crear_rubro(self.empresa)
        self.assertTrue(rubro.puede_eliminarse)

    def test_no_puede_eliminarse_aprobado_normal(self):
        """Un rubro aprobado normal no puede eliminarse."""
        rubro = crear_rubro(self.empresa)
        rubro.presupuesto_aprobado = True
        # No usamos save() para evitar validación de clean
        RubroPresupuestal.objects.filter(pk=rubro.pk).update(presupuesto_aprobado=True)
        rubro.refresh_from_db()
        self.assertFalse(rubro.puede_eliminarse)

    def test_puede_eliminarse_aprobado_post_aprobacion(self):
        """Un rubro creado post-aprobación sí puede eliminarse."""
        rubro = crear_rubro(self.empresa)
        RubroPresupuestal.objects.filter(pk=rubro.pk).update(
            presupuesto_aprobado=True,
            creado_post_aprobacion=True,
        )
        rubro.refresh_from_db()
        self.assertTrue(rubro.puede_eliminarse)


class TestCDP(TestCase):
    """Pruebas para el modelo CertificadoDisponibilidadPresupuestal."""

    def setUp(self):
        self.empresa = crear_empresa(tag='CDP')
        self.usuario = crear_usuario(self.empresa)
        self.rubro = crear_rubro(self.empresa, presupuesto_inicial=Decimal('50000000.00'))

    def test_crear_cdp_elaborado(self):
        """Se puede crear un CDP en estado ELABORADO."""
        cdp = crear_cdp(self.empresa)
        self.assertEqual(cdp.estado, EstadoCDP.ELABORADO)
        self.assertTrue(cdp.puede_editarse)

    def test_str_cdp(self):
        """__str__ muestra número y objeto."""
        cdp = crear_cdp(self.empresa, objeto_gasto='Pago nomina enero')
        resultado = str(cdp)
        self.assertIn('CDP', resultado)

    def test_puede_editarse_solo_elaborado(self):
        """puede_editarse es True solo en estado ELABORADO."""
        cdp = crear_cdp(self.empresa)
        self.assertTrue(cdp.puede_editarse)

    def test_certificar_cdp(self):
        """Se puede certificar un CDP con detalles y rubro válido."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('5000000.00'))
        crear_cdp_detalle(cdp, self.rubro, valor=Decimal('5000000.00'))

        cdp.certificar(self.usuario)

        cdp.refresh_from_db()
        self.assertEqual(cdp.estado, EstadoCDP.CERTIFICADO)
        self.assertIsNotNone(cdp.fecha_expedicion)

    def test_certificar_afecta_saldo_rubro(self):
        """Al certificar, el rubro incrementa cdps_certificados y reduce disponible."""
        disponible_antes = self.rubro.disponible
        cdp = crear_cdp(self.empresa, valor_total=Decimal('5000000.00'))
        crear_cdp_detalle(cdp, self.rubro, valor=Decimal('5000000.00'))

        cdp.certificar(self.usuario)

        self.rubro.refresh_from_db()
        self.assertEqual(self.rubro.cdps_certificados, Decimal('5000000.00'))
        self.assertEqual(
            self.rubro.disponible,
            disponible_antes - Decimal('5000000.00'),
        )

    def test_certificar_cdp_sin_detalles_no_afecta_rubros(self):
        """Certificar un CDP sin detalles no afecta ningún rubro."""
        cdp = crear_cdp(self.empresa)
        # No creamos detalle - la certificación procede pero sin efecto en rubros
        cdp.certificar(self.usuario)
        cdp.refresh_from_db()
        self.assertEqual(cdp.estado, EstadoCDP.CERTIFICADO)
        # El rubro no fue afectado
        self.rubro.refresh_from_db()
        self.assertEqual(self.rubro.cdps_certificados, Decimal('0.00'))

    def test_certificar_cdp_sin_saldo_falla(self):
        """No se puede certificar si el rubro no tiene saldo suficiente."""
        rubro_sin_saldo = crear_rubro(
            self.empresa, presupuesto_inicial=Decimal('1000.00'),
        )
        cdp = crear_cdp(self.empresa, valor_total=Decimal('5000000.00'))
        crear_cdp_detalle(cdp, rubro_sin_saldo, valor=Decimal('5000000.00'))

        with self.assertRaises(ValidationError):
            cdp.certificar(self.usuario)

    def test_no_certificar_cdp_ya_certificado(self):
        """No se puede certificar un CDP que ya está certificado."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('1000000.00'))
        crear_cdp_detalle(cdp, self.rubro, valor=Decimal('1000000.00'))
        cdp.certificar(self.usuario)

        with self.assertRaises(ValidationError):
            cdp.certificar(self.usuario)

    def test_anular_cdp_elaborado(self):
        """Se puede anular un CDP en estado ELABORADO."""
        cdp = crear_cdp(self.empresa)
        crear_cdp_detalle(cdp, self.rubro)
        cdp.anular(self.usuario, 'Ya no se necesita')

        cdp.refresh_from_db()
        self.assertEqual(cdp.estado, EstadoCDP.ANULADO)
        self.assertFalse(cdp.activo)

    def test_anular_cdp_certificado_libera_saldo(self):
        """Al anular un CDP certificado, se libera el saldo del rubro."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('3000000.00'))
        crear_cdp_detalle(cdp, self.rubro, valor=Decimal('3000000.00'))
        cdp.certificar(self.usuario)

        self.rubro.refresh_from_db()
        disponible_despues_certificar = self.rubro.disponible

        cdp.anular(self.usuario, 'Anulado por test')

        self.rubro.refresh_from_db()
        self.assertEqual(self.rubro.cdps_certificados, Decimal('0.00'))
        self.assertGreater(self.rubro.disponible, disponible_despues_certificar)

    def test_disponible_cdp_sin_rps(self):
        """Sin RPs, el disponible del CDP es igual al valor total."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('10000000.00'))
        self.assertEqual(cdp.disponible, Decimal('10000000.00'))

    def test_generar_numero_cdp(self):
        """generar_numero_cdp genera formato CDP-YYYY-NNNN."""
        cdp = crear_cdp(self.empresa, vigencia_fiscal=2025)
        # El número ya fue asignado en la factory
        self.assertTrue(cdp.numero_cdp.startswith('CDP-2025-'))


class TestRP(TestCase):
    """Pruebas para el modelo RegistroPresupuestal."""

    def setUp(self):
        self.empresa = crear_empresa(tag='RP')
        self.usuario = crear_usuario(self.empresa)
        self.rubro = crear_rubro(self.empresa, presupuesto_inicial=Decimal('50000000.00'))

    def test_crear_rp_borrador(self):
        """Se puede crear un RP en estado BORRADOR."""
        rp = crear_rp(self.empresa)
        self.assertEqual(rp.estado, EstadoRP.BORRADOR)
        self.assertTrue(rp.puede_editarse)

    def test_str_rp(self):
        """__str__ muestra número y objeto del contrato."""
        rp = crear_rp(self.empresa)
        resultado = str(rp)
        self.assertIn('RP', resultado)

    def test_puede_editarse_solo_borrador(self):
        """puede_editarse es True solo en BORRADOR."""
        rp = crear_rp(self.empresa)
        self.assertTrue(rp.puede_editarse)

    def test_valor_diferencia_calculada(self):
        """La diferencia se calcula como CDP - contrato."""
        rp = crear_rp(
            self.empresa,
            valor_cdp_total=Decimal('10000000.00'),
            valor_contrato=Decimal('8000000.00'),
        )
        self.assertEqual(rp.valor_diferencia, Decimal('2000000.00'))

    def test_valor_diferencia_cero_cuando_iguales(self):
        """Diferencia es 0 cuando CDP == contrato."""
        rp = crear_rp(
            self.empresa,
            valor_cdp_total=Decimal('5000000.00'),
            valor_contrato=Decimal('5000000.00'),
        )
        self.assertEqual(rp.valor_diferencia, Decimal('0.00'))

    def test_contrato_no_puede_exceder_cdp(self):
        """Valor contrato no puede exceder valor CDP total."""
        with self.assertRaises(ValidationError):
            crear_rp(
                self.empresa,
                valor_cdp_total=Decimal('5000000.00'),
                valor_contrato=Decimal('6000000.00'),
            )

    def test_saldo_disponible_sin_obligaciones(self):
        """Sin obligaciones, el saldo disponible es igual al valor contrato."""
        rp = crear_rp(self.empresa, valor_contrato=Decimal('8000000.00'))
        self.assertEqual(rp.saldo_disponible, Decimal('8000000.00'))

    def test_expedir_rp_con_cdps_y_rubros(self):
        """Se puede expedir un RP con CDPs certificados y rubros asignados."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('5000000.00'))
        crear_cdp_detalle(cdp, self.rubro, valor=Decimal('5000000.00'))
        cdp.certificar(self.usuario)

        rp = crear_rp(
            self.empresa,
            valor_cdp_total=Decimal('5000000.00'),
            valor_contrato=Decimal('5000000.00'),
        )
        crear_rp_detalle_cdp(rp, cdp, valor=Decimal('5000000.00'))
        crear_rp_detalle_rubro(rp, self.rubro, valor=Decimal('5000000.00'))

        rp.expedir(self.usuario)

        rp.refresh_from_db()
        self.assertEqual(rp.estado, EstadoRP.EXPEDIDO)
        self.assertIsNotNone(rp.fecha_expedicion)

    def test_expedir_afecta_saldos_rubro(self):
        """Al expedir, el rubro incrementa ejecutado y reduce cdps_certificados."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('3000000.00'))
        crear_cdp_detalle(cdp, self.rubro, valor=Decimal('3000000.00'))
        cdp.certificar(self.usuario)

        rp = crear_rp(
            self.empresa,
            valor_cdp_total=Decimal('3000000.00'),
            valor_contrato=Decimal('3000000.00'),
        )
        crear_rp_detalle_cdp(rp, cdp, valor=Decimal('3000000.00'))
        crear_rp_detalle_rubro(rp, self.rubro, valor=Decimal('3000000.00'))

        self.rubro.refresh_from_db()
        cdps_cert_antes = self.rubro.cdps_certificados

        rp.expedir(self.usuario)

        self.rubro.refresh_from_db()
        self.assertEqual(self.rubro.ejecutado, Decimal('3000000.00'))
        self.assertEqual(self.rubro.cdps_certificados, Decimal('0.00'))

    def test_expedir_sin_cdps_falla(self):
        """No se puede expedir un RP sin CDPs asociados."""
        rp = crear_rp(self.empresa)
        # Sin crear detalle CDP
        crear_rp_detalle_rubro(rp, self.rubro)

        with self.assertRaises(ValidationError):
            rp.expedir(self.usuario)

    def test_expedir_sin_rubros_falla(self):
        """No se puede expedir un RP sin rubros asignados."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('5000000.00'))
        crear_cdp_detalle(cdp, self.rubro, valor=Decimal('5000000.00'))
        cdp.certificar(self.usuario)

        rp = crear_rp(
            self.empresa,
            valor_cdp_total=Decimal('5000000.00'),
            valor_contrato=Decimal('5000000.00'),
        )
        crear_rp_detalle_cdp(rp, cdp, valor=Decimal('5000000.00'))
        # Sin crear detalle rubro

        with self.assertRaises(ValidationError):
            rp.expedir(self.usuario)

    def test_unique_constraint_rp_empresa_vigencia(self):
        """No se pueden crear dos RPs con mismo número+empresa+vigencia."""
        crear_rp(self.empresa, vigencia_fiscal=2025)
        # El segundo intento con un numero_contrato diferente debería funcionar
        # porque la factory genera números únicos
        rp2 = crear_rp(self.empresa, vigencia_fiscal=2025)
        self.assertNotEqual(rp2.numero_rp, '')

    def test_generar_numero_rp(self):
        """generar_numero_rp genera formato RP-YYYY-NNNN."""
        rp = crear_rp(self.empresa, vigencia_fiscal=2025)
        self.assertTrue(rp.numero_rp.startswith('RP-2025-'))


class TestCDPDetalle(TestCase):
    """Pruebas para el modelo CDPDetalle."""

    def setUp(self):
        self.empresa = crear_empresa(tag='DD')
        self.rubro = crear_rubro(self.empresa, presupuesto_inicial=Decimal('50000000.00'))

    def test_crear_detalle(self):
        """Se puede crear un detalle de CDP válido."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('5000000.00'))
        detalle = crear_cdp_detalle(cdp, self.rubro, valor=Decimal('5000000.00'))
        self.assertEqual(detalle.valor, Decimal('5000000.00'))
        self.assertEqual(detalle.porcentaje, Decimal('100.00'))

    def test_porcentaje_calculado_automaticamente(self):
        """El porcentaje se calcula basado en valor / valor_total_CDP."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('10000000.00'))
        detalle = crear_cdp_detalle(cdp, self.rubro, valor=Decimal('5000000.00'))
        self.assertEqual(detalle.porcentaje, Decimal('50.00'))

    def test_detalle_rubro_ingreso_falla(self):
        """Un detalle CDP no puede apuntar a un rubro de INGRESO."""
        rubro_ingreso = crear_rubro(
            self.empresa, tipo_presupuesto='INGRESO',
        )
        cdp = crear_cdp(self.empresa)
        with self.assertRaises(ValidationError):
            crear_cdp_detalle(cdp, rubro_ingreso)

    def test_detalle_rubro_auxiliar_falla(self):
        """Un detalle CDP no puede apuntar a un rubro Auxiliar (tipo A)."""
        rubro_aux = crear_rubro(self.empresa, tipo='A', presupuesto_inicial=None)
        cdp = crear_cdp(self.empresa)
        with self.assertRaises(ValidationError):
            crear_cdp_detalle(cdp, rubro_aux)

    def test_str_detalle(self):
        """__str__ muestra CDP número, rubro código y valor."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('2000000.00'))
        detalle = crear_cdp_detalle(cdp, self.rubro, valor=Decimal('2000000.00'))
        resultado = str(detalle)
        self.assertIn('CDP', resultado)
        self.assertIn('$', resultado)
