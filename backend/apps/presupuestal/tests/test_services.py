"""
Tests unitarios: Servicios y lógica de negocio del módulo presupuestal

Cubre:
  - Flujo CDP -> RP: certificación de CDP y expedición de RP
  - Manejo de saldos presupuestales en el ciclo completo
  - Anulación de CDP/RP y liberación de saldos
  - Cálculo de diferencias CDP-contrato

Para ejecutar:
    python manage.py test apps.presupuestal.tests.test_services -v 2 --keepdb
"""

from decimal import Decimal

from django.test import TestCase
from django.core.exceptions import ValidationError

from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP
from apps.presupuestal.infrastructure.models.rp.rp_model import EstadoRP

from apps.presupuestal.tests.factories import (
    crear_empresa,
    crear_usuario,
    crear_rubro,
    crear_cdp,
    crear_cdp_detalle,
    crear_rp,
    crear_rp_detalle_cdp,
    crear_rp_detalle_rubro,
)


class TestFlujoCDPCertificacion(TestCase):
    """Pruebas del flujo de certificación de CDPs y su efecto en los saldos."""

    def setUp(self):
        self.empresa = crear_empresa(tag='FCERT')
        self.usuario = crear_usuario(self.empresa)
        self.rubro = crear_rubro(
            self.empresa,
            presupuesto_inicial=Decimal('100000000.00'),
        )

    def test_certificar_reduce_disponible(self):
        """Certificar un CDP reduce el disponible del rubro."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('10000000.00'))
        crear_cdp_detalle(cdp, self.rubro, valor=Decimal('10000000.00'))

        self.rubro.refresh_from_db()
        disponible_antes = self.rubro.disponible

        cdp.certificar(self.usuario)

        self.rubro.refresh_from_db()
        self.assertEqual(
            self.rubro.disponible,
            disponible_antes - Decimal('10000000.00'),
        )

    def test_multiples_cdps_reducen_disponible_acumulado(self):
        """Múltiples CDPs reducen el disponible acumulativamente."""
        cdp1 = crear_cdp(self.empresa, valor_total=Decimal('5000000.00'))
        crear_cdp_detalle(cdp1, self.rubro, valor=Decimal('5000000.00'))
        cdp1.certificar(self.usuario)

        cdp2 = crear_cdp(self.empresa, valor_total=Decimal('3000000.00'))
        crear_cdp_detalle(cdp2, self.rubro, valor=Decimal('3000000.00'))
        cdp2.certificar(self.usuario)

        self.rubro.refresh_from_db()
        self.assertEqual(self.rubro.cdps_certificados, Decimal('8000000.00'))

    def test_cdp_no_puede_exceder_disponible(self):
        """Un CDP no puede certificarse si su valor excede el disponible."""
        rubro_pequeno = crear_rubro(
            self.empresa,
            presupuesto_inicial=Decimal('1000000.00'),
        )
        cdp = crear_cdp(self.empresa, valor_total=Decimal('5000000.00'))
        crear_cdp_detalle(cdp, rubro_pequeno, valor=Decimal('5000000.00'))

        with self.assertRaises(ValidationError):
            cdp.certificar(self.usuario)

    def test_anular_cdp_certificado_restaura_disponible(self):
        """Anular un CDP certificado restaura el disponible del rubro."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('8000000.00'))
        crear_cdp_detalle(cdp, self.rubro, valor=Decimal('8000000.00'))
        cdp.certificar(self.usuario)

        self.rubro.refresh_from_db()
        disponible_despues_cert = self.rubro.disponible

        cdp.anular(self.usuario, 'Test anulacion')

        self.rubro.refresh_from_db()
        self.assertEqual(
            self.rubro.disponible,
            disponible_despues_cert + Decimal('8000000.00'),
        )
        self.assertEqual(self.rubro.cdps_certificados, Decimal('0.00'))


