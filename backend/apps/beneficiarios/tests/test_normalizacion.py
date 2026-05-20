"""
Tests: normalización de campos (F3.6.1).

Verifica que ``apps.beneficiarios.domain.services.normalizadores`` aplica
las reglas correctas y es idempotente.
"""

from django.test import SimpleTestCase

from apps.beneficiarios.domain.services import (
    normalizar_email,
    normalizar_identificacion,
    normalizar_numero_cuenta,
    normalizar_texto,
)


class NormalizarIdentificacionTests(SimpleTestCase):
    def test_quita_puntos_y_espacios(self):
        self.assertEqual(normalizar_identificacion("1.234.567"), "1234567")
        self.assertEqual(normalizar_identificacion(" 12 345 "), "12345")

    def test_conserva_guion_y_mayuscula(self):
        self.assertEqual(normalizar_identificacion("900.123.456-7"), "900123456-7")
        self.assertEqual(normalizar_identificacion("ab1234c"), "AB1234C")

    def test_es_idempotente(self):
        v = "1.234-5"
        self.assertEqual(
            normalizar_identificacion(normalizar_identificacion(v)),
            normalizar_identificacion(v),
        )

    def test_none_o_vacio(self):
        self.assertEqual(normalizar_identificacion(None), "")
        self.assertEqual(normalizar_identificacion(""), "")


class NormalizarEmailTests(SimpleTestCase):
    def test_lower_y_strip(self):
        self.assertEqual(normalizar_email("  Juan@Test.CO "), "juan@test.co")

    def test_vacio(self):
        self.assertEqual(normalizar_email(None), "")
        self.assertEqual(normalizar_email("   "), "")


class NormalizarNumeroCuentaTests(SimpleTestCase):
    def test_solo_digitos(self):
        self.assertEqual(normalizar_numero_cuenta("123-456 789"), "123456789")
        self.assertEqual(normalizar_numero_cuenta("CTA 4070 1234"), "40701234")

    def test_vacio(self):
        self.assertEqual(normalizar_numero_cuenta(None), "")


class NormalizarTextoTests(SimpleTestCase):
    def test_colapsa_espacios_y_strip(self):
        self.assertEqual(normalizar_texto("  Juan   Pérez  "), "Juan Pérez")

    def test_conserva_tildes(self):
        self.assertEqual(normalizar_texto("José María"), "José María")
