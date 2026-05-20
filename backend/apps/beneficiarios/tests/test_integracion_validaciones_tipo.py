"""
F3.6.3 — Tests Bloque B: validaciones transversales por tipo de beneficiario.

Reglas:
- EMPLEADO requiere `clase_empleado` y `tipo_persona=NATURAL`.
- CONSORCIO_UNION_TEMPORAL requiere `razon_social`.

Las reglas se aplican en el serializer (frontera API), no en el modelo,
para mantener compatibilidad con datos heredados que se crean directo
vía ORM.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_integracion_validaciones_tipo --keepdb
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.beneficiarios.models import Beneficiario
from apps.beneficiarios.views.beneficiario_views import BeneficiarioViewSet
from apps.comun.models import Empresa

_User: Any = get_user_model()
_SEQ = [820_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F363-B {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"b{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"ub{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


class TipoBeneficiarioValidacionesTests(TestCase):
    """Validaciones cruzadas por tipo en POST/PATCH del serializer."""

    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _usuario(self.empresa)
        self.create_view = BeneficiarioViewSet.as_view({"post": "create"})
        self.detail_view = BeneficiarioViewSet.as_view({"patch": "partial_update"})

    def _post(self, payload: dict):
        request = self.factory.post("/beneficiarios/", payload, format="json")
        force_authenticate(request, user=self.user)
        return self.create_view(request)

    def _patch(self, pk: int, payload: dict):
        request = self.factory.patch(f"/beneficiarios/{pk}/", payload, format="json")
        force_authenticate(request, user=self.user)
        return self.detail_view(request, pk=pk)

    # ------------------------------------------------------------------ EMPLEADO
    def test_empleado_sin_clase_empleado_devuelve_400(self):
        response = self._post(
            {
                "tipo_beneficiario": "EMPLEADO",
                "tipo_persona": "NATURAL",
                "tipo_identificacion": "CC",
                "numero_identificacion": str(_nxt()),
                "primer_nombre": "JUAN",
                "primer_apellido": "PEREZ",
                "direccion": "Calle 80 No 10-20 Bogotá",
                "ciudad": "Bogotá",
                "departamento": "Cundinamarca",
                "estado": "ACTIVO",
            }
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("clase_empleado", response.data)

    def test_empleado_juridico_devuelve_400(self):
        response = self._post(
            {
                "tipo_beneficiario": "EMPLEADO",
                "tipo_persona": "JURIDICA",
                "tipo_identificacion": "NIT",
                "numero_identificacion": "900123456-8",
                "razon_social": "Empresa SAS",
                "clase_empleado": "CARRERA_ADMINISTRATIVA",
                "direccion": "Calle 80 No 10-20 Bogotá",
                "ciudad": "Bogotá",
                "departamento": "Cundinamarca",
                "estado": "ACTIVO",
            }
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("tipo_persona", response.data)

    def test_empleado_completo_devuelve_201(self):
        response = self._post(
            {
                "tipo_beneficiario": "EMPLEADO",
                "tipo_persona": "NATURAL",
                "tipo_identificacion": "CC",
                "numero_identificacion": str(_nxt()),
                "primer_nombre": "ANA",
                "primer_apellido": "GARCIA",
                "clase_empleado": "LIBRE_NOMBRAMIENTO",
                "direccion": "Calle 80 No 10-20 Bogotá",
                "ciudad": "Bogotá",
                "departamento": "Cundinamarca",
                "estado": "ACTIVO",
            }
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_patch_quita_clase_empleado_falla(self):
        ben = Beneficiario.objects.create(
            empresa=self.empresa,
            tipo_identificacion="CC",
            numero_identificacion=str(_nxt()),
            tipo_persona="NATURAL",
            tipo_beneficiario="EMPLEADO",
            clase_empleado="CARRERA_ADMINISTRATIVA",
            primer_nombre="LUIS",
            primer_apellido="ROJAS",
            direccion="Calle 80 No 10-20 Bogotá",
            ciudad="Bogotá",
            departamento="Cundinamarca",
            estado="ACTIVO",
            created_by="test",
        )
        response = self._patch(ben.pk, {"clase_empleado": None})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("clase_empleado", response.data)

    # ----------------------------------------------------------- CONSORCIO / UT
    def test_consorcio_sin_razon_social_devuelve_400(self):
        response = self._post(
            {
                "tipo_beneficiario": "CONSORCIO_UNION_TEMPORAL",
                "tipo_persona": "JURIDICA",
                "tipo_identificacion": "NIT",
                "numero_identificacion": "900999888-5",
                # razon_social omitida
                "direccion": "Calle 80 No 10-20 Bogotá",
                "ciudad": "Bogotá",
                "departamento": "Cundinamarca",
                "estado": "ACTIVO",
            }
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("razon_social", response.data)

    def test_consorcio_con_razon_social_devuelve_201(self):
        response = self._post(
            {
                "tipo_beneficiario": "CONSORCIO_UNION_TEMPORAL",
                "tipo_persona": "JURIDICA",
                "tipo_identificacion": "NIT",
                "numero_identificacion": "900111222-1",
                "razon_social": "Consorcio Vías 2026",
                "direccion": "Calle 80 No 10-20 Bogotá",
                "ciudad": "Bogotá",
                "departamento": "Cundinamarca",
                "estado": "ACTIVO",
            }
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
