"""
Tests unitarios para el servicio de cálculo de viáticos.
Capa de dominio — lógica pura, sin Django.
"""
from decimal import Decimal
from datetime import date

from django.test import TestCase

from apps.viaticos.domain.services.calculo_viaticos_service import CalculoViaticosService
from apps.viaticos.domain.entities.escala_viaticos_entity import (
    EscalaViaticosEntity,
    RangoEscalaEntity,
)


def _crear_escala_test():
    """Crea una escala de prueba basada en Resolución 003/2025."""
    return EscalaViaticosEntity(
        id=1,
        rangos=[
            RangoEscalaEntity(
                id=1, numero=1,
                salario_desde=Decimal('0'),
                salario_hasta=Decimal('2000000'),
                valor_diario_dentro_depto=Decimal('80000'),
                valor_diario_fuera_depto=Decimal('120000'),
            ),
            RangoEscalaEntity(
                id=2, numero=2,
                salario_desde=Decimal('2000001'),
                salario_hasta=Decimal('4000000'),
                valor_diario_dentro_depto=Decimal('120000'),
                valor_diario_fuera_depto=Decimal('180000'),
            ),
            RangoEscalaEntity(
                id=3, numero=3,
                salario_desde=Decimal('4000001'),
                salario_hasta=None,  # en adelante
                valor_diario_dentro_depto=Decimal('180000'),
                valor_diario_fuera_depto=Decimal('250000'),
            ),
        ],
    )


class TestCalculoDias(TestCase):
    def test_un_dia(self):
        dias = CalculoViaticosService.calcular_dias(date(2026, 5, 1), date(2026, 5, 1))
        self.assertEqual(dias, 1)

    def test_tres_dias(self):
        dias = CalculoViaticosService.calcular_dias(date(2026, 5, 1), date(2026, 5, 3))
        self.assertEqual(dias, 3)

    def test_fechas_invertidas(self):
        with self.assertRaises(ValueError):
            CalculoViaticosService.calcular_dias(date(2026, 5, 5), date(2026, 5, 1))


class TestFactorPernoctacion(TestCase):
    def test_con_pernocta(self):
        self.assertEqual(
            CalculoViaticosService.obtener_factor_pernoctacion(True),
            Decimal('1.00'),
        )

    def test_sin_pernocta(self):
        self.assertEqual(
            CalculoViaticosService.obtener_factor_pernoctacion(False),
            Decimal('0.50'),
        )


class TestValorDiario(TestCase):
    def setUp(self):
        self.escala = _crear_escala_test()

    def test_rango_1_dentro_depto(self):
        valor = CalculoViaticosService.obtener_valor_diario(
            self.escala, Decimal('1500000'), 'DENTRO_DEPTO'
        )
        self.assertEqual(valor, Decimal('80000'))

    def test_rango_1_fuera_depto(self):
        valor = CalculoViaticosService.obtener_valor_diario(
            self.escala, Decimal('1500000'), 'FUERA_DEPTO'
        )
        self.assertEqual(valor, Decimal('120000'))

    def test_rango_2_dentro_depto(self):
        valor = CalculoViaticosService.obtener_valor_diario(
            self.escala, Decimal('3000000'), 'DENTRO_DEPTO'
        )
        self.assertEqual(valor, Decimal('120000'))

    def test_rango_3_sin_tope(self):
        valor = CalculoViaticosService.obtener_valor_diario(
            self.escala, Decimal('6000000'), 'FUERA_DEPTO'
        )
        self.assertEqual(valor, Decimal('250000'))

    def test_salario_fuera_rango(self):
        """Si no hay rango que cubra el salario, debe lanzar error."""
        escala_vacia = EscalaViaticosEntity(id=1, rangos=[])
        with self.assertRaises(ValueError):
            CalculoViaticosService.obtener_valor_diario(
                escala_vacia, Decimal('1500000'), 'DENTRO_DEPTO'
            )


class TestCalculoCompleto(TestCase):
    def setUp(self):
        self.escala = _crear_escala_test()

    def test_calculo_3_dias_con_pernocta(self):
        resultado = CalculoViaticosService.calcular_viatico(
            escala=self.escala,
            salario_base=Decimal('1500000'),
            tipo_destino='DENTRO_DEPTO',
            fecha_inicio=date(2026, 5, 1),
            fecha_fin=date(2026, 5, 3),
            pernocta=True,
        )
        self.assertEqual(resultado['dias_comision'], 3)
        self.assertEqual(resultado['valor_diario_viatico'], Decimal('80000'))
        self.assertEqual(resultado['factor_pernoctacion'], Decimal('1.00'))
        self.assertEqual(resultado['subtotal_viaticos'], Decimal('240000'))  # 80k × 1.00 × 3
        self.assertEqual(resultado['valor_total'], Decimal('240000'))

    def test_calculo_sin_pernocta(self):
        resultado = CalculoViaticosService.calcular_viatico(
            escala=self.escala,
            salario_base=Decimal('1500000'),
            tipo_destino='DENTRO_DEPTO',
            fecha_inicio=date(2026, 5, 1),
            fecha_fin=date(2026, 5, 3),
            pernocta=False,
        )
        self.assertEqual(resultado['subtotal_viaticos'], Decimal('120000'))  # 80k × 0.50 × 3
        self.assertEqual(resultado['valor_total'], Decimal('120000'))

    def test_calculo_con_transporte(self):
        resultado = CalculoViaticosService.calcular_viatico(
            escala=self.escala,
            salario_base=Decimal('3000000'),
            tipo_destino='FUERA_DEPTO',
            fecha_inicio=date(2026, 5, 1),
            fecha_fin=date(2026, 5, 5),
            pernocta=True,
            valor_transporte=Decimal('200000'),
        )
        # 180k × 1.00 × 5 = 900k + 200k transporte = 1'100k
        self.assertEqual(resultado['subtotal_viaticos'], Decimal('900000'))
        self.assertEqual(resultado['valor_total'], Decimal('1100000'))


class TestReintegro(TestCase):
    def test_sin_reintegro(self):
        reintegro = CalculoViaticosService.calcular_reintegro(
            valor_diario=Decimal('80000'),
            factor_pernoctacion=Decimal('1.00'),
            dias_comision=5,
            dias_reales=5,
        )
        self.assertEqual(reintegro, Decimal('0'))

    def test_con_reintegro(self):
        reintegro = CalculoViaticosService.calcular_reintegro(
            valor_diario=Decimal('80000'),
            factor_pernoctacion=Decimal('1.00'),
            dias_comision=5,
            dias_reales=3,
        )
        self.assertEqual(reintegro, Decimal('160000'))  # 80k × 1.00 × 2

    def test_reintegro_sin_pernocta(self):
        reintegro = CalculoViaticosService.calcular_reintegro(
            valor_diario=Decimal('80000'),
            factor_pernoctacion=Decimal('0.50'),
            dias_comision=5,
            dias_reales=3,
        )
        self.assertEqual(reintegro, Decimal('80000'))  # 80k × 0.50 × 2


class TestFechaLimiteLegalizacion(TestCase):
    def test_3_dias(self):
        fecha = CalculoViaticosService.calcular_fecha_limite_legalizacion(
            date(2026, 5, 10), 3
        )
        self.assertEqual(fecha, date(2026, 5, 13))

    def test_10_dias(self):
        fecha = CalculoViaticosService.calcular_fecha_limite_legalizacion(
            date(2026, 5, 10), 10
        )
        self.assertEqual(fecha, date(2026, 5, 20))
