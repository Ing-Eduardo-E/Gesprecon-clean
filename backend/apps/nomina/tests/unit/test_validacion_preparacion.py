"""
Tests unitarios: ValidacionPreparacionNominaService

Cubre los 3 pasos de validación de preparación de nómina:
  Paso 1: Beneficiarios (empleados activos con datos completos)
  Paso 2: Parámetros generales (SMLMV, auxilio transporte)
  Paso 3: Rubros presupuestales vinculados (7 conceptos obligatorios)

Para ejecutar:
    python manage.py test apps.nomina.tests.unit.test_validacion_preparacion -v 2 --keepdb
"""

from apps.nomina.application.services.validacion_preparacion_service import (
    ResultadoValidacion,
    ValidacionPreparacionNominaService,
)
from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_empleado,
    crear_empresa,
    crear_parametro_nomina,
    crear_vigencia_fiscal,
    crear_vinculos_rubros_completos,
)
from django.test import TestCase


class TestValidacionPaso1Beneficiarios(TestCase):
    """Pruebas para el Paso 1: Beneficiarios/Empleados activos."""

    def setUp(self):
        self.empresa = crear_empresa(tag='V1')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')
        self.service = ValidacionPreparacionNominaService(self.empresa.id)

    def test_falla_sin_empleados(self):
        """Sin empleados activos la validación devuelve valido=False."""
        resultado = self.service.validar_paso_1_beneficiarios()

        self.assertIsInstance(resultado, ResultadoValidacion)
        self.assertFalse(resultado.valido)
        self.assertIn('activos', resultado.mensaje.lower())

    def test_pasa_con_empleado_activo_completo(self):
        """Con al menos 1 empleado activo con datos completos pasa el Paso 1."""
        benef = crear_beneficiario(self.empresa)
        crear_empleado(self.empresa, beneficiario=benef)

        resultado = self.service.validar_paso_1_beneficiarios()

        self.assertTrue(resultado.valido)
        self.assertGreaterEqual(resultado.detalles.get('empleados_completos', 0), 1)

    def test_detalles_incluyen_conteo(self):
        """Los detalles deben incluir la cantidad de empleados activos."""
        benef = crear_beneficiario(self.empresa)
        crear_empleado(self.empresa, beneficiario=benef)

        resultado = self.service.validar_paso_1_beneficiarios()

        self.assertIn('empleados_activos', resultado.detalles)
        self.assertGreaterEqual(resultado.detalles['empleados_activos'], 1)

    def test_no_incluye_empleados_de_otra_empresa(self):
        """Los empleados de otras empresas no deben afectar la validación."""
        otra_empresa = crear_empresa(tag='OTRA')
        otra_vigencia = crear_vigencia_fiscal(otra_empresa, anio=2025, estado='ABIERTA')
        benef_otro = crear_beneficiario(otra_empresa)
        crear_empleado(otra_empresa, beneficiario=benef_otro)

        # La empresa propia no tiene empleados
        resultado = self.service.validar_paso_1_beneficiarios()

        self.assertFalse(resultado.valido)


class TestValidacionPaso2Parametros(TestCase):
    """Pruebas para el Paso 2: Parámetros generales de nómina."""

    def setUp(self):
        self.empresa = crear_empresa(tag='V2')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')
        self.service = ValidacionPreparacionNominaService(self.empresa.id)

    def test_falla_sin_vigencia_abierta(self):
        """Sin vigencia ABIERTA el servicio reporta el error."""
        empresa_sin_vigencia = crear_empresa(tag='SV')
        service_sin_vig = ValidacionPreparacionNominaService(empresa_sin_vigencia.id)

        resultado = service_sin_vig.validar_paso_2_parametros()

        self.assertFalse(resultado.valido)
        self.assertIn('ABIERTA', resultado.mensaje)

    def test_falla_sin_parametros_configurados(self):
        """Sin ParametroNomina configurado la validación falla."""
        resultado = self.service.validar_paso_2_parametros()

        self.assertFalse(resultado.valido)
        self.assertIn('parámetros', resultado.mensaje.lower())

    def test_pasa_con_parametros_completos(self):
        """Con ParametroNomina completo el Paso 2 pasa."""
        crear_parametro_nomina(self.empresa, self.vigencia, anio=2025)

        resultado = self.service.validar_paso_2_parametros()

        self.assertTrue(resultado.valido, msg=f'Resultado: {resultado.mensaje}')
        self.assertIn('smlmv', resultado.detalles)

    def test_detalles_incluyen_smlmv(self):
        """Los detalles deben incluir el SMLMV configurado."""
        crear_parametro_nomina(self.empresa, self.vigencia, anio=2025)

        resultado = self.service.validar_paso_2_parametros()

        self.assertEqual(resultado.detalles['smlmv'], 1423500.0)

    def test_no_usa_parametros_de_otra_empresa(self):
        """Solo usa los parámetros de la empresa correcta."""
        otra_empresa = crear_empresa(tag='OTRA2')
        otra_vigencia = crear_vigencia_fiscal(otra_empresa, anio=2025, estado='ABIERTA')
        crear_parametro_nomina(otra_empresa, otra_vigencia, anio=2025)

        resultado = self.service.validar_paso_2_parametros()

        self.assertFalse(resultado.valido)


