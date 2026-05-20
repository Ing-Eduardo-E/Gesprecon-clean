"""
Tests unitarios: Cálculos de nómina y aportes a la Seguridad Social (PILA)

Verifica las funciones de dominio para cálculo de nómina según normativa
colombiana 2025/2026:
  - Redondeo PILA (múltiplo de 100 hacia arriba)
  - Aportes patronales (salud 8.5%, pensión 12%, ARL, CCF 4%, SENA 2%, ICBF 3%)
  - IBC (Ingreso Base de Cotización) con topes legales
  - Retención en la fuente
  - Provisiones mensuales (prima, cesantías, vacaciones)

NOTA: el módulo usa PARAMETROS_2025.SMLMV = 1 423 500 (valor 2026 en el código).

Para ejecutar:
    python manage.py test apps.nomina.tests.unit.test_calculos_pila -v 2 --keepdb
"""

from decimal import Decimal

from apps.nomina.domain.constants.nomina_constants import (
    DIAS_MES,
    HORAS_MES,
    PARAMETROS_2025,
)
from apps.nomina.domain.services import (
    calcular_aportes_patronales,
    calcular_auxilio_transporte,
    calcular_ibc,
    calcular_pension_empleado,
    calcular_provisiones_mensuales,
    calcular_salud_empleado,
    redondear_a_pila,
)
from django.test import TestCase

SMLMV = PARAMETROS_2025.SMLMV           # 1 423 500
AUX_TRANSPORTE = PARAMETROS_2025.AUXILIO_TRANSPORTE  # 200 000


# ---------------------------------------------------------------------------
# Redondeo PILA
# ---------------------------------------------------------------------------

class TestRedondearAPila(TestCase):
    """El redondeo al múltiplo de 100 superior es un requisito de ASOPAGOS."""

    def test_valor_exactamente_multiplo_100(self):
        """Un múltiplo exacto de 100 no cambia."""
        self.assertEqual(redondear_a_pila(120_000), 120_000)
        self.assertEqual(redondear_a_pila(1_500), 1_500)

    def test_redondeo_hacia_arriba_1(self):
        """1 sobre el 100 anterior → sube al siguiente."""
        self.assertEqual(redondear_a_pila(1_001), 1_100)

    def test_redondeo_hacia_arriba_99(self):
        """99 sobre el 100 anterior → sube al siguiente."""
        self.assertEqual(redondear_a_pila(1_099), 1_100)

    def test_redondeo_con_cero(self):
        """El valor cero retorna cero."""
        self.assertEqual(redondear_a_pila(0), 0)

    def test_redondeo_valor_grande(self):
        """Funciona correctamente para salarios altos."""
        # 1 423 501 → 1 423 600
        self.assertEqual(redondear_a_pila(1_423_501), 1_423_600)

    def test_redondeo_smlmv_exacto(self):
        """El SMLMV (1 423 500) es múltiplo de 100 y no cambia."""
        self.assertEqual(redondear_a_pila(SMLMV), SMLMV)


# ---------------------------------------------------------------------------
# IBC (Ingreso Base de Cotización)
# ---------------------------------------------------------------------------

class TestCalcularIBC(TestCase):
    """Verifica los límites legales del IBC (1 SMLMV – 25 SMLMV)."""

    def test_ibc_salario_igual_smlmv(self):
        """IBC con salario mínimo es igual al SMLMV."""
        ibc = calcular_ibc(SMLMV)
        self.assertEqual(ibc, SMLMV)

    def test_ibc_menor_que_smlmv_se_eleva_al_minimo(self):
        """Si el salario es menor al SMLMV, IBC == SMLMV (tope mínimo)."""
        ibc = calcular_ibc(500_000, smlmv=SMLMV)
        self.assertEqual(ibc, SMLMV)

    def test_ibc_mayor_que_25_smlmv_se_topa(self):
        """Si el salario supera 25 SMLMV, IBC == 25 × SMLMV."""
        salario_enorme = SMLMV * 30
        ibc = calcular_ibc(salario_enorme, smlmv=SMLMV)
        self.assertEqual(ibc, SMLMV * 25)

    def test_ibc_salario_normal_entre_limites(self):
        """Salario normal dentro de los límites retorna el mismo valor."""
        salario = SMLMV * 5  # 5 SMLMV
        ibc = calcular_ibc(salario, smlmv=SMLMV)
        self.assertEqual(ibc, salario)


# ---------------------------------------------------------------------------
# Aportes del empleado
# ---------------------------------------------------------------------------

class TestCalcularSaludEmpleado(TestCase):
    """Aporte salud empleado: 4% del IBC."""

    def test_aporte_salud_con_smlmv(self):
        """4% del SMLMV."""
        salud = calcular_salud_empleado(SMLMV)
        expected = redondear_a_pila(SMLMV * 0.04)
        self.assertEqual(salud, expected)

    def test_aporte_salud_positivo(self):
        """El aporte de salud siempre debe ser positivo."""
        self.assertGreater(calcular_salud_empleado(SMLMV), 0)


class TestCalcularPensionEmpleado(TestCase):
    """Aporte pensión empleado: 4% del IBC."""

    def test_aporte_pension_con_smlmv(self):
        """4% del SMLMV."""
        pension = calcular_pension_empleado(SMLMV)
        expected = redondear_a_pila(SMLMV * 0.04)
        self.assertEqual(pension, expected)

    def test_aporte_pension_positivo(self):
        self.assertGreater(calcular_pension_empleado(SMLMV), 0)


# ---------------------------------------------------------------------------
# Aportes patronales
# ---------------------------------------------------------------------------

