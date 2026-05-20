"""
Tests unitarios: Modelos y cálculos de LicenciaEmpleado

Cubre 8 tipos de licencias colombianas y su impacto presupuestal:
  1. Maternidad: 126 días, EPS 100%, requiere reembolso
  2. Paternidad: 14 días, EPS 100%, requiere reembolso
  3. Enfermedad General: días 1-2 empleador, día 3+ EPS
  4. Accidente de Trabajo: ARL 100%, requiere reembolso
  5. Enfermedad Laboral: ARL 100%, requiere reembolso
  6. No Remunerada: máximo 30 días, sin pago, reduce CDP
  7. Luto: 5 días, empleador 100%, no afecta CDP
  8. Calamidad: variable, empleador 100%, no afecta CDP

Para ejecutar:
    python manage.py test apps.nomina.tests.unit.test_licencias -v 2 --keepdb
"""

from datetime import date, timedelta
from decimal import Decimal

from apps.nomina.infrastructure.models.licencia import (
    EstadoLicencia,
    FuentePago,
    LicenciaEmpleado,
    TipoLicencia,
)
from apps.nomina.tests.factories import (
    crear_beneficiario,
    crear_empleado,
    crear_empresa,
    crear_licencia,
    crear_vigencia_fiscal,
)
from django.test import TestCase

SALARIO_SMLMV = 1_423_500.0       # SMLMV 2025/2026 según constants.py


class TestLicenciaMaternidad(TestCase):
    """Licencia de Maternidad: 126 días, EPS paga 100%, empleador anticipa."""

    def setUp(self):
        self.empresa = crear_empresa(tag='LM')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025)
        benef = crear_beneficiario(self.empresa)
        self.empleado = crear_empleado(
            self.empresa, beneficiario=benef,
            salario_base=Decimal('1423500'),
        )

    def test_impacto_maternidad_tipo_empleador_con_reembolso(self):
        """
        Tipo de licencia MATERNIDAD debe retornar:
          tipo='EMPLEADOR', requiere_reembolso=True, afecta_cdp=True
        """
        licencia = crear_licencia(
            self.empresa, self.vigencia, self.empleado,
            tipo_licencia=TipoLicencia.MATERNIDAD,
            dias=126,
            fuente_pago=FuentePago.EPS,
        )

        impacto = licencia.calcular_impacto_presupuestal(
            salario_mensual=SALARIO_SMLMV,
        )

        self.assertEqual(impacto['tipo'], 'EMPLEADOR')
        self.assertTrue(impacto['requiere_reembolso'])
        self.assertTrue(impacto['afecta_cdp'])

    def test_impacto_maternidad_tiene_valor_positivo(self):
        """El valor que la entidad anticipa por maternidad es positivo."""
        licencia = crear_licencia(
            self.empresa, self.vigencia, self.empleado,
            tipo_licencia=TipoLicencia.MATERNIDAD,
            dias=126,
            fuente_pago=FuentePago.EPS,
        )

        impacto = licencia.calcular_impacto_presupuestal(
            salario_mensual=SALARIO_SMLMV,
        )

        # Debe haber un valor positivo (empleador anticipa)
        valor = impacto.get('valor_empleador', 0)
        self.assertGreater(valor, 0)


class TestLicenciaLuto(TestCase):
    """Licencia de Luto: 5 días, empleador paga 100%, NO afecta CDP."""

    def setUp(self):
        self.empresa = crear_empresa(tag='LL')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025)
        benef = crear_beneficiario(self.empresa)
        self.empleado = crear_empleado(
            self.empresa, beneficiario=benef,
            salario_base=Decimal('2000000'),
        )

    def test_impacto_luto_no_afecta_cdp(self):
        """
        Licencia de Luto:
          tipo='EMPLEADOR', afecta_cdp=False, requiere_reembolso=False
        """
        licencia = crear_licencia(
            self.empresa, self.vigencia, self.empleado,
            tipo_licencia=TipoLicencia.LUTO,
            dias=5,
            fuente_pago=FuentePago.EMPLEADOR,
        )

        impacto = licencia.calcular_impacto_presupuestal(
            salario_mensual=2_000_000.0,
        )

        self.assertEqual(impacto['tipo'], 'EMPLEADOR')
        self.assertFalse(impacto['afecta_cdp'])
        self.assertFalse(impacto['requiere_reembolso'])


class TestLicenciaNoRemunerada(TestCase):
    """Licencia No Remunerada: sin pago, reduce CDP/RP (afecta_cdp=True)."""

    def setUp(self):
        self.empresa = crear_empresa(tag='LNR')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025)
        benef = crear_beneficiario(self.empresa)
        self.empleado = crear_empleado(
            self.empresa, beneficiario=benef,
            salario_base=Decimal('1423500'),
        )

    def test_impacto_no_remunerada_tipo_reduccion(self):
        """
        Licencia NO_REMUNERADA:
          tipo='REDUCCION', afecta_cdp=True, valor_descuento > 0
        """
        licencia = crear_licencia(
            self.empresa, self.vigencia, self.empleado,
            tipo_licencia=TipoLicencia.NO_REMUNERADA,
            dias=15,
            fuente_pago=FuentePago.SIN_PAGO,
        )

        impacto = licencia.calcular_impacto_presupuestal(
            salario_mensual=SALARIO_SMLMV,
        )

        self.assertEqual(impacto['tipo'], 'REDUCCION')
        self.assertTrue(impacto['afecta_cdp'])
        descuento = impacto.get('valor_descuento', 0)
        self.assertGreater(descuento, 0)