class TestFlujoRPExpedicion(TestCase):
    """Pruebas del flujo de expedición de RPs y su efecto en los saldos."""

    def setUp(self):
        self.empresa = crear_empresa(tag='FEXP')
        self.usuario = crear_usuario(self.empresa)
        self.rubro = crear_rubro(
            self.empresa,
            presupuesto_inicial=Decimal('50000000.00'),
        )

    def _preparar_cdp_certificado(self, valor: Decimal):
        """Helper: crea y certifica un CDP."""
        cdp = crear_cdp(self.empresa, valor_total=valor)
        crear_cdp_detalle(cdp, self.rubro, valor=valor)
        cdp.certificar(self.usuario)
        return cdp

    def _preparar_rp_completo(self, cdp, valor_contrato: Decimal):
        """Helper: crea un RP completo con CDP y rubros."""
        rp = crear_rp(
            self.empresa,
            valor_cdp_total=cdp.valor_total,
            valor_contrato=valor_contrato,
        )
        crear_rp_detalle_cdp(rp, cdp, valor=cdp.valor_total)
        crear_rp_detalle_rubro(rp, self.rubro, valor=valor_contrato)
        return rp

    def test_expedir_mueve_saldo_de_certificado_a_ejecutado(self):
        """Al expedir, el saldo pasa de cdps_certificados a ejecutado."""
        cdp = self._preparar_cdp_certificado(Decimal('10000000.00'))
        rp = self._preparar_rp_completo(cdp, Decimal('10000000.00'))

        self.rubro.refresh_from_db()
        cert_antes = self.rubro.cdps_certificados

        rp.expedir(self.usuario)

        self.rubro.refresh_from_db()
        self.assertEqual(self.rubro.ejecutado, Decimal('10000000.00'))
        self.assertEqual(self.rubro.cdps_certificados, Decimal('0.00'))

    def test_expedir_no_cambia_disponible_total(self):
        """La expedición mueve de certificado a ejecutado; el disponible no cambia."""
        cdp = self._preparar_cdp_certificado(Decimal('5000000.00'))

        self.rubro.refresh_from_db()
        disponible_antes = self.rubro.disponible

        rp = self._preparar_rp_completo(cdp, Decimal('5000000.00'))
        rp.expedir(self.usuario)

        self.rubro.refresh_from_db()
        # El disponible no debería cambiar ya que solo se mueve de
        # cdps_certificados a ejecutado
        self.assertEqual(self.rubro.disponible, disponible_antes)

    def test_anular_rp_expedido_restaura_cdps_certificados(self):
        """Anular un RP expedido restaura cdps_certificados del rubro."""
        cdp = self._preparar_cdp_certificado(Decimal('7000000.00'))
        rp = self._preparar_rp_completo(cdp, Decimal('7000000.00'))
        rp.expedir(self.usuario)

        self.rubro.refresh_from_db()
        self.assertEqual(self.rubro.ejecutado, Decimal('7000000.00'))

        rp.anular(self.usuario, 'Test anulacion RP')

        self.rubro.refresh_from_db()
        self.assertEqual(self.rubro.ejecutado, Decimal('0.00'))
        self.assertEqual(self.rubro.cdps_certificados, Decimal('7000000.00'))

    def test_expedir_con_cdp_no_certificado_falla(self):
        """No se puede expedir un RP si el CDP no está certificado."""
        cdp = crear_cdp(self.empresa, valor_total=Decimal('5000000.00'))
        crear_cdp_detalle(cdp, self.rubro, valor=Decimal('5000000.00'))
        # CDP en ELABORADO, no certificado

        rp = crear_rp(
            self.empresa,
            valor_cdp_total=Decimal('5000000.00'),
            valor_contrato=Decimal('5000000.00'),
        )
        crear_rp_detalle_cdp(rp, cdp, valor=Decimal('5000000.00'))
        crear_rp_detalle_rubro(rp, self.rubro, valor=Decimal('5000000.00'))

        with self.assertRaises(ValidationError):
            rp.expedir(self.usuario)


