"""
Tests: unicidad de identificación por tenant (F3.6.1).
"""

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.beneficiarios.models import Beneficiario
from apps.comun.models import Empresa

_SEQ = [600_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa(label: str) -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Empresa UNI {label} {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"uni{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _base(empresa, numero):
    return dict(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=numero,
        tipo_persona="NATURAL",
        tipo_beneficiario="EMPLEADO",
        primer_nombre="ANA",
        primer_apellido="LOPEZ",
        direccion="Av Siempre Viva 123 Bogotá",
        created_by="test",
    )


class UnicidadTests(TestCase):
    def test_duplicado_en_misma_empresa_falla(self):
        empresa = _empresa("A")
        Beneficiario.objects.create(**_base(empresa, "12345678"))
        with self.assertRaises(ValidationError) as ctx:
            Beneficiario.objects.create(**_base(empresa, "12345678"))
        self.assertIn("numero_identificacion", ctx.exception.message_dict)

    def test_misma_id_en_otra_empresa_ok(self):
        empresa_a = _empresa("A2")
        empresa_b = _empresa("B2")
        Beneficiario.objects.create(**_base(empresa_a, "87654321"))
        # No debe lanzar
        b = Beneficiario.objects.create(**_base(empresa_b, "87654321"))
        self.assertEqual(b.numero_identificacion, "87654321")

    def test_id_con_puntos_colisiona_con_id_normalizada(self):
        """'1.234.567' y '1234567' deben tratarse como la misma identificación."""
        empresa = _empresa("C")
        Beneficiario.objects.create(**_base(empresa, "1234567"))
        with self.assertRaises(ValidationError) as ctx:
            Beneficiario.objects.create(**_base(empresa, "1.234.567"))
        self.assertIn("numero_identificacion", ctx.exception.message_dict)
