"""
F3.6.3 Bloque C — Cambio de tipo_beneficiario bloqueado por contratos activos.

Si el beneficiario actúa como contratista, supervisor o interventor en
algún contrato vivo, no puede cambiar a un tipo fuera de los conjuntos
``TIPOS_CONTRATISTA`` / ``TIPOS_SUPERVISOR``.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_cambio_tipo_bloqueado_por_contrato_activo -v 2 --keepdb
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
_SEQ = [821_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F363C-CTR {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"ctr{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"u{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


def _beneficiario(empresa: Empresa, tipo: str = "CONTRATISTA") -> Beneficiario:
    n = _nxt()
    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=str(n),
        tipo_persona="NATURAL",
        tipo_beneficiario=tipo,
        primer_nombre="Jhon",
        primer_apellido="Tester",
        direccion="Calle 80 No 10-20 Bogotá",
        created_by="test",
    )


class CambioTipoBloqueadoPorContratoActivoTests(TestCase):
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

    def test_bloqueo_si_existe_contrato_como_contratista(self):
        beneficiario = _beneficiario(self.empresa, tipo="CONTRATISTA")
        with patch(
            "apps.beneficiarios.application.use_cases.validar_cambio_tipo._accesors_poblados",
            return_value=["contratos_como_contratista"],
        ):
            response = self._request_cambio(beneficiario, "EMPLEADO")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertIn("bloqueos", response.data)
        self.assertIn("contratacion", response.data["bloqueos"])
        self.assertIn("CONTRATISTA", response.data["tipos_requeridos"]["contratacion"])
        beneficiario.refresh_from_db()
        self.assertEqual(beneficiario.tipo_beneficiario, "CONTRATISTA")

    def test_bloqueo_si_existe_contrato_supervisado(self):
        beneficiario = _beneficiario(self.empresa, tipo="EMPLEADO")
        # forzar clase_empleado obligatoria
        beneficiario.clase_empleado = "CARRERA_ADMINISTRATIVA"
        beneficiario.save(update_fields=["clase_empleado"])
        with patch(
            "apps.beneficiarios.application.use_cases.validar_cambio_tipo._accesors_poblados",
            return_value=["contratos_supervisados"],
        ):
            response = self._request_cambio(beneficiario, "PROVEEDOR")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertEqual(response.data["tipos_requeridos"]["contratacion"], ["EMPLEADO"])
