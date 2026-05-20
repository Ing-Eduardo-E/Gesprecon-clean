"""
Tests unitarios simplificados para festivos
Sistema GESPRECON

Tests para:
- Cálculo de festivos nacionales
- Validación de fechas hábiles
- Utilidades de días hábiles
"""

from datetime import date, timedelta
from django.test import TestCase
from apps.comun.utils import festivos_colombianos, dias_laborales


class FestivosColombianosTests(TestCase):
    """Tests para la utilidad de festivos colombianos"""

    def test_festivos_2026(self):
        """Verifica que se calculen 18 festivos para 2026"""
        festivos = festivos_colombianos.obtener_festivos(2026)
        self.assertEqual(len(festivos), 18, "Debe haber 18 festivos nacionales")

    def test_festivos_fechas_validas(self):
        """Verifica que las fechas de festivos sean válidas"""
        festivos = festivos_colombianos.obtener_festivos(2026)
        for festivo in festivos:
            self.assertIsInstance(festivo['fecha'], date)
            self.assertIsInstance(festivo['nombre'], str)
            self.assertGreater(len(festivo['nombre']), 0)

    def test_festivos_contiene_primeros_dos(self):
        """Verifica los festivos de enero"""
        festivos = festivos_colombianos.obtener_festivos(2026)
        fechas = [f['fecha'] for f in festivos]
        # Año Nuevo - 1 de enero (fijo)
        self.assertIn(date(2026, 1, 1), fechas)
        # Reyes Magos - 6 de enero (Ley Emiliani)
        reyes = date(2026, 1, 6)
        dia_semana = reyes.weekday()  # 0=Lunes, 6=Domingo
        if dia_semana != 0:  # Si no es lunes, se mueve al siguiente lunes
            reyes = reyes + timedelta(days=(7 - dia_semana))
        self.assertIn(reyes, fechas)

    def test_festivos_contiene_trabajadores(self):
        """Verifica el festivo del 1 de mayo (Día del Trabajador)"""
        festivos = festivos_colombianos.obtener_festivos(2026)
        fechas = [f['fecha'] for f in festivos]
        # 1 de mayo siempre es festivo
        self.assertIn(date(2026, 5, 1), fechas)

    def test_festivos_navidad(self):
        """Verifica los festivos de Navidad"""
        festivos = festivos_colombianos.obtener_festivos(2026)
        fechas = [f['fecha'] for f in festivos]
        # Navidad - 25 de diciembre
        self.assertIn(date(2026, 12, 25), fechas)


class DiasHabilesValidatorTests(TestCase):
    """Tests para el validador de días hábiles"""

    def test_es_dia_lunes_es_habil(self):
        """Un lunes que no es festivo debe ser día hábil"""
        # 12 de enero de 2026 es lunes
        resultado = dias_laborales.validar_fecha(date(2026, 1, 12))
        self.assertTrue(resultado['es_dia_habil'])

    def test_domingo_no_habil(self):
        """Un domingo no debe ser día hábil"""
        resultado = dias_laborales.validar_fecha(date(2026, 1, 11))
        self.assertFalse(resultado['es_dia_habil'])
        self.assertTrue(resultado['es_fin_de_semana'])

    def test_sabado_no_habil(self):
        """Un sábado no debe ser día hábil"""
        resultado = dias_laborales.validar_fecha(date(2026, 1, 10))
        self.assertFalse(resultado['es_dia_habil'])
        self.assertTrue(resultado['es_fin_de_semana'])

    def test_festivo_no_habil(self):
        """Un festivo no debe ser día hábil"""
        # 1 de enero de 2026 es festivo (Año Nuevo)
        resultado = dias_laborales.validar_fecha(date(2026, 1, 1))
        self.assertFalse(resultado['es_dia_habil'])
        self.assertTrue(resultado['es_festivo'])
        self.assertEqual(resultado['nombre_festivo'], 'Año Nuevo')

    def test_dia_sugerido_es_habil(self):
        """El día sugerido debe ser hábil"""
        resultado = dias_laborales.validar_fecha(date(2026, 1, 1))
        if resultado['fecha_sugerida']:
            sugerido = dias_laborales.validar_fecha(resultado['fecha_sugerida'])
            self.assertTrue(sugerido['es_dia_habil'])


class ContarDiasHabilesTests(TestCase):
    """Tests para el conteo de días hábiles"""

    def test_contar_dias_habiles_semana_completa(self):
        """Contar días hábiles de una semana completa"""
        inicio = date(2026, 1, 12)  # Lunes
        fin = date(2026, 1, 18)     # Domingo
        dias = dias_laborales.contar_dias_habiles(inicio, fin)
        # 5 días hábiles (L-V)
        self.assertEqual(dias, 5)

    def test_contar_dias_con_festivo(self):
        """Contar días hábiles incluyendo un festivo"""
        # Semana del 1 de enero (festivo)
        inicio = date(2026, 1, 5)  # Lunes
        fin = date(2026, 1, 11)      # Domingo
        dias = dias_laborales.contar_dias_habiles(inicio, fin)
        # Solo 4 días háblies (Lun, Mar, Mié) + Jue, Vie sin festivo
        # El jueves 1 es festivo
        self.assertEqual(dias, 4)


class CalcularDiasHabilesTests(TestCase):
    """Tests para calcular fecha futura agregando días hábiles"""

    def test_agregar_un_dia_habil(self):
        """Agregar 1 día hábil a lunes debe dar martes"""
        inicio = date(2026, 1, 12)  # Lunes
        resultado = dias_laborales.agregar_dias_habiles(inicio, 1)
        self.assertEqual(resultado, date(2026, 1, 13))  # Martes

    def test_agregar_dias_pasa_fin_de_semana(self):
        """Agregar días debe saltar fin de semana"""
        inicio = date(2026, 1, 16)  # Viernes
        resultado = dias_laborales.agregar_dias_habiles(inicio, 1)
        # Sábado (17), Domingo (18) -> Lunes (19)
        self.assertEqual(resultado, date(2026, 1, 19))

    def test_agregar_dias_pasa_festivo(self):
        """Agregar días debe saltar festivo"""
        inicio = date(2025, 12, 31)  # Miércoles (31 de dic)
        resultado = dias_laborales.agregar_dias_habiles(inicio, 1)
        # 1 de enero es festivo (Año Nuevo), siguiente es 2 de enero (viernes)
        self.assertEqual(resultado, date(2026, 1, 2))

    def test_agregar_cinco_dias(self):
        """Agregar 5 días hábiles desde lunes"""
        inicio = date(2026, 1, 12)  # Lunes
        resultado = dias_laborales.agregar_dias_habiles(inicio, 5)
        # L(12), M(13), X(14), J(15), V(16) -> siguiente lunes
        self.assertEqual(resultado, date(2026, 1, 19))
