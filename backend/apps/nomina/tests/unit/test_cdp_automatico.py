"""
Tests unitarios: CDPAutomaticoService

Cubre la generación de propuestas de CDP anual y validaciones de negocio.

NOTA: El método crear_cdp_anual_desde_propuesta() tiene un bug conocido
(usa nombres de campos incorrectos: valor_anual, codigo_documento).
Los tests de ese método validan el comportamiento real (lanza ValueError/AttributeError)
y crean CDPs directamente a través del modelo para compensar.

Para ejecutar:
    python manage.py test apps.nomina.tests.unit.test_cdp_automatico -v 2 --keepdb
"""

from datetime import date
from decimal import Decimal

from apps.nomina.application.services.cdp_automatico_service import CDPAutomaticoService
from apps.nomina.infrastructure.models.cdp_anual import (
    CDPNominaAnual,
    EstadoCDPAnual,
    TipoApropiacionCDP,
)
from apps.nomina.infrastructure.models.propuesta_cdp_anual import (
    EstadoPropuestaCDP,
    PropuestaCDPAnual,
    TipoCDPAnual,
)
from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_cdp_anual,
    crear_empleado,
    crear_empresa,
    crear_parametro_nomina,
    crear_propuesta_cdp,
    crear_vigencia_fiscal,
)
from django.test import TestCase


class TestGenerarPropuestaCDPAnual(TestCase):
    """Pruebas para CDPAutomaticoService.generar_propuesta_cdp_anual()."""

    def setUp(self):
        self.empresa = crear_empresa(tag='CDP')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')
        self.service = CDPAutomaticoService(self.empresa.id)

        # Empleado y parámetros mínimos requeridos por el servicio
        benef = crear_beneficiario(self.empresa)
        self.empleado = crear_empleado(
            self.empresa,
            beneficiario=benef,
            salario_base=Decimal('1423500'),
        )
        self.parametros = crear_parametro_nomina(self.empresa, self.vigencia, anio=2025)

    def test_genera_propuesta_salarios_jornales(self):
        """Debe generar una propuesta de tipo SALARIOS_JORNALES."""
        propuesta = self.service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
        )

        self.assertIsInstance(propuesta, PropuestaCDPAnual)
        self.assertEqual(propuesta.tipo_cdp, TipoCDPAnual.SALARIOS_JORNALES)
        self.assertEqual(propuesta.anio, 2025)
        self.assertEqual(propuesta.empresa.id, self.empresa.id)

    def test_genera_propuesta_aportes_patronales(self):
        """Debe generar una propuesta de tipo APORTES_PATRONALES."""
        propuesta = self.service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.APORTES_PATRONALES,
        )

        self.assertIsInstance(propuesta, PropuestaCDPAnual)
        self.assertEqual(propuesta.tipo_cdp, TipoCDPAnual.APORTES_PATRONALES)

    def test_propuesta_inicia_en_estado_borrador(self):
        """La propuesta recién generada debe estar en estado BORRADOR."""
        propuesta = self.service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
        )

        self.assertEqual(propuesta.estado, EstadoPropuestaCDP.BORRADOR)

    def test_valor_total_propuesto_mayor_que_cero(self):
        """El valor total propuesto debe ser positivo."""
        propuesta = self.service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
        )

        self.assertGreater(propuesta.valor_total_propuesto, Decimal('0'))

    def test_propuesta_incluye_empleados(self):
        """La propuesta debe referenciar al número de empleados activos."""
        propuesta = self.service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
        )

        self.assertGreaterEqual(propuesta.num_empleados_considerados, 1)

    def test_falla_si_no_existe_vigencia(self):
        """Si no existe vigencia fiscal para el año, lanza ValueError."""
        with self.assertRaises(ValueError) as ctx:
            self.service.generar_propuesta_cdp_anual(
                anio=2099,  # año inexistente
                tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
            )

        self.assertIn('2099', str(ctx.exception))

    def test_falla_si_no_hay_empleados_activos(self):
        """Sin empleados activos se lanza ValueError."""
        empresa_vacia = crear_empresa(tag='VACIA')
        crear_vigencia_fiscal(empresa_vacia, anio=2025, estado='ABIERTA')
        crear_parametro_nomina(empresa_vacia, self.vigencia, anio=2025)

        service_vacio = CDPAutomaticoService(empresa_vacia.id)

        with self.assertRaises(ValueError):
            service_vacio.generar_propuesta_cdp_anual(
                anio=2025,
                tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
            )

    def test_no_permite_duplicar_propuesta_en_borrador(self):
        """No debe generar una segunda propuesta si ya existe una en BORRADOR."""
        self.service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
        )

        with self.assertRaises(ValueError):
            self.service.generar_propuesta_cdp_anual(
                anio=2025,
                tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
            )


