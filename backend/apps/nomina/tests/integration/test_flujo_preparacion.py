"""
Tests de integración: Flujo completo de preparación de nómina

Simula el flujo de trabajo real del módulo de nómina:
  1. Creación de empresa y vigencia fiscal
  2. Registro de empleados (beneficiario → empleado)
  3. Configuración de parámetros generales (SMLMV, aux. transporte)
  4. Vinculación de rubros presupuestales a conceptos de nómina
  5. Validación de los 3 pasos
  6. Generación de propuesta de CDP anual

Las pruebas de integración verifican la coordinación entre:
  - Modelos ORM (persistencia)
  - Servicios de dominio (lógica de negocio)
  - Reglas de unicidad y aislamiento multi-tenant

Para ejecutar:
    python manage.py test apps.nomina.tests.integration.test_flujo_preparacion -v 2 --keepdb
"""

from decimal import Decimal

from apps.nomina.application.services.cdp_automatico_service import CDPAutomaticoService
from apps.nomina.application.services.validacion_preparacion_service import (
    ValidacionPreparacionNominaService,
)
from apps.nomina.infrastructure.models.propuesta_cdp_anual import (
    EstadoPropuestaCDP,
    TipoCDPAnual,
)
from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_empleado,
    crear_empresa,
    crear_estado_preparacion,
    crear_parametro_nomina,
    crear_usuario,
    crear_vigencia_fiscal,
    crear_vinculos_rubros_completos,
)
from django.test import TestCase


class TestFlujoPreparacionCompleto(TestCase):
    """
    Flujo de integración: empresa desde cero hasta propuesta de CDP.

    Ejecuta los 3 pasos de preparación de forma secuencial y verifica
    que cada paso valide correctamente antes de continuar.
    """

    def setUp(self):
        self.empresa = crear_empresa(tag='FLU')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')
        self.usuario = crear_usuario(self.empresa)
        self.service = ValidacionPreparacionNominaService(self.empresa.id)

    def test_flujo_paso_a_paso_completo(self):
        """
        Prueba el flujo completo paso a paso:
        Paso 1 falla → crear empleado → Paso 1 pasa
        Paso 2 falla → crear parámetros → Paso 2 pasa
        Paso 3 falla → crear vínculos → Paso 3 pasa
        → generar propuesta CDP
        """
        # ── Paso 1: Sin empleados ──────────────────────────────────────────
        r1 = self.service.validar_paso_1_beneficiarios()
        self.assertFalse(r1.valido, 'Paso 1 debería fallar sin empleados')

        # Crear empleado
        benef = crear_beneficiario(self.empresa)
        crear_empleado(self.empresa, beneficiario=benef)

        r1_after = self.service.validar_paso_1_beneficiarios()
        self.assertTrue(r1_after.valido, f'Paso 1: {r1_after.mensaje}')

        # ── Paso 2: Sin parámetros ─────────────────────────────────────────
        r2 = self.service.validar_paso_2_parametros()
        self.assertFalse(r2.valido, 'Paso 2 debería fallar sin parámetros')

        # Crear parámetros
        crear_parametro_nomina(self.empresa, self.vigencia, anio=2025)

        r2_after = self.service.validar_paso_2_parametros()
        self.assertTrue(r2_after.valido, f'Paso 2: {r2_after.mensaje}')

        # ── Paso 3: Sin vínculos ───────────────────────────────────────────
        r3 = self.service.validar_paso_3_rubros()
        self.assertFalse(r3.valido, 'Paso 3 debería fallar sin vínculos')

        # Crear vínculos
        crear_vinculos_rubros_completos(self.empresa, self.vigencia)

        r3_after = self.service.validar_paso_3_rubros()
        self.assertTrue(r3_after.valido, f'Paso 3: {r3_after.mensaje}')

        # ── Generar propuesta de CDP ───────────────────────────────────────
        cdp_service = CDPAutomaticoService(self.empresa.id)
        propuesta = cdp_service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
            usuario=self.usuario,
        )

        self.assertIsNotNone(propuesta)
        self.assertEqual(propuesta.estado, EstadoPropuestaCDP.BORRADOR)
        self.assertEqual(propuesta.empresa.id, self.empresa.id)
        self.assertGreater(propuesta.valor_total_propuesto, 0)

    def test_generacion_dos_propuestas_tipos_distintos(self):
        """
        Se pueden generar dos propuestas del mismo año
        si son de distinto tipo: SALARIOS y APORTES.
        """
        # Preparar empresa
        benef = crear_beneficiario(self.empresa)
        crear_empleado(self.empresa, beneficiario=benef)
        crear_parametro_nomina(self.empresa, self.vigencia, anio=2025)

        cdp_service = CDPAutomaticoService(self.empresa.id)

        propuesta_sal = cdp_service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
        )
        propuesta_apo = cdp_service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.APORTES_PATRONALES,
        )

        self.assertNotEqual(propuesta_sal.id, propuesta_apo.id)
        self.assertEqual(propuesta_sal.tipo_cdp, TipoCDPAnual.SALARIOS_JORNALES)
        self.assertEqual(propuesta_apo.tipo_cdp, TipoCDPAnual.APORTES_PATRONALES)

    def test_aislamiento_multi_tenant(self):
        """
        Los datos de una empresa no afectan la validación de otra empresa.
        """
        # Empresa A: preparada
        benef = crear_beneficiario(self.empresa)
        crear_empleado(self.empresa, beneficiario=benef)
        crear_parametro_nomina(self.empresa, self.vigencia, anio=2025)
        crear_vinculos_rubros_completos(self.empresa, self.vigencia)

        # Empresa B: no preparada
        empresa_b = crear_empresa(tag='TENANTB')
        crear_vigencia_fiscal(empresa_b, anio=2025, estado='ABIERTA')
        service_b = ValidacionPreparacionNominaService(empresa_b.id)

        r1_b = service_b.validar_paso_1_beneficiarios()
        self.assertFalse(r1_b.valido, 'Empresa B no debería pasar el Paso 1')

    def test_estado_preparacion_puede_crearse_y_actualizarse(self):
        """El EstadoPreparacionNomina refleja el avance real del proceso."""
        estado = crear_estado_preparacion(self.empresa, self.vigencia, anio=2025)

        self.assertFalse(estado.paso_1_beneficiarios_creados)
        self.assertFalse(estado.paso_2_parametros_generales)
        self.assertFalse(estado.paso_3_rubros_vinculados)

        # Simular completar pasos
        estado.paso_1_beneficiarios_creados = True
        estado.save()

        estado.refresh_from_db()
        self.assertTrue(estado.paso_1_beneficiarios_creados)
        self.assertFalse(estado.paso_2_parametros_generales)

    def test_porcentaje_completado_cero_al_inicio(self):
        """Un estado de preparación nuevo tiene 0% de completado."""
        estado = crear_estado_preparacion(self.empresa, self.vigencia, anio=2025)

        porcentaje = estado.porcentaje_completado
        self.assertEqual(porcentaje, 0.0)

    def test_porcentaje_completado_100_con_todos_los_pasos(self):
        """Con los 3 pasos completos el porcentaje debe ser 100%."""
        estado = crear_estado_preparacion(self.empresa, self.vigencia, anio=2025)
        estado.paso_1_beneficiarios_creados = True
        estado.paso_2_parametros_generales = True
        estado.paso_3_rubros_vinculados = True
        estado.save()

        self.assertAlmostEqual(estado.porcentaje_completado, 100.0, delta=0.1)