class TestDiferenciasCDPContrato(TestCase):
    """Pruebas del cálculo de diferencias CDP - Contrato."""

    def setUp(self):
        self.empresa = crear_empresa(tag='FDIF')

    def test_diferencia_cero_valores_iguales(self):
        """Si CDP == contrato, diferencia es 0."""
        rp = crear_rp(
            self.empresa,
            valor_cdp_total=Decimal('5000000.00'),
            valor_contrato=Decimal('5000000.00'),
        )
        self.assertEqual(rp.valor_diferencia, Decimal('0.00'))

    def test_diferencia_positiva(self):
        """Si CDP > contrato, la diferencia es positiva."""
        rp = crear_rp(
            self.empresa,
            valor_cdp_total=Decimal('10000000.00'),
            valor_contrato=Decimal('8500000.00'),
        )
        self.assertEqual(rp.valor_diferencia, Decimal('1500000.00'))

    def test_calcular_diferencia_metodo(self):
        """calcular_diferencia() retorna el valor correcto."""
        rp = crear_rp(
            self.empresa,
            valor_cdp_total=Decimal('7000000.00'),
            valor_contrato=Decimal('6000000.00'),
        )
        self.assertEqual(rp.calcular_diferencia(), Decimal('1000000.00'))

    def test_porcentaje_ejecucion_sin_obligaciones(self):
        """Sin obligaciones, el porcentaje de ejecución es 0."""
        rp = crear_rp(self.empresa, valor_contrato=Decimal('5000000.00'))
        self.assertEqual(rp.porcentaje_ejecucion, 0.0)

    def test_saldo_disponible_sin_obligaciones(self):
        """Sin obligaciones, saldo disponible es igual al valor contrato."""
        rp = crear_rp(self.empresa, valor_contrato=Decimal('8000000.00'))
        self.assertEqual(rp.saldo_disponible, Decimal('8000000.00'))


class TestFlujoCDPRPCompleto(TestCase):
    """Pruebas de integración del flujo completo CDP -> RP."""

    def setUp(self):
        self.empresa = crear_empresa(tag='FULL')
        self.usuario = crear_usuario(self.empresa)
        self.rubro = crear_rubro(
            self.empresa,
            presupuesto_inicial=Decimal('100000000.00'),
        )

    def test_flujo_completo_cdp_certificar_rp_expedir(self):
        """
        Flujo completo:
        1. Crear CDP -> certificar -> rubro reserva
        2. Crear RP -> expedir -> rubro compromete
        """
        # 1. CDP
        cdp = crear_cdp(self.empresa, valor_total=Decimal('15000000.00'))
        crear_cdp_detalle(cdp, self.rubro, valor=Decimal('15000000.00'))
        cdp.certificar(self.usuario)

        self.rubro.refresh_from_db()
        self.assertEqual(self.rubro.cdps_certificados, Decimal('15000000.00'))
        self.assertEqual(self.rubro.ejecutado, Decimal('0.00'))

        # 2. RP
        rp = crear_rp(
            self.empresa,
            valor_cdp_total=Decimal('15000000.00'),
            valor_contrato=Decimal('15000000.00'),
        )
        crear_rp_detalle_cdp(rp, cdp, valor=Decimal('15000000.00'))
        crear_rp_detalle_rubro(rp, self.rubro, valor=Decimal('15000000.00'))
        rp.expedir(self.usuario)

        # 3. Verificar saldos finales
        self.rubro.refresh_from_db()
        self.assertEqual(self.rubro.ejecutado, Decimal('15000000.00'))
        self.assertEqual(self.rubro.cdps_certificados, Decimal('0.00'))
        self.assertEqual(
            self.rubro.disponible,
            Decimal('100000000.00') - Decimal('15000000.00'),
        )
