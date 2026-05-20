"""
F3.6.3 Bloque C — Cambio de tipo_beneficiario bloqueado cuando aparece
como tercero en comprobantes / asientos contables.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_cambio_tipo_bloqueado_por_tercero_contable -v 2 --keepdb
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.beneficiarios.models import Beneficiario
from apps.beneficiarios.views.beneficiario_views import BeneficiarioViewSet
from apps.comun.models import Empresa

_User: Any = get_user_model()
_SEQ = [823_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F363C-TCO {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"tco{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"u{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


def _proveedor(empresa: Empresa) -> Beneficiario:
    n = _nxt()
    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion="NIT",
        numero_identificacion=str(n),  # sin DV → validator no exige
        tipo_persona="JURIDICA",
        tipo_beneficiario="PROVEEDOR",
        razon_social="Proveedor Demo SAS",
        direccion="Calle 80 No 10-20 Bogotá",
        created_by="test",
    )


class CambioTipoBloqueadoPorTerceroContableTests(TestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _usuario(self.empresa)
        self.partial_update = BeneficiarioViewSet.as_view({"patch": "partial_update"})

    def _request_cambio(self, beneficiario, nuevo_tipo: str):
        request = self.factory.patch(
            f"/beneficiarios/{beneficiario.pk}/",
            {"tipo_beneficiario": nuevo_tipo},
            format="json",
        )
        force_authenticate(request, user=self.user)
        return self.partial_update(request, pk=beneficiario.pk)

    def test_bloqueo_si_es_tercero_de_soportes_contables(self):
        beneficiario = _proveedor(self.empresa)
        with patch(
            "apps.beneficiarios.application.use_cases.validar_cambio_tipo._accesors_poblados",
            return_value=["soportes_contables"],
        ):
            response = self._request_cambio(beneficiario, "OTRO")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertIn("contabilidad", response.data["bloqueos"])
        # OTRO no está en TIPOS_TERCERO_CONTABLE → debe rechazar
        self.assertNotIn("OTRO", response.data["tipos_requeridos"]["contabilidad"])

    def test_permite_cambio_a_otro_tipo_de_tercero_valido(self):
        beneficiario = _proveedor(self.empresa)
        with patch(
            "apps.beneficiarios.application.use_cases.validar_cambio_tipo._accesors_poblados",
            return_value=["soportes_contables"],
        ):
            # CONTRATISTA sí está en TIPOS_TERCERO_CONTABLE
            response = self._request_cambio(beneficiario, "CONTRATISTA")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        beneficiario.refresh_from_db()
        self.assertEqual(beneficiario.tipo_beneficiario, "CONTRATISTA")