class TestFlujoMultiplesEmpleados(TestCase):
    """
    Tests de integración con varios empleados y distintos salarios.
    """

    def setUp(self):
        self.empresa = crear_empresa(tag='MULTI')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')

    def test_propuesta_cdp_aumenta_con_mas_empleados(self):
        """
        Con más empleados el valor total propuesto del CDP debe ser mayor.
        """
        # Empresa con 1 empleado
        crear_parametro_nomina(self.empresa, self.vigencia, anio=2025)
        benef1 = crear_beneficiario(self.empresa)
        crear_empleado(
            self.empresa, beneficiario=benef1,
            salario_base=Decimal('1423500'),
        )

        service = CDPAutomaticoService(self.empresa.id)
        propuesta_1emp = service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
        )
        valor_1 = propuesta_1emp.valor_total_propuesto

        # Rechazar la primera para poder generar la segunda
        propuesta_1emp.estado = 'rechazada'
        propuesta_1emp.save()

        # Agregar empleado 2
        benef2 = crear_beneficiario(self.empresa)
        crear_empleado(
            self.empresa, beneficiario=benef2,
            salario_base=Decimal('2000000'),
        )

        propuesta_2emp = service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
        )
        valor_2 = propuesta_2emp.valor_total_propuesto

        self.assertGreater(valor_2, valor_1)

    def test_propuesta_incluye_empleados_ids(self):
        """La propuesta debe registrar los IDs de los empleados considerados."""
        crear_parametro_nomina(self.empresa, self.vigencia, anio=2025)
        benef = crear_beneficiario(self.empresa)
        empleado = crear_empleado(self.empresa, beneficiario=benef)

        service = CDPAutomaticoService(self.empresa.id)
        propuesta = service.generar_propuesta_cdp_anual(
            anio=2025,
            tipo_cdp=TipoCDPAnual.SALARIOS_JORNALES,
        )

        self.assertIn(empleado.pk, propuesta.empleados_ids)
