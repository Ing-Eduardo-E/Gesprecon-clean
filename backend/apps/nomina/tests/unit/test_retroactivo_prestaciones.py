"""
Tests unitarios para calcular_retroactivo_prestaciones()
Verifica el cálculo de diferencias de prestaciones individuales
cuando se aplica un retroactivo salarial.
"""
from decimal import Decimal

from apps.nomina.domain.calculos_prestaciones import (
    calcular_bonificacion_servicios_proporcional,
    calcular_retroactivo_prestaciones,
)
from django.test import TestCase


class TestRetroactivoPrestaciones(TestCase):
    """Tests para calcular_retroactivo_prestaciones."""

    def setUp(self):
        self.salario_anterior = Decimal('2500000')
        self.salario_nuevo = Decimal('2728000')
        self.auxilio_anterior = Decimal('200000')
        self.auxilio_nuevo = Decimal('218240')
        self.otros_anterior = Decimal('0')
        self.otros_nuevo = Decimal('0')
        self.smlmv = Decimal('1423500')

    def _calcular(self, prestaciones_pagadas):
        return calcular_retroactivo_prestaciones(
            self.salario_anterior, self.salario_nuevo,
            self.auxilio_anterior, self.auxilio_nuevo,
            self.otros_anterior, self.otros_nuevo,
            self.smlmv, prestaciones_pagadas,
        )

    def test_retroactivo_bonificacion_servicios_nivel_bajo(self):
        """Bonificación servicios: empleado < 2 SMLMV usa 50%."""
        self.salario_anterior = Decimal('2000000')
        self.salario_nuevo = Decimal('2182400')
        prestaciones = {
            'bonificacion_servicios': {
                'valor_pagado': Decimal('1000000'), 'dias_periodo': 360,
            }
        }
        resultado = self._calcular(prestaciones)
        self.assertGreater(resultado['retroactivo_bonificacion_servicios'], 0)

    def test_retroactivo_bonificacion_servicios_nivel_alto(self):
        """Bonificación servicios: empleado > 2 SMLMV usa 35%."""
        # Salarios que superan 2 × SMLMV (2,847,000)
        self.salario_anterior = Decimal('3000000')
        self.salario_nuevo = Decimal('3273600')
        prestaciones = {
            'bonificacion_servicios': {
                'valor_pagado': Decimal('1050000'), 'dias_periodo': 360,
            }
        }
        resultado = self._calcular(prestaciones)
        diff = resultado['retroactivo_bonificacion_servicios']
        val_ant = calcular_bonificacion_servicios_proporcional(
            self.salario_anterior, self.otros_anterior, True, 360,
        )
        val_new = calcular_bonificacion_servicios_proporcional(
            self.salario_nuevo, self.otros_nuevo, True, 360,
        )
        self.assertEqual(diff, val_new - val_ant)

    def test_retroactivo_prima_vacaciones(self):
        """Prima vacaciones incluye doceavas en cascada."""
        prestaciones = {
            'prima_vacaciones': {
                'valor_pagado': Decimal('300000'), 'dias_periodo': 360,
            }
        }
        resultado = self._calcular(prestaciones)
        self.assertIn('retroactivo_prima_vacaciones', resultado)
        self.assertGreater(resultado['retroactivo_prima_vacaciones'], 0)

    def test_retroactivo_vacaciones(self):
        """Vacaciones: 15 días hábiles por año, basado en salario."""
        prestaciones = {
            'vacaciones': {
                'valor_pagado': Decimal('200000'), 'dias_periodo': 360,
            }
        }
        resultado = self._calcular(prestaciones)
        self.assertIn('retroactivo_vacaciones', resultado)
        self.assertGreater(resultado['retroactivo_vacaciones'], 0)

    def test_retroactivo_prima_navidad(self):
        """Prima navidad con doceavas."""
        prestaciones = {
            'prima_navidad': {
                'valor_pagado': Decimal('400000'), 'dias_periodo': 360,
            }
        }
        resultado = self._calcular(prestaciones)
        self.assertIn('retroactivo_prima_navidad', resultado)
        self.assertGreater(resultado['retroactivo_prima_navidad'], 0)

    def test_retroactivo_bonificacion_recreacion(self):
        """Bonificación recreación basada en base prima vacaciones."""
        prestaciones = {
            'bonificacion_recreacion': {
                'valor_pagado': Decimal('50000'), 'dias_periodo': 360,
            }
        }
        resultado = self._calcular(prestaciones)
        self.assertIn('retroactivo_bonificacion_recreacion', resultado)
        self.assertGreater(resultado['retroactivo_bonificacion_recreacion'], 0)

    def test_retroactivo_cesantias_e_intereses(self):
        """Cesantías e intereses con todas las doceavas."""
        prestaciones = {
            'cesantias': {
                'valor_pagado': Decimal('2800000'), 'dias_periodo': 360,
            },
            'intereses_cesantias': {
                'valor_pagado': Decimal('336000'), 'dias_periodo': 360,
            },
        }
        resultado = self._calcular(prestaciones)
        self.assertIn('retroactivo_cesantias', resultado)
        self.assertIn('retroactivo_intereses_cesantias', resultado)
        self.assertGreater(resultado['retroactivo_cesantias'], 0)
        self.assertGreater(resultado['retroactivo_intereses_cesantias'], 0)

    def test_total_suma_correcta(self):
        """El total es la suma de todos los retroactivos individuales."""
        prestaciones = {
            'bonificacion_servicios': {'valor_pagado': Decimal('875000'), 'dias_periodo': 360},
            'prima_vacaciones': {'valor_pagado': Decimal('300000'), 'dias_periodo': 360},
            'vacaciones': {'valor_pagado': Decimal('200000'), 'dias_periodo': 360},
        }
        resultado = self._calcular(prestaciones)
        total = resultado['total_retroactivo_prestaciones']
        suma = (
            resultado.get('retroactivo_bonificacion_servicios', Decimal('0'))
            + resultado.get('retroactivo_prima_vacaciones', Decimal('0'))
            + resultado.get('retroactivo_vacaciones', Decimal('0'))
        )
        self.assertEqual(total, suma)

    def test_desglose_contiene_valores_detallados(self):
        """El desglose incluye valor_anterior, valor_nuevo y diferencia."""
        prestaciones = {
            'bonificacion_servicios': {'valor_pagado': Decimal('875000'), 'dias_periodo': 360},
        }
        resultado = self._calcular(prestaciones)
        desglose = resultado['desglose']
        self.assertIn('bonificacion_servicios', desglose)
        d = desglose['bonificacion_servicios']
        self.assertIn('valor_anterior', d)
        self.assertIn('valor_nuevo', d)
        self.assertIn('diferencia', d)
        self.assertEqual(d['diferencia'], d['valor_nuevo'] - d['valor_anterior'])

    def test_sin_prestaciones_pagadas_retorna_cero(self):
        """Sin prestaciones pagadas, el total es 0."""
        resultado = self._calcular({})
        self.assertEqual(resultado['total_retroactivo_prestaciones'], Decimal('0'))

    def test_bonificacion_direccion_no_es_factor_salarial(self):
        """
        BONIFICACION_DIRECCION (Art. 10 Ley 4/1992) no debe incluirse en
        otros_factores_salariales.

        Cuando salario + otros_factores supera 2×SMLMV, calcular_doceavas_prestaciones
        cambia a es_nivel_alto=True (factor 35 % en lugar de 50 %).  Esto modifica el
        cascade: las doceavas de bonificación disminuyen y, con ellas, la base de
        cesantías e intereses. El retroactivo_cesantias resultante es MENOR si la
        bonificación de dirección se incluye incorrectamente en otros_factores.

        Verifica:
        1. El tipo existe en TipoNovedad.
        2. Incluirlo en otros_factores produce un retroactivo_cesantias distinto.
        3. La exclusión (correcto) produce un retroactivo_cesantias MAYOR (cascade 50 %).
        """
        from apps.nomina.infrastructure.models.novedades import Novedad

        # 1. El tipo debe existir en los choices
        tipos_disponibles = [c[0] for c in Novedad.TipoNovedad.choices]
        self.assertIn('bonificacion_direccion', tipos_disponibles)

        # 2. bonificacion_direccion = 500 K empuja salario + otros > 2×SMLMV
        #    (2.5M + 0.5M = 3M > 2 × 1,423,500 = 2,847,000)
        #    → calcular_doceavas_prestaciones pasa a nivel_alto (factor 35 % en vez de 50 %)
        #    → doceava_bonificacion disminuye → base de cesantías disminuye.
        bonif_dir = Decimal('500000')
        prestaciones = {
            'cesantias': {
                'valor_pagado': Decimal('2500000'), 'dias_periodo': 360,
            },
        }

        resultado_incorrecto = calcular_retroactivo_prestaciones(
            self.salario_anterior, self.salario_nuevo,
            self.auxilio_anterior, self.auxilio_nuevo,
            bonif_dir,   # ← incorrecto: incluye bonificación de dirección
            bonif_dir,   # ← incorrecto: incluye bonificación de dirección
            self.smlmv,
            prestaciones,
        )
        resultado_correcto = self._calcular(prestaciones)  # otros_factores=0

        # 2. El cascade es sensible: incluir la bonificación produce otro resultado
        self.assertNotEqual(
            resultado_correcto['retroactivo_cesantias'],
            resultado_incorrecto['retroactivo_cesantias'],
            "Incluir bonificacion_direccion en otros_factores_salariales modifica el cascade.",
        )

        # 3. Correcto (exclusión): nivel_bajo con factor 50 % → mayor doceava →
        #    mayor base cesantías → mayor retroactivo_cesantias.
        self.assertGreater(
            resultado_correcto['retroactivo_cesantias'],
            resultado_incorrecto['retroactivo_cesantias'],
            "Excluir bonificacion_direccion mantiene el factor 50 % y un cascade mayor.",
        )

    def test_dias_proporcionales(self):
        """Con período parcial (180 días), el retroactivo es proporcional."""
        resultado_parcial = self._calcular({
            'bonificacion_servicios': {'valor_pagado': Decimal('437500'), 'dias_periodo': 180},
        })
        resultado_completo = self._calcular({
            'bonificacion_servicios': {'valor_pagado': Decimal('875000'), 'dias_periodo': 360},
        })
        diff_parcial = resultado_parcial['retroactivo_bonificacion_servicios']
        diff_completo = resultado_completo['retroactivo_bonificacion_servicios']
        self.assertEqual(diff_parcial, diff_completo / 2)

    def test_prima_servicios_retroactivo(self):
        """Prima de servicios retroactiva."""
        prestaciones = {
            'prima_servicios': {'valor_pagado': Decimal('500000'), 'dias_periodo': 180},
        }
        resultado = self._calcular(prestaciones)
        self.assertIn('retroactivo_prima_servicios', resultado)
        self.assertGreater(resultado['retroactivo_prima_servicios'], 0)

    def test_multiple_prestaciones_simultaneas(self):
        """Retroactivo con todas las prestaciones a la vez."""
        prestaciones = {
            'bonificacion_servicios': {'valor_pagado': Decimal('875000'), 'dias_periodo': 360},
            'bonificacion_recreacion': {'valor_pagado': Decimal('50000'), 'dias_periodo': 360},
            'prima_vacaciones': {'valor_pagado': Decimal('300000'), 'dias_periodo': 360},
            'vacaciones': {'valor_pagado': Decimal('200000'), 'dias_periodo': 360},
            'prima_navidad': {'valor_pagado': Decimal('2500000'), 'dias_periodo': 330},
            'prima_servicios': {'valor_pagado': Decimal('500000'), 'dias_periodo': 180},
            'cesantias': {'valor_pagado': Decimal('2800000'), 'dias_periodo': 360},
            'intereses_cesantias': {'valor_pagado': Decimal('336000'), 'dias_periodo': 360},
        }
        resultado = self._calcular(prestaciones)
        total = resultado['total_retroactivo_prestaciones']
        self.assertGreater(total, 0)
        # Verificar que el total sea la suma de las partes
        suma = sum(
            v for k, v in resultado.items()
            if k.startswith('retroactivo_') and isinstance(v, Decimal)
        )
        self.assertEqual(total, suma)
        self.assertEqual(len(resultado['desglose']), 8)
