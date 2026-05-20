"""
Tests: validaciones del modelo Beneficiario (F3.6.1).

Verifica que ``Beneficiario.full_clean()`` delega correctamente al dominio
y lanza ``ValidationError`` con el campo apropiado.
"""

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.beneficiarios.models import Beneficiario
from apps.comun.models import Empresa

_SEQ = [800_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Empresa VAL {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"val{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _base_kwargs(empresa, **overrides):
    base = dict(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=str(_nxt()),
        tipo_persona="NATURAL",
        tipo_beneficiario="EMPLEADO",
        primer_nombre="JUAN",
        primer_apellido="PEREZ",
        direccion="Calle 100 No 20-30 Bogotá",
        created_by="test",
    )
    base.update(overrides)
    return base


class DireccionTests(TestCase):
    def test_direccion_vacia_falla(self):
        empresa = _empresa()
        with self.assertRaises(ValidationError) as ctx:
            Beneficiario.objects.create(**_base_kwargs(empresa, direccion=""))
        self.assertIn("direccion", ctx.exception.message_dict)

    def test_direccion_corta_falla(self):
        empresa = _empresa()
        with self.assertRaises(ValidationError) as ctx:
            Beneficiario.objects.create(**_base_kwargs(empresa, direccion="Cra 7"))
        self.assertIn("direccion", ctx.exception.message_dict)


class TipoPersonaTests(TestCase):
    def test_natural_sin_apellido_falla(self):
        empresa = _empresa()
        with self.assertRaises(ValidationError) as ctx:
            Beneficiario.objects.create(**_base_kwargs(empresa, primer_apellido=""))
        self.assertIn("tipo_persona", ctx.exception.message_dict)

    def test_juridica_sin_razon_social_falla(self):
        empresa = _empresa()
        with self.assertRaises(ValidationError) as ctx:
            Beneficiario.objects.create(
                **_base_kwargs(
                    empresa,
                    tipo_persona="JURIDICA",
                    tipo_identificacion="NIT",
                    numero_identificacion=str(_nxt()),
                    primer_nombre="",
                    primer_apellido="",
                    razon_social="",
                )
            )
        self.assertIn("razon_social", ctx.exception.message_dict)


class NitDvTests(TestCase):
    def test_nit_con_dv_valido_pasa(self):
        from apps.beneficiarios.domain.rules.validador_nit import calcular_dv_nit

        empresa = _empresa()
        dv = calcular_dv_nit("900123456")
        b = Beneficiario.objects.create(
            **_base_kwargs(
                empresa,
                tipo_identificacion="NIT",
                tipo_persona="JURIDICA",
                numero_identificacion=f"900123456-{dv}",
                primer_nombre="",
                primer_apellido="",
                razon_social="ACME SAS",
            )
        )
        self.assertEqual(b.numero_identificacion, f"900123456-{dv}")

    def test_nit_con_dv_invalido_falla(self):
        from apps.beneficiarios.domain.rules.validador_nit import calcular_dv_nit

        empresa = _empresa()
        dv_real = calcular_dv_nit("900123456")
        dv_malo = (dv_real + 1) % 10
        with self.assertRaises(ValidationError) as ctx:
            Beneficiario.objects.create(
                **_base_kwargs(
                    empresa,
                    tipo_identificacion="NIT",
                    tipo_persona="JURIDICA",
                    numero_identificacion=f"900123456-{dv_malo}",
                    primer_nombre="",
                    primer_apellido="",
                    razon_social="ACME SAS",
                )
            )
        self.assertIn("numero_identificacion", ctx.exception.message_dict)

    def test_nit_sin_guion_no_valida_dv(self):
        """Si el NIT no trae guión, no exigimos DV."""
        empresa = _empresa()
        b = Beneficiario.objects.create(
            **_base_kwargs(
                empresa,
                tipo_identificacion="NIT",
                tipo_persona="JURIDICA",
                numero_identificacion="900999999",
                primer_nombre="",
                primer_apellido="",
                razon_social="X SAS",
            )
        )
        self.assertEqual(b.numero_identificacion, "900999999")


class EmailYCuentaTests(TestCase):
    def test_email_invalido_falla(self):
        empresa = _empresa()
        with self.assertRaises(ValidationError):
            Beneficiario.objects.create(**_base_kwargs(empresa, email="no-es-un-email"))

    def test_email_valido_se_normaliza(self):
        empresa = _empresa()
        b = Beneficiario.objects.create(**_base_kwargs(empresa, email="  JUAN@Test.CO "))
        self.assertEqual(b.email, "juan@test.co")

    def test_cuenta_con_letras_falla(self):
        """Letras se quitan al normalizar; si queda muy corta, falla."""
        empresa = _empresa()
        with self.assertRaises(ValidationError) as ctx:
            Beneficiario.objects.create(**_base_kwargs(empresa, numero_cuenta="ABC12"))
        self.assertIn("numero_cuenta", ctx.exception.message_dict)

    def test_cuenta_valida_se_normaliza(self):
        empresa = _empresa()
        b = Beneficiario.objects.create(**_base_kwargs(empresa, numero_cuenta=" 4070-1234-99 "))
        self.assertEqual(b.numero_cuenta, "4070123499")