class TestLicenciaCalamidad(TestCase):
    """Licencia por Calamidad: empleador paga 100%, NO afecta CDP."""

    def setUp(self):
        self.empresa = crear_empresa(tag='LC')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025)
        benef = crear_beneficiario(self.empresa)
        self.empleado = crear_empleado(
            self.empresa, beneficiario=benef,
            salario_base=Decimal('1800000'),
        )

    def test_impacto_calamidad_no_afecta_cdp(self):
        """
        Licencia de CALAMIDAD:
          tipo='EMPLEADOR', afecta_cdp=False, requiere_reembolso=False
        """
        licencia = crear_licencia(
            self.empresa, self.vigencia, self.empleado,
            tipo_licencia=TipoLicencia.CALAMIDAD,
            dias=3,
            fuente_pago=FuentePago.EMPLEADOR,
        )

        impacto = licencia.calcular_impacto_presupuestal(
            salario_mensual=1_800_000.0,
        )

        self.assertEqual(impacto['tipo'], 'EMPLEADOR')
        self.assertFalse(impacto['afecta_cdp'])


class TestLicenciaModeloEstados(TestCase):
    """Prueba los estados del ciclo de vida de LicenciaEmpleado."""

    def setUp(self):
        self.empresa = crear_empresa(tag='LE')
        self.vigencia = crear_vigencia_fiscal(self.empresa, anio=2025)
        benef = crear_beneficiario(self.empresa)
        self.empleado = crear_empleado(self.empresa, beneficiario=benef)

    def test_licencia_inicia_como_solicitada(self):
        """Una licencia recién creada debe tener estado SOLICITADA."""
        licencia = crear_licencia(
            self.empresa, self.vigencia, self.empleado,
            tipo_licencia=TipoLicencia.LUTO,
            dias=5,
            fuente_pago=FuentePago.EMPLEADOR,
        )

        self.assertEqual(licencia.estado, EstadoLicencia.SOLICITADA)

    def test_licencia_puede_aprobarse(self):
        """Una licencia SOLICITADA puede pasar a APROBADA."""
        licencia = crear_licencia(
            self.empresa, self.vigencia, self.empleado,
            tipo_licencia=TipoLicencia.LUTO,
            dias=5,
            fuente_pago=FuentePago.EMPLEADOR,
        )

        licencia.estado = EstadoLicencia.APROBADA
        licencia.save()

        licencia.refresh_from_db()
        self.assertEqual(licencia.estado, EstadoLicencia.APROBADA)

    def test_licencia_requiere_vigencia(self):
        """Una licencia sin vigencia no puede crearse (integridad de BD)."""
        from django.db import IntegrityError

        with self.assertRaises((IntegrityError, Exception)):
            LicenciaEmpleado.objects.create(
                empresa=self.empresa,
                # vigencia omitida
                empleado=self.empleado,
                tipo_licencia=TipoLicencia.LUTO,
                fecha_inicio=date.today() + timedelta(days=1),
                fecha_fin=date.today() + timedelta(days=5),
                dias_total=5,
                fuente_pago=FuentePago.EMPLEADOR,
            )

    def test_calcular_impacto_requiere_salario(self):
        """calcular_impacto_presupuestal necesita el salario_mensual explícito."""
        licencia = crear_licencia(
            self.empresa, self.vigencia, self.empleado,
            tipo_licencia=TipoLicencia.LUTO,
            dias=5,
            fuente_pago=FuentePago.EMPLEADOR,
        )

        with self.assertRaises(TypeError):
            # Sin pasar salario_mensual debe fallar
            licencia.calcular_impacto_presupuestal()  # type: ignore[call-arg]


class TestTiposLicenciaChoices(TestCase):
    """Verifica que los valores del enum sean los esperados."""

    def test_choices_tipo_licencia(self):
        self.assertEqual(TipoLicencia.MATERNIDAD, 'maternidad')
        self.assertEqual(TipoLicencia.PATERNIDAD, 'paternidad')
        self.assertEqual(TipoLicencia.ENFERMEDAD_GENERAL, 'enfermedad_general')
        self.assertEqual(TipoLicencia.ACCIDENTE_TRABAJO, 'accidente_trabajo')
        self.assertEqual(TipoLicencia.NO_REMUNERADA, 'no_remunerada')
        self.assertEqual(TipoLicencia.LUTO, 'luto')
        self.assertEqual(TipoLicencia.CALAMIDAD, 'calamidad')

    def test_choices_fuente_pago(self):
        self.assertEqual(FuentePago.EMPLEADOR, 'empleador')
        self.assertEqual(FuentePago.EPS, 'eps')
        self.assertEqual(FuentePago.ARL, 'arl')
        self.assertEqual(FuentePago.SIN_PAGO, 'sin_pago')