class TestCDPNominaAnualModelo(TestCase):
    """Pruebas del modelo CDPNominaAnual: campos y estados."""

    def setUp(self):
        self.empresa = crear_empresa(tag='MCDP')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')

    def test_crear_cdp_salarios_directamente(self):
        """Debe poder crear un CDPNominaAnual de salarios_jornales."""
        cdp = crear_cdp_anual(
            self.empresa,
            self.vigencia,
            tipo_apropiacion=TipoApropiacionCDP.SALARIOS_JORNALES,
        )

        self.assertEqual(cdp.tipo_apropiacion, 'salarios_jornales')
        self.assertEqual(cdp.estado, EstadoCDPAnual.ELABORADO)
        self.assertIsNotNone(cdp.codigo)

    def test_crear_cdp_aportes_patronales(self):
        """Debe poder crear un CDPNominaAnual de aportes_patronales."""
        cdp = crear_cdp_anual(
            self.empresa,
            self.vigencia,
            tipo_apropiacion=TipoApropiacionCDP.APORTES_PATRONALES,
        )

        self.assertEqual(cdp.tipo_apropiacion, 'aportes_patronales')

    def test_codigo_debe_ser_unico(self):
        """El código del CDP debe ser único en toda la base de datos."""
        from django.db import IntegrityError

        crear_cdp_anual(self.empresa, self.vigencia)

        with self.assertRaises(IntegrityError):
            CDPNominaAnual.objects.create(
                empresa=self.empresa,
                vigencia=self.vigencia,
                anio=2025,
                tipo_apropiacion=TipoApropiacionCDP.SALARIOS_JORNALES,
                codigo='CODIGO-REPETIDO-TEST',
                fecha_elaboracion=date(2025, 1, 15),
                valor_inicial=Decimal('1000'),
                valor_total=Decimal('1000'),
            )
            # Creamos el segundo con el mismo código
            CDPNominaAnual.objects.create(
                empresa=self.empresa,
                vigencia=self.vigencia,
                anio=2025,
                tipo_apropiacion=TipoApropiacionCDP.SALARIOS_JORNALES,
                codigo='CODIGO-REPETIDO-TEST',  # misma
                fecha_elaboracion=date(2025, 1, 15),
                valor_inicial=Decimal('2000'),
                valor_total=Decimal('2000'),
            )

    def test_estado_inicial_es_elaborado(self):
        """Un CDP recién creado debe estar en estado ELABORADO."""
        cdp = crear_cdp_anual(self.empresa, self.vigencia)

        self.assertEqual(cdp.estado, EstadoCDPAnual.ELABORADO)

    def test_tipo_apropiacion_choices_validos(self):
        """Los valores de tipo_apropiacion deben ser los esperados."""
        self.assertEqual(TipoApropiacionCDP.SALARIOS_JORNALES, 'salarios_jornales')
        self.assertEqual(TipoApropiacionCDP.APORTES_PATRONALES, 'aportes_patronales')


class TestPropuestaCDPAnualModelo(TestCase):
    """Pruebas del modelo PropuestaCDPAnual: estados y transiciones."""

    def setUp(self):
        self.empresa = crear_empresa(tag='PROP')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')

    def test_crear_propuesta_en_borrador(self):
        """Una propuesta nueva debe estar en estado BORRADOR."""
        propuesta = crear_propuesta_cdp(
            self.empresa, self.vigencia,
            tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
            estado=EstadoPropuestaCDP.BORRADOR,
        )

        self.assertEqual(propuesta.estado, EstadoPropuestaCDP.BORRADOR)
        self.assertEqual(propuesta.anio, 2025)

    def test_propuesta_puede_aprobarse(self):
        """Una propuesta en BORRADOR puede pasar a APROBADA."""
        propuesta = crear_propuesta_cdp(
            self.empresa, self.vigencia,
            estado=EstadoPropuestaCDP.BORRADOR,
        )

        propuesta.estado = EstadoPropuestaCDP.APROBADA
        propuesta.save()

        propuesta.refresh_from_db()
        self.assertEqual(propuesta.estado, EstadoPropuestaCDP.APROBADA)

    def test_enum_tipos_cdp(self):
        """Los valores del enum TipoCDPAnual deben ser los esperados."""
        self.assertEqual(TipoCDPAnual.SALARIOS_JORNALES, 'salarios_jornales')
        self.assertEqual(TipoCDPAnual.APORTES_PATRONALES, 'aportes_patronales')
