"""
F3.6.5 — Evento ``beneficiarios.actualizado.v1`` con detección de
cambios reales.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_evento_actualizado -v 2 --keepdb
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
_SEQ = [851_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F365-UPD {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"upd{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _beneficiario(empresa: Empresa) -> Beneficiario:
    n = _nxt()
    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=str(n),
        tipo_persona="NATURAL",
        tipo_beneficiario="CONTRATISTA",
        primer_nombre="JUAN",
        primer_apellido="DEMO",
        direccion="Calle 80 No 10-20 Bogotá",
        estado="ACTIVO",
        created_by="test",
    )


class EventoActualizadoTests(TransactionTestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _User.objects.create_user(
            email=f"u{_nxt()}@test.co",
            password="Pass1234!",
            empresa=self.empresa,
        )
        self.partial_update = BeneficiarioViewSet.as_view({"patch": "partial_update"})
        OutboxEvent.objects.all().delete()

    def test_patch_con_cambio_emite_actualizado(self):
        beneficiario = _beneficiario(self.empresa)
        request = self.factory.patch(
            f"/beneficiarios/{beneficiario.pk}/",
            {"telefono": "3001112233"},
            format="json",
        )
        force_authenticate(request, user=self.user)
        response = self.partial_update(request, pk=beneficiario.pk)
        self.assertEqual(response.status_code, 200, response.data)

        eventos = OutboxEvent.objects.filter(topic="beneficiarios.actualizado.v1")
        self.assertEqual(eventos.count(), 1)
        cambios = eventos.first().payload["cambios"]
        self.assertIn("telefono", cambios)
        self.assertEqual(cambios["telefono"][1], "3001112233")

    def test_patch_sin_cambios_no_emite(self):
        beneficiario = _beneficiario(self.empresa)
        # PATCH con el mismo valor: no debe emitir
        request = self.factory.patch(
            f"/beneficiarios/{beneficiario.pk}/",
            {"telefono": beneficiario.telefono or ""},
            format="json",
        )
        force_authenticate(request, user=self.user)
        response = self.partial_update(request, pk=beneficiario.pk)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(
            OutboxEvent.objects.filter(topic="beneficiarios.actualizado.v1").count(),
            0,
        )

    def test_patch_multiples_cambios_se_registran_todos(self):
        beneficiario = _beneficiario(self.empresa)
        request = self.factory.patch(
            f"/beneficiarios/{beneficiario.pk}/",
            {"ciudad": "Medellín", "departamento": "Antioquia"},
            format="json",
        )
        force_authenticate(request, user=self.user)
        self.partial_update(request, pk=beneficiario.pk)
        evento = OutboxEvent.objects.get(topic="beneficiarios.actualizado.v1")
        self.assertIn("ciudad", evento.payload["cambios"])
        self.assertIn("departamento", evento.payload["cambios"])
