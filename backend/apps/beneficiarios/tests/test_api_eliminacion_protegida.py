"""
F3.6.2 — Tests del flujo de eliminación protegida en ``BeneficiarioViewSet``.

El detalle fino del use case ``verificar_relaciones`` (qué módulos, qué
mensajes) se prueba aparte. Aquí solo cubrimos el contrato HTTP:

- Si el use case devuelve relaciones → 400 con payload estructurado.
- Si está vacío → 204 y el beneficiario se borra.
- El use case opera sobre ``_meta.related_objects`` y devuelve ``{}`` para
  un beneficiario recién creado (sanity check).

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_api_eliminacion_protegida -v 2 --keepdb
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.beneficiarios.application.use_cases import verificar_relaciones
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
        nombre=f"Emp F362-DEL {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"del{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"d{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


def _beneficiario(empresa: Empresa) -> Beneficiario:
    n = _nxt()
    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=str(n),
        tipo_persona="NATURAL",
        tipo_beneficiario="EMPLEADO",
        primer_nombre="DEL",
        primer_apellido="TEST",
        direccion="Calle 80 No 10-20 Bogotá",
        created_by="test",
    )


class VerificarRelacionesUseCaseTests(TestCase):
    """Sanity check del use case puro."""

    def test_beneficiario_sin_relaciones_devuelve_dict_vacio(self):
        empresa = _empresa()
        beneficiario = _beneficiario(empresa)
        self.assertEqual(verificar_relaciones(beneficiario), {})


class DestroyEndpointTests(TestCase):
    """Comportamiento HTTP del ``destroy()`` del ViewSet."""

    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _usuario(self.empresa)
        self.destroy_view = BeneficiarioViewSet.as_view({"delete": "destroy"})

    def test_borrar_beneficiario_sin_relaciones_devuelve_204(self):
        beneficiario = _beneficiario(self.empresa)
        request = self.factory.delete(f"/beneficiarios/{beneficiario.pk}/")
        force_authenticate(request, user=self.user)
        response = self.destroy_view(request, pk=beneficiario.pk)
        self.assertEqual(
            response.status_code, status.HTTP_204_NO_CONTENT, getattr(response, "data", None)
        )
        self.assertFalse(Beneficiario.objects.filter(pk=beneficiario.pk).exists())

    def test_borrar_beneficiario_con_relaciones_devuelve_400_estructurado(self):
        beneficiario = _beneficiario(self.empresa)
        bloqueos_simulados = {
            "presupuesto": ["3 Registros Presupuestales (RP)"],
            "nomina": ["Empleado / aprendiz vinculado en nómina"],
        }

        request = self.factory.delete(f"/beneficiarios/{beneficiario.pk}/")
        force_authenticate(request, user=self.user)

        with patch(
            "apps.beneficiarios.views.beneficiario_views.verificar_relaciones",
            return_value=bloqueos_simulados,
        ):
            response = self.destroy_view(request, pk=beneficiario.pk)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)
        self.assertIn("detalle", response.data)
        self.assertEqual(response.data["relaciones"], bloqueos_simulados)
        # NO debe haberse borrado
        self.assertTrue(Beneficiario.objects.filter(pk=beneficiario.pk).exists())