class TestValidacionPaso3Rubros(TestCase):
    """Pruebas para el Paso 3: Rubros presupuestales vinculados."""

    def setUp(self):
        self.empresa = crear_empresa(tag='V3')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')
        self.service = ValidacionPreparacionNominaService(self.empresa.id)

    def test_falla_sin_vinculos(self):
        """Sin ningún vínculo rubro-concepto la validación falla."""
        resultado = self.service.validar_paso_3_rubros()

        self.assertFalse(resultado.valido)

    def test_falla_con_vinculos_incompletos(self):
        """Con menos de los 7 conceptos obligatorios la validación falla."""
        from apps.nomina.infrastructure.models.vinculo_rubro import VinculoRubroNomina
        from apps.nomina.tests.factories import crear_rubro_presupuestal

        # Crear solo 3 de 7 conceptos
        conceptos_requeridos = VinculoRubroNomina.conceptos_requeridos()
        for i, concepto in enumerate(conceptos_requeridos[:3]):
            rubro = crear_rubro_presupuestal(self.empresa, self.vigencia.anio)
            VinculoRubroNomina.objects.create(
                empresa=self.empresa,
                vigencia=self.vigencia,
                rubro_presupuestal=rubro,
                concepto_nomina=concepto,
                codigo_concepto=f'CON-{i+1:02d}',
                nombre_concepto=f'Concepto {concepto}',
            )

        resultado = self.service.validar_paso_3_rubros()

        self.assertFalse(resultado.valido)
        self.assertGreater(len(resultado.detalles.get('conceptos_faltantes', [])), 0)

    def test_pasa_con_7_vinculos_completos(self):
        """Con los 7 conceptos vinculados el Paso 3 pasa."""
        crear_vinculos_rubros_completos(self.empresa, self.vigencia)

        resultado = self.service.validar_paso_3_rubros()

        self.assertTrue(resultado.valido, msg=f'Resultado: {resultado.mensaje}')

    def test_detalles_con_vinculos_completos(self):
        """Los detalles deben incluir la lista de vínculos activos."""
        crear_vinculos_rubros_completos(self.empresa, self.vigencia)

        resultado = self.service.validar_paso_3_rubros()

        self.assertTrue(resultado.valido)
        self.assertEqual(resultado.detalles.get('vinculos_activos'), 7)


class TestValidacionParaGenerarCDPAnual(TestCase):
    """
    Prueba la validación completa previa a la generación de CDPs anuales.
    Requiere que los 3 pasos estén completos.
    """

    def setUp(self):
        self.empresa = crear_empresa(tag='VG')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025, estado='ABIERTA')

    def test_empresa_sin_preparacion_no_puede_generar_cdps(self):
        """Sin ningún paso completado la empresa no está lista para CDPs."""
        service = ValidacionPreparacionNominaService(self.empresa.id)

        # Si el servicio tiene un método de validación global, usarlo
        resultado = service.validar_paso_1_beneficiarios()
        self.assertFalse(resultado.valido)

    def test_empresa_con_todo_preparado_puede_avanzar(self):
        """Empresa con los 3 pasos completos debe pasar todas las validaciones."""
        benef = crear_beneficiario(self.empresa)
        crear_empleado(self.empresa, beneficiario=benef)
        crear_parametro_nomina(self.empresa, self.vigencia, anio=2025)
        crear_vinculos_rubros_completos(self.empresa, self.vigencia)

        service = ValidacionPreparacionNominaService(self.empresa.id)

        r1 = service.validar_paso_1_beneficiarios()
        r2 = service.validar_paso_2_parametros()
        r3 = service.validar_paso_3_rubros()

        self.assertTrue(r1.valido, msg=f'Paso 1: {r1.mensaje}')
        self.assertTrue(r2.valido, msg=f'Paso 2: {r2.mensaje}')
        self.assertTrue(r3.valido, msg=f'Paso 3: {r3.mensaje}')
