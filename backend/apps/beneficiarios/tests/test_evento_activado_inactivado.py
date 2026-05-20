"""
F3.6.5 — Eventos ``beneficiarios.activado.v1`` y ``inactivado.v1``.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_evento_activado_inactivado -v 2 --keepdb
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth import get_user_model
from django.test import TransactionTestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.beneficiarios.models import Beneficiario
from apps.beneficiarios.views.beneficiario_views import BeneficiarioViewSet
from apps.comun.models import Empresa, OutboxEvent

_User: Any = get_user_model()
_SEQ = [853_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F365-EST {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"est{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _beneficiario(empresa: Empresa, estado: str) -> Beneficiario:
    n = _nxt()
    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=str(n),
        tipo_persona="NATURAL",
        tipo_beneficiario="PROVEEDOR",
        primer_nombre="EST",
        primer_apellido="TEST",
        direccion="Calle 80 No 10-20 Bogotá",
        estado=estado,
        created_by="test",
    )


class EventoActivadoInactivadoTests(TransactionTestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _User.objects.create_user(
            email=f"u{_nxt()}@test.co",
            password="Pass1234!",
            empresa=self.empresa,
        )
        self.activar = BeneficiarioViewSet.as_view({"post": "activar"})
        self.inactivar = BeneficiarioViewSet.as_view({"post": "inactivar"})
        OutboxEvent.objects.all().delete()

    def test_activar_emite_evento(self):
        b = _beneficiario(self.empresa, estado="INACTIVO")
        request = self.factory.post(f"/beneficiarios/{b.pk}/activar/")
        force_authenticate(request, user=self.user)
        response = self.activar(request, pk=b.pk)
        self.assertEqual(response.status_code, 200, response.data)
        eventos = OutboxEvent.objects.filter(topic="beneficiarios.activado.v1")
        self.assertEqual(eventos.count(), 1)
        self.assertEqual(eventos.first().payload["beneficiario_id"], b.pk)

    def test_activar_idempotente_no_re_emite(self):
        b = _beneficiario(self.empresa, estado="ACTIVO")
        request = self.factory.post(f"/beneficiarios/{b.pk}/activar/")
        force_authenticate(request, user=self.user)
        self.activar(request, pk=b.pk)
        self.assertEqual(
            OutboxEvent.objects.filter(topic="beneficiarios.activado.v1").count(),
            0,
        )

    def test_inactivar_emite_evento(self):
        b = _beneficiario(self.empresa, estado="ACTIVO")
        request = self.factory.post(f"/beneficiarios/{b.pk}/inactivar/")
        force_authenticate(request, user=self.user)
        response = self.inactivar(request, pk=b.pk)
        self.assertEqual(response.status_code, 200, response.data)
        eventos = OutboxEvent.objects.filter(topic="beneficiarios.inactivado.v1")
        self.assertEqual(eventos.count(), 1)
