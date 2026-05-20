"""
Tests unitarios para el validador de herencia de cronogramas
Pruebas de las 6 reglas de validación del dominio.
"""
from decimal import Decimal
from datetime import date, timedelta
from django.test import TestCase

from apps.presupuestal.domain.validators.cronograma_herencia_validator import (
    CronogramaHerenciaValidator
)
from apps.presupuestal.domain.entities.cronograma_pago_op_entity import (
    CronogramaPagoOPEntity
)


class TestCronogramaHerenciaValidator(TestCase):
    """Tests para las validaciones de herencia de cronogramas"""
    
    def _crear_cuota(
        self,
        numero_cuota: int,
        valor: Decimal,
        porcentaje: Decimal,
        fecha: date,
        op_id: int = 1,
        cuota_origen_id: int = None
    ) -> CronogramaPagoOPEntity:
        """Helper para crear entidades de cuota"""
        return CronogramaPagoOPEntity(
            id=None,
            op_id=op_id,
            cuota_origen_rp_id=cuota_origen_id or numero_cuota,
            numero_cuota=numero_cuota,
            valor_cuota=valor,
            porcentaje_cuota=porcentaje,
            descripcion=f'Cuota {numero_cuota}',
            fecha_pago_programada=fecha,
            estado='PENDIENTE',
            fecha_pago_real=None,
            config_dias_laborales_snapshot=None,
            created_at=None
        )

    # ===================== TESTS DE SUMA DE VALORES =====================
    
    def test_validar_suma_valores_exitoso(self):
        """Debe pasar cuando la suma de cuotas coincide con el valor total"""
        cuotas = [
            self._crear_cuota(1, Decimal('500000.00'), Decimal('50.00'), date(2025, 1, 15)),
            self._crear_cuota(2, Decimal('500000.00'), Decimal('50.00'), date(2025, 2, 15)),
        ]
        
        # No debe lanzar excepción
        CronogramaHerenciaValidator.validar_suma_valores(cuotas, Decimal('1000000.00'))

    def test_validar_suma_valores_con_tolerancia(self):
        """Debe pasar con diferencias dentro de la tolerancia (0.01)"""
        cuotas = [
            self._crear_cuota(1, Decimal('333333.33'), Decimal('33.33'), date(2025, 1, 15)),
            self._crear_cuota(2, Decimal('333333.33'), Decimal('33.33'), date(2025, 2, 15)),
            self._crear_cuota(3, Decimal('333333.34'), Decimal('33.34'), date(2025, 3, 15)),
        ]
        
        # No debe lanzar excepción (diferencia de 0.00)
        CronogramaHerenciaValidator.validar_suma_valores(cuotas, Decimal('1000000.00'))

    def test_validar_suma_valores_falla_diferencia_grande(self):
        """Debe fallar cuando la diferencia es mayor a la tolerancia"""
        cuotas = [
            self._crear_cuota(1, Decimal('500000.00'), Decimal('50.00'), date(2025, 1, 15)),
        ]
        
        with self.assertRaises(ValueError) as context:
            CronogramaHerenciaValidator.validar_suma_valores(cuotas, Decimal('1000000.00'))
        
        self.assertIn('no coincide', str(context.exception))

    # ===================== TESTS DE NÚMEROS CONSECUTIVOS =====================

    def test_validar_numero_cuotas_consecutivos_exitoso(self):
        """Debe pasar con números consecutivos desde 1"""
        cuotas = [
            self._crear_cuota(1, Decimal('300000.00'), Decimal('30.00'), date(2025, 1, 15)),
            self._crear_cuota(2, Decimal('300000.00'), Decimal('30.00'), date(2025, 2, 15)),
            self._crear_cuota(3, Decimal('400000.00'), Decimal('40.00'), date(2025, 3, 15)),
        ]
        
        # No debe lanzar excepción
        CronogramaHerenciaValidator.validar_numero_cuotas(cuotas)

    def test_validar_numero_cuotas_orden_desordenado_ok(self):
        """Debe pasar aunque las cuotas estén desordenadas en la lista"""
        cuotas = [
            self._crear_cuota(3, Decimal('400000.00'), Decimal('40.00'), date(2025, 3, 15)),
            self._crear_cuota(1, Decimal('300000.00'), Decimal('30.00'), date(2025, 1, 15)),
            self._crear_cuota(2, Decimal('300000.00'), Decimal('30.00'), date(2025, 2, 15)),
        ]
        
        # No debe lanzar excepción
        CronogramaHerenciaValidator.validar_numero_cuotas(cuotas)

    def test_validar_numero_cuotas_falla_vacio(self):
        """Debe fallar con lista vacía"""
        with self.assertRaises(ValueError) as context:
            CronogramaHerenciaValidator.validar_numero_cuotas([])
        
        self.assertIn('al menos una cuota', str(context.exception))

    def test_validar_numero_cuotas_falla_no_desde_uno(self):
        """Debe fallar si no empieza desde 1"""
        cuotas = [
            self._crear_cuota(2, Decimal('500000.00'), Decimal('50.00'), date(2025, 1, 15)),
            self._crear_cuota(3, Decimal('500000.00'), Decimal('50.00'), date(2025, 2, 15)),
        ]
        
        with self.assertRaises(ValueError) as context:
            CronogramaHerenciaValidator.validar_numero_cuotas(cuotas)
        
        self.assertIn('consecutivos', str(context.exception))

    def test_validar_numero_cuotas_falla_duplicados(self):
        """Debe fallar con números duplicados"""
        cuotas = [
            self._crear_cuota(1, Decimal('500000.00'), Decimal('50.00'), date(2025, 1, 15)),
            self._crear_cuota(1, Decimal('500000.00'), Decimal('50.00'), date(2025, 2, 15)),
        ]
        
        with self.assertRaises(ValueError) as context:
            CronogramaHerenciaValidator.validar_numero_cuotas(cuotas)
        
        self.assertIn('duplicados', str(context.exception))

    def test_validar_numero_cuotas_falla_salto(self):
        """Debe fallar si hay saltos en la secuencia"""
        cuotas = [
            self._crear_cuota(1, Decimal('300000.00'), Decimal('30.00'), date(2025, 1, 15)),
            self._crear_cuota(3, Decimal('700000.00'), Decimal('70.00'), date(2025, 3, 15)),
        ]
        
        with self.assertRaises(ValueError) as context:
            CronogramaHerenciaValidator.validar_numero_cuotas(cuotas)
        
        self.assertIn('consecutivos', str(context.exception))

    # ===================== TESTS DE FECHAS CRONOLÓGICAS =====================

    def test_validar_fechas_cronologicas_exitoso(self):
        """Debe pasar con fechas en orden cronológico"""
        cuotas = [
            self._crear_cuota(1, Decimal('300000.00'), Decimal('30.00'), date(2025, 1, 15)),
            self._crear_cuota(2, Decimal('300000.00'), Decimal('30.00'), date(2025, 2, 15)),
            self._crear_cuota(3, Decimal('400000.00'), Decimal('40.00'), date(2025, 3, 15)),
        ]
        
        # No debe lanzar excepción
        CronogramaHerenciaValidator.validar_fechas_cronologicas(cuotas)

    def test_validar_fechas_cronologicas_cuota_unica(self):
        """Debe pasar con una sola cuota"""
        cuotas = [
            self._crear_cuota(1, Decimal('1000000.00'), Decimal('100.00'), date(2025, 1, 15)),
        ]
        
        # No debe lanzar excepción
        CronogramaHerenciaValidator.validar_fechas_cronologicas(cuotas)

    def test_validar_fechas_cronologicas_falla_orden_incorrecto(self):
        """Debe fallar con fechas en orden incorrecto"""
        cuotas = [
            self._crear_cuota(1, Decimal('500000.00'), Decimal('50.00'), date(2025, 3, 15)),  # Después
            self._crear_cuota(2, Decimal('500000.00'), Decimal('50.00'), date(2025, 1, 15)),  # Antes
        ]
        
        with self.assertRaises(ValueError) as context:
            CronogramaHerenciaValidator.validar_fechas_cronologicas(cuotas)
        
        self.assertIn('no es anterior', str(context.exception))

    def test_validar_fechas_cronologicas_falla_fechas_iguales(self):
        """Debe fallar con fechas iguales en cuotas consecutivas"""
        misma_fecha = date(2025, 2, 15)
        cuotas = [
            self._crear_cuota(1, Decimal('500000.00'), Decimal('50.00'), misma_fecha),
            self._crear_cuota(2, Decimal('500000.00'), Decimal('50.00'), misma_fecha),
        ]
        
        with self.assertRaises(ValueError) as context:
            CronogramaHerenciaValidator.validar_fechas_cronologicas(cuotas)
        
        self.assertIn('no es anterior', str(context.exception))

    # ===================== TESTS DE VALORES POSITIVOS =====================

    def test_validar_valores_positivos_exitoso(self):
        """Debe pasar con todos los valores positivos"""
        cuotas = [
            self._crear_cuota(1, Decimal('500000.00'), Decimal('50.00'), date(2025, 1, 15)),
            self._crear_cuota(2, Decimal('500000.00'), Decimal('50.00'), date(2025, 2, 15)),
        ]
        
        # No debe lanzar excepción
        CronogramaHerenciaValidator.validar_valores_positivos(cuotas)

    def test_validar_valores_positivos_falla_cero(self):
        """Debe fallar con valor cero"""
        cuotas = [
            self._crear_cuota(1, Decimal('0.00'), Decimal('0.00'), date(2025, 1, 15)),
        ]
        
        with self.assertRaises(ValueError) as context:
            CronogramaHerenciaValidator.validar_valores_positivos(cuotas)
        
        self.assertIn('no positivo', str(context.exception))

    def test_validar_valores_positivos_falla_negativo(self):
        """Debe fallar con valor negativo"""
        cuotas = [
            self._crear_cuota(1, Decimal('-100000.00'), Decimal('10.00'), date(2025, 1, 15)),
        ]
        
        with self.assertRaises(ValueError) as context:
            CronogramaHerenciaValidator.validar_valores_positivos(cuotas)
        
        self.assertIn('no positivo', str(context.exception))

    # ===================== TESTS DE ESCENARIOS COMPLEJOS =====================

    def test_cronograma_12_cuotas_mensuales(self):
        """Debe pasar con un cronograma típico de 12 cuotas mensuales"""
        valor_mensual = Decimal('1000000.00')
        fecha_base = date(2025, 1, 15)
        
        cuotas = []
        for i in range(1, 13):
            cuotas.append(
                self._crear_cuota(
                    numero_cuota=i,
                    valor=valor_mensual,
                    porcentaje=Decimal('8.33'),
                    fecha=fecha_base + timedelta(days=30 * (i - 1))
                )
            )
        
        # Todas las validaciones deben pasar
        CronogramaHerenciaValidator.validar_numero_cuotas(cuotas)
        CronogramaHerenciaValidator.validar_fechas_cronologicas(cuotas)
        CronogramaHerenciaValidator.validar_valores_positivos(cuotas)
        CronogramaHerenciaValidator.validar_suma_valores(cuotas, Decimal('12000000.00'))

    def test_cronograma_cuotas_desiguales(self):
        """Debe pasar con cuotas de valores desiguales (ej: 30%, 30%, 40%)"""
        cuotas = [
            self._crear_cuota(1, Decimal('3000000.00'), Decimal('30.00'), date(2025, 1, 15)),
            self._crear_cuota(2, Decimal('3000000.00'), Decimal('30.00'), date(2025, 6, 15)),
            self._crear_cuota(3, Decimal('4000000.00'), Decimal('40.00'), date(2025, 12, 15)),
        ]
        
        # Todas las validaciones deben pasar
        CronogramaHerenciaValidator.validar_numero_cuotas(cuotas)
        CronogramaHerenciaValidator.validar_fechas_cronologicas(cuotas)
        CronogramaHerenciaValidator.validar_valores_positivos(cuotas)
        CronogramaHerenciaValidator.validar_suma_valores(cuotas, Decimal('10000000.00'))
