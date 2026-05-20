"""
F3.6.3 Bloque C — Cambio de tipo_beneficiario bloqueado cuando el
beneficiario es responsable presupuestal (CDP / RP / OP / PP).

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_cambio_tipo_bloqueado_por_responsable_presupuestal -v 2 --keepdb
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
_SEQ = [822_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F363C-RP {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"rp{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"u{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


def _empleado(empresa: Empresa) -> Beneficiario:
    n = _nxt()
    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=str(n),
        tipo_persona="NATURAL",
        tipo_beneficiario="EMPLEADO",
        clase_empleado="CARRERA_ADMINISTRATIVA",
        primer_nombre="Resp",
        primer_apellido="Test",
        direccion="Calle 80 No 10-20 Bogotá",
        created_by="test",
    )


class CambioTipoBloqueadoPorResponsablePresupuestalTests(TestCase):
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

    def test_bloqueo_si_es_responsable_de_cdps(self):
        beneficiario = _empleado(self.empresa)
        with patch(
            "apps.beneficiarios.application.use_cases.validar_cambio_tipo._accesors_poblados",
            return_value=["cdps_responsable"],
        ):
            response = self._request_cambio(beneficiario, "PROVEEDOR")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertIn("presupuesto", response.data["bloqueos"])
        self.assertEqual(
            response.data["tipos_requeridos"]["presupuesto"],
            ["EMPLEADO"],
        )

    def test_bloqueo_si_tiene_roles_responsable(self):
        beneficiario = _empleado(self.empresa)
        with patch(
            "apps.beneficiarios.application.use_cases.validar_cambio_tipo._accesors_poblados",
            return_value=["roles_responsable"],
        ):
            response = self._request_cambio(beneficiario, "CONTRATISTA")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertIn("presupuesto", response.data["bloqueos"])
