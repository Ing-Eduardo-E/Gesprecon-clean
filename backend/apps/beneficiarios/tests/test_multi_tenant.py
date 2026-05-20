"""
Tests: alias multi-tenant ``Beneficiario.tenant_id`` (F3.6.1).
"""

from django.test import TestCase

from apps.beneficiarios.models import Beneficiario
from apps.comun.models import Empresa

_SEQ = [700_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa(label: str) -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Empresa MT {label} {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"mt{n}@test.co",
        ciudad="Bogota D.C.",
    )


class TenantIdPropertyTests(TestCase):
    def test_tenant_id_es_alias_de_empresa_id(self):
        empresa = _empresa("X")
        b = Beneficiario.objects.create(
            empresa=empresa,
            tipo_identificacion="CC",
            numero_identificacion=str(_nxt()),
            tipo_persona="NATURAL",
            tipo_beneficiario="EMPLEADO",
            primer_nombre="LUIS",
            primer_apellido="GOMEZ",
            direccion="Calle 80 No 10-20 Bogotá",
            created_by="test",
        )
        self.assertEqual(b.tenant_id, b.empresa_id)
        self.assertEqual(b.tenant_id, empresa.id)

    def test_filtro_por_tenant_id_equivale_a_empresa_id(self):
        emp_a = _empresa("A")
        emp_b = _empresa("B")
        Beneficiario.objects.create(
            empresa=emp_a,
            tipo_identificacion="CC",
            numero_identificacion=str(_nxt()),
            tipo_persona="NATURAL",
            tipo_beneficiario="EMPLEADO",
            primer_nombre="A",
            primer_apellido="UNO",
            direccion="Cra 7 No 100-20 Bogotá",
            created_by="test",
        )
        Beneficiario.objects.create(
            empresa=emp_b,
            tipo_identificacion="CC",
            numero_identificacion=str(_nxt()),
            tipo_persona="NATURAL",
            tipo_beneficiario="EMPLEADO",
            primer_nombre="B",
            primer_apellido="DOS",
            direccion="Cra 7 No 100-20 Bogotá",
            created_by="test",
        )
        # tenant_id no se puede usar en queries (es property), pero empresa_id sí
        # y el contrato es que coincidan.
        qs_a = Beneficiario.objects.filter(empresa_id=emp_a.id)
        self.assertEqual(qs_a.count(), 1)
        for inst in qs_a:
            self.assertEqual(inst.tenant_id, emp_a.id)
