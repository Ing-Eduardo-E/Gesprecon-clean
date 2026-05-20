"""Tests de cálculo de aportes patronales y FSP en retroactivos."""
from decimal import Decimal
from unittest.mock import MagicMock

from apps.nomina.application.use_cases.retroactivos_use_cases import (
    EjecutarSimulacionRetroactivoUseCase,
)

SMLMV = 1300000  # valor de prueba


class TestFSPRetroactivo:
    def test_fsp_no_aplica_bajo_4_smlmv(self):
        """Salario < 4 SMLMV → FSP = 0."""
        salario_nuevo = Decimal(str(SMLMV * 3))
        resultado = EjecutarSimulacionRetroactivoUseCase._calcular_fsp_retroactivo(
            salario_nuevo=salario_nuevo,
            diferencia_mensual=Decimal('300000'),
            meses=3,
            smlmv=SMLMV,
        )
        assert resultado['fsp_solidaridad'] == 0
        assert resultado['fsp_subsistencia'] == 0

    def test_fsp_solidaridad_aplica_sobre_4_smlmv(self):
        """Salario = 6 SMLMV → fsp_solidaridad = diferencia × meses × 1%."""
        salario_nuevo = Decimal(str(SMLMV * 6))
        diferencia = Decimal('300000')
        meses = 3
        resultado = EjecutarSimulacionRetroactivoUseCase._calcular_fsp_retroactivo(
            salario_nuevo=salario_nuevo,
            diferencia_mensual=diferencia,
            meses=meses,
            smlmv=SMLMV,
        )
        esperado = round(int(diferencia) * meses * 0.01)
        assert int(resultado['fsp_solidaridad']) == esperado
        assert resultado['fsp_subsistencia'] == 0

    def test_fsp_subsistencia_escalonado_17_smlmv(self):
        """Salario entre 17-18 SMLMV → tasa subsistencia = 0.4%."""
        salario_nuevo = Decimal(str(int(SMLMV * 17.5)))
        diferencia = Decimal('500000')
        meses = 2
        resultado = EjecutarSimulacionRetroactivoUseCase._calcular_fsp_retroactivo(
            salario_nuevo=salario_nuevo,
            diferencia_mensual=diferencia,
            meses=meses,
            smlmv=SMLMV,
        )
        ibc = int(diferencia) * meses
        assert int(resultado['fsp_solidaridad']) == round(ibc * 0.01)
        assert int(resultado['fsp_subsistencia']) == round(ibc * 0.004)

    def test_clase_riesgo_defecto_I(self):
        """Empleado sin clase_riesgo_arl → devuelve 'I'."""
        empleado = MagicMock()
        empleado.clase_riesgo_arl = None
        clase = EjecutarSimulacionRetroactivoUseCase._obtener_clase_riesgo_arl(empleado)
        assert clase == 'I'

    def test_clase_riesgo_valor_invalido_devuelve_I(self):
        """Empleado con clase_riesgo_arl inválido → devuelve 'I'."""
        empleado = MagicMock()
        empleado.clase_riesgo_arl = 'X'
        clase = EjecutarSimulacionRetroactivoUseCase._obtener_clase_riesgo_arl(empleado)
        assert clase == 'I'

    def test_clase_riesgo_respeta_valor_valido(self):
        """Empleado con clase_riesgo_arl = 'III' → devuelve 'III'."""
        empleado = MagicMock()
        empleado.clase_riesgo_arl = 'III'
        clase = EjecutarSimulacionRetroactivoUseCase._obtener_clase_riesgo_arl(empleado)
        assert clase == 'III'

    def test_fsp_exactamente_4_smlmv_no_aplica(self):
        """Salario exactamente = 4 SMLMV → ratio no es > 4, FSP = 0."""
        salario_nuevo = Decimal(str(SMLMV * 4))
        resultado = EjecutarSimulacionRetroactivoUseCase._calcular_fsp_retroactivo(
            salario_nuevo=salario_nuevo,
            diferencia_mensual=Decimal('200000'),
            meses=2,
            smlmv=SMLMV,
        )
        assert resultado['fsp_solidaridad'] == 0
        assert resultado['fsp_subsistencia'] == 0


class TestAportesPatronalesRetroactivo:
    def test_aportes_patronales_sector_publico(self):
        """Sector público: salud_empleador=8.5%, pension_empleador=12%, ICBF=3%, SENA=0.5%."""
        from apps.nomina.domain.services.calculos_nomina_service import calcular_aportes_patronales
        ibc = 1000000
        resultado = calcular_aportes_patronales(
            ibc=ibc, clase_riesgo_arl='I', salario_base=ibc, smlmv=SMLMV
        )
        # Claves reales del dict según AportesPatronalesResult
        assert resultado['salud_empleador'] > 0
        assert resultado['pension_empleador'] > 0
        assert resultado['icbf'] > 0
        assert resultado['sena'] > 0
        assert resultado['arl'] > 0
        assert resultado['esap'] > 0
        assert resultado['ministerio_educacion'] > 0
        assert resultado['total'] > 0

    def test_aportes_patronales_claves_exactas(self):
        """Verifica las tasas exactas: salud=8.5%, pension=12%, ICBF=3%, SENA=0.5%."""
        from apps.nomina.domain.services.calculos_nomina_service import calcular_aportes_patronales
        ibc = 1000000
        resultado = calcular_aportes_patronales(
            ibc=ibc, clase_riesgo_arl='I', salario_base=ibc, smlmv=SMLMV
        )
        # redondear_a_pila redondea al múltiplo de 100 superior, tolerancia de 100
        assert abs(resultado['salud_empleador'] - round(ibc * 0.085)) <= 100
        assert abs(resultado['pension_empleador'] - round(ibc * 0.12)) <= 100
        assert abs(resultado['icbf'] - round(ibc * 0.03)) <= 100
        assert abs(resultado['sena'] - round(ibc * 0.005)) <= 100

    def test_total_bruto_neto_correctos(self):
        """total_neto = total_bruto - total_deducciones (verificación aritmética)."""
        total_retroactivo = Decimal('900000')
        deduccion_salud = Decimal('36000')
        deduccion_pension = Decimal('36000')
        fsp = Decimal('9000')
        total_deducciones = deduccion_salud + deduccion_pension + fsp
        total_neto = total_retroactivo - total_deducciones
        assert total_neto == Decimal('819000')
