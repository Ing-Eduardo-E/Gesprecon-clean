"""
F3.6.3 Bloque C — Cambio de tipo_beneficiario permitido cuando no hay
vínculos activos en otros módulos.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_cambio_tipo_permitido_sin_relaciones -v 2 --keepdb
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.beneficiarios.application.use_cases import validar_cambio_tipo
from apps.beneficiarios.models import Beneficiario
from apps.beneficiarios.views.beneficiario_views import BeneficiarioViewSet
from apps.comun.models import Empresa

_User: Any = get_user_model()
_SEQ = [824_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F363C-OK {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"ok{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"u{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


def _beneficiario(empresa: Empresa, tipo: str = "PROVEEDOR") -> Beneficiario:
    n = _nxt()
    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion="NIT",
        numero_identificacion=str(n),  # sin DV
        tipo_persona="JURIDICA",
        tipo_beneficiario=tipo,
        razon_social="Sin Relaciones SAS",
        direccion="Calle 80 No 10-20 Bogotá",
        created_by="test",
    )


class CambioTipoPermitidoSinRelacionesTests(TestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _usuario(self.empresa)
        self.partial_update = BeneficiarioViewSet.as_view({"patch": "partial_update"})

    def test_use_case_devuelve_none_sin_relaciones(self):
        beneficiario = _beneficiario(self.empresa, tipo="PROVEEDOR")
        self.assertIsNone(validar_cambio_tipo(beneficiario, "CONTRATISTA"))

    def test_use_case_devuelve_none_si_no_hay_cambio(self):
        beneficiario = _beneficiario(self.empresa, tipo="PROVEEDOR")
        self.assertIsNone(validar_cambio_tipo(beneficiario, "PROVEEDOR"))

    def test_patch_sin_tipo_no_dispara_validacion(self):
        beneficiario = _beneficiario(self.empresa, tipo="PROVEEDOR")
        request = self.factory.patch(
            f"/beneficiarios/{beneficiario.pk}/",
            {"direccion": "Carrera 7 No 99-88 Bogotá"},
            format="json",
        )
        force_authenticate(request, user=self.user)
        response = self.partial_update(request, pk=beneficiario.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)

    def test_cambio_tipo_permitido_devuelve_200(self):
        beneficiario = _beneficiario(self.empresa, tipo="PROVEEDOR")
        request = self.factory.patch(
            f"/beneficiarios/{beneficiario.pk}/",
            {"tipo_beneficiario": "CONTRATISTA"},
            format="json",
        )
        force_authenticate(request, user=self.user)
        response = self.partial_update(request, pk=beneficiario.pk)
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        beneficiario.refresh_from_db()
        self.assertEqual(beneficiario.tipo_beneficiario, "CONTRATISTA")
