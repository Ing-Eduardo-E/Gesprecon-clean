"""
Tests unitarios para festivos colombianos
Sistema GESPRECON

Tests para:
- Cálculo de festivos nacionales
- Validación de fechas hábiles
- Utilidades de días hábiles

NOTA: Estos tests no dependen de Django, se pueden ejecutar directamente con pytest
"""

import unittest
from datetime import date, timedelta

from apps.comun.utils import festivos_colombianos, dias_laborales


class FestivosColombianosTests(unittest.TestCase):
    """Tests para la utilidad de festivos colombianos"""

    def test_festivos_2026(self):
        """Verifica que se calculen 18 festivos para 2026"""
        festivos = festivos_colombianos.obtener_festivos_colombianos(2026)
        self.assertEqual(len(festivos), 18, "Debe haber 18 festivos nacionales")

    def test_festivos_fechas_validas(self):
        """Verifica que las fechas de festivos sean válidas"""
        festivos = festivos_colombianos.obtener_festivos_colombianos(2026)
        for festivo in festivos:
            self.assertIsInstance(festivo, date)

    def test_festivos_contiene_primeros_dos(self):
        """Verifica los festivos de enero"""
        festivos = festivos_colombianos.obtener_festivos_colombianos(2026)
        # Año Nuevo - 1 de enero (fijo)
        self.assertIn(date(2026, 1, 1), festivos)
        # Reyes Magos - 6 de enero (Ley Emiliani)
        reyes = date(2026, 1, 6)
        dia_semana = reyes.weekday()  # 0=Lunes, 6=Domingo
        if dia_semana != 0:  # Si no es lunes, se mueve al siguiente lunes
            reyes = reyes + timedelta(days=(7 - dia_semana))
        self.assertIn(reyes, festivos)

    def test_festivos_contiene_trabajadores(self):
        """Verifica el festivo del 1 de mayo (Día del Trabajador)"""
        festivos = festivos_colombianos.obtener_festivos_colombianos(2026)
        # 1 de mayo siempre es festivo
        self.assertIn(date(2026, 5, 1), festivos)

    def test_festivos_navidad(self):
        """Verifica los festivos de Navidad"""
        festivos = festivos_colombianos.obtener_festivos_colombianos(2026)
        # Navidad - 25 de diciembre
        self.assertIn(date(2026, 12, 25), festivos)

    def test_pascua_2026(self):
        """Verifica cálculo correcto de Pascua para 2026"""
        # Pascua 2026 es 5 de abril
        festivos = festivos_colombianos.obtener_festivos_colombianos(2026)
        # Jueves Santo (3 días antes de Pascua)
        pascua = date(2026, 4, 5)
        jueves_santo = pascua - timedelta(days=3)
        self.assertIn(jueves_santo, festivos)


class DiasHabilesValidatorTests(unittest.TestCase):
    """Tests para el validador de días hábiles"""

    def test_es_dia_lunes_es_habil(self):
        """Un lunes que no es festivo debe ser día hábil"""
        # 26 de enero de 2026 es lunes (no afectado por Ley Emiliani)
        resultado = dias_laborales.es_dia_laboral(date(2026, 1, 26))
        self.assertTrue(resultado)

    def test_domingo_no_habil(self):
        """Un domingo no debe ser día hábil"""
        resultado = dias_laborales.es_dia_laboral(date(2026, 1, 11))
        self.assertFalse(resultado)

    def test_sabado_no_habil(self):
        """Un sábado no debe ser día hábil"""
        resultado = dias_laborales.es_dia_laboral(date(2026, 1, 10))
        self.assertFalse(resultado)

    def test_festivo_no_habil(self):
        """Un festivo no debe ser día hábil"""
        # 1 de enero de 2026 es festivo (Año Nuevo)
        resultado = dias_laborales.es_dia_laboral(date(2026, 1, 1))
        self.assertFalse(resultado)

    def test_nombre_festivo(self):
        """Verifica que se obtenga el nombre del festivo"""
        nombre = festivos_colombianos.obtener_nombre_festivo(date(2026, 1, 1))
        self.assertEqual(nombre, 'Año Nuevo')

    def test_es_festivo(self):
        """Verifica identificación de festivo"""
        self.assertTrue(festivos_colombianos.es_festivo_colombiano(date(2026, 1, 1)))
        self.assertFalse(festivos_colombianos.es_festivo_colombiano(date(2026, 1, 13)))


class ContarDiasHabilesTests(unittest.TestCase):
    """Tests para el conteo de días hábiles"""

    def test_contar_dias_habiles_semana_completa(self):
        """Contar días hábiles de una semana completa"""
        # Usar semana que no tenga festivos
        inicio = date(2026, 1, 26)  # Lunes
        fin = date(2026, 2, 1)      # Domingo siguiente
        dias = festivos_colombianos.contar_dias_habiles_entre_fechas(inicio, fin)
        # 5 días hábiles (L-V, 31 es Sáb, 1 Feb es Dom)
        self.assertEqual(dias, 5)

    def test_contar_dias_con_festivo(self):
        """Contar días hábiles incluyendo un festivo"""
        # Semana del 1 de mayo (Día del Trabajo - 1 de mayo)
        inicio = date(2026, 4, 27)  # Lunes
        fin = date(2026, 5, 3)       # Domingo
        dias = festivos_colombianos.contar_dias_habiles_entre_fechas(inicio, fin)
        # 5 días hábiles (Lun, Mar, Mié, Jue) - Vie es festivo
        self.assertEqual(dias, 4)


class AjustarDiasHabilesTests(unittest.TestCase):
    """Tests para ajustar fecha a día hábil"""

    def test_ajustar_dia_habil(self):
        """Si la fecha ya es hábil, debe devolverse igual"""
        inicio = date(2026, 1, 26)  # Lunes
        resultado = dias_laborales.ajustar_a_dia_laboral(inicio)
        self.assertEqual(resultado, inicio)

    def test_ajustar_sabado_siguiente_lunes(self):
        """Ajustar sábado debe dar siguiente lunes"""
        sabado = date(2026, 1, 24)
        resultado = dias_laborales.ajustar_a_dia_laboral(sabado)
        # Domingo 25, Lunes 26
        self.assertEqual(resultado, date(2026, 1, 26))

    def test_ajustar_festivo_siguiente_habil(self):
        """Ajustar festivo debe dar siguiente día hábil"""
        # 1 de mayo es Día del Trabajo
        festivo = date(2026, 5, 1)
        resultado = dias_laborales.ajustar_a_dia_laboral(festivo)
        # Viernes 2 (1 es festivo y viernes)
        self.assertEqual(resultado, date(2026, 5, 4))

    def test_ajustar_viernes_es_laboral(self):
        """Ajustar viernes que es laboral debe devolverse igual"""
        viernes = date(2026, 1, 16)
        resultado = dias_laborales.ajustar_a_dia_laboral(viernes)
        self.assertEqual(resultado, viernes)


if __name__ == '__main__':
    unittest.main()