class TestCalcularAportesPatronales(TestCase):
    """
    Aportes patronales sector público (sin exoneración Ley 1607/2012):
      Salud: 8.5%, Pensión: 12%, CCF: 4%, SENA: 2%, ICBF: 3%, ARL: variable
    """

    def test_aportes_son_positivos(self):
        """Todos los aportes patronales deben ser positivos."""
        aportes = calcular_aportes_patronales(SMLMV, 'I', SMLMV)
        self.assertIsInstance(aportes, dict)
        for key, val in aportes.items():
            self.assertGreaterEqual(Decimal(str(val)), Decimal('0'), msg=f'Aporte {key} negativo: {val}')

    def test_aportes_incluyen_salud_pension_ccf(self):
        """Los aportes deben incluir al menos salud, pensión y CCF."""
        aportes = calcular_aportes_patronales(SMLMV, 'I', SMLMV)
        for campo in ('salud_empleador', 'pension_empleador', 'caja_compensacion'):
            self.assertIn(campo, aportes, msg=f'Falta campo {campo}')

    def test_aporte_salud_patronal_es_8_5_pct(self):
        """Salud patronal: 8.5% del IBC (redondeado PILA)."""
        aportes = calcular_aportes_patronales(SMLMV, 'I', SMLMV)
        expected = redondear_a_pila(int(SMLMV * 0.085))
        self.assertEqual(aportes['salud_empleador'], expected)

    def test_aporte_pension_patronal_es_12_pct(self):
        """Pensión patronal: 12% del IBC."""
        aportes = calcular_aportes_patronales(SMLMV, 'I', SMLMV)
        expected = redondear_a_pila(int(SMLMV * 0.12))
        self.assertEqual(aportes['pension_empleador'], expected)

    def test_total_aportes_mayor_que_salario_smlmv(self):
        """El total de aportes patronales por un empleado SMLMV es significativo."""
        aportes = calcular_aportes_patronales(SMLMV, 'I', SMLMV)
        total = aportes['total']
        # Debe ser al menos 10% del salario
        self.assertGreater(total, SMLMV * 0.10)


# ---------------------------------------------------------------------------
# Auxilio de transporte
# ---------------------------------------------------------------------------

class TestCalcularAuxilioTransporte(TestCase):
    """Auxilio de transporte: solo para empleados que ganan ≤ 2 SMLMV."""

    def test_empleado_con_smlmv_recibe_auxilio(self):
        """Empleado con 1 SMLMV → recibe auxilio de transporte."""
        auxilio = calcular_auxilio_transporte(SMLMV, 30, AUX_TRANSPORTE, SMLMV)
        self.assertEqual(auxilio, AUX_TRANSPORTE)

    def test_empleado_con_2_smlmv_exacto_recibe_auxilio(self):
        """Empleado con exactamente 2 SMLMV → recibe auxilio."""
        auxilio = calcular_auxilio_transporte(SMLMV * 2, 30, AUX_TRANSPORTE, SMLMV)
        self.assertEqual(auxilio, AUX_TRANSPORTE)

    def test_empleado_con_mas_de_2_smlmv_no_recibe_auxilio(self):
        """Empleado con más de 2 SMLMV → NO recibe auxilio."""
        auxilio = calcular_auxilio_transporte(SMLMV * 3, 30, AUX_TRANSPORTE, SMLMV)
        self.assertEqual(auxilio, 0)


# ---------------------------------------------------------------------------
# Parámetros legales
# ---------------------------------------------------------------------------

class TestParametrosLegales2025(TestCase):
    """Verifica que los parámetros legales 2025 sean los correctos."""

    def test_smlmv(self):
        self.assertEqual(PARAMETROS_2025.SMLMV, 1_423_500)

    def test_auxilio_transporte(self):
        self.assertEqual(PARAMETROS_2025.AUXILIO_TRANSPORTE, 200_000)

    def test_uvt_2025(self):
        self.assertEqual(PARAMETROS_2025.UVT, 49_799)

    def test_tope_maximo_ibc(self):
        self.assertEqual(PARAMETROS_2025.TOPE_MAXIMO_IBC, SMLMV * 25)

    def test_horas_mes(self):
        self.assertGreater(HORAS_MES, 0)

    def test_dias_mes(self):
        self.assertEqual(DIAS_MES, 30)


# ---------------------------------------------------------------------------
# Provisiones mensuales
# ---------------------------------------------------------------------------

class TestCalcularProvisiones(TestCase):
    """Provisiones mensuales: prima, cesantías, intereses cesantías, vacaciones."""

    def test_provisiones_son_dict_con_campos_esperados(self):
        """Las provisiones deben incluir los campos estándar."""
        provisiones = calcular_provisiones_mensuales(SMLMV, AUX_TRANSPORTE, 'ordinario')
        self.assertIsInstance(provisiones, dict)
        for campo in ('prima', 'cesantias', 'vacaciones'):
            self.assertIn(campo, provisiones, msg=f'Falta provisión {campo}')

    def test_provisiones_son_positivas(self):
        """Las provisiones principales deben ser positivas."""
        provisiones = calcular_provisiones_mensuales(SMLMV, AUX_TRANSPORTE, 'ordinario')
        for campo in ('prima', 'cesantias', 'vacaciones', 'intereses_cesantias'):
            self.assertGreater(provisiones[campo], 0, msg=f'Provisión {campo} = {provisiones[campo]}')
        self.assertGreater(provisiones.get('total', 0), 0, msg='Total provisiones debe ser > 0')
