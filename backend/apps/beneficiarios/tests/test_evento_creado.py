"""
F3.6.5 — Evento ``beneficiarios.creado.v1``.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_evento_creado -v 2 --keepdb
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
_SEQ = [850_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F365-CRE {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"cre{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _usuario(empresa: Empresa) -> Any:
    n = _nxt()
    return _User.objects.create_user(
        email=f"u{n}@test.co",
        password="Pass1234!",
        empresa=empresa,
    )


class EventoCreadoTests(TransactionTestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _usuario(self.empresa)
        self.create_view = BeneficiarioViewSet.as_view({"post": "create"})
        OutboxEvent.objects.all().delete()

    def _post_payload(self, **overrides) -> dict:
        n = _nxt()
        base = {
            "tipo_beneficiario": "PROVEEDOR",
            "tipo_persona": "JURIDICA",
            "tipo_identificacion": "NIT",
            "numero_identificacion": str(n),
            "razon_social": "Empresa Demo SAS",
            "direccion": "Calle 80 No 10-20 Bogotá",
            "estado": "ACTIVO",
        }
        base.update(overrides)
        return base

    def test_post_emite_evento_creado(self):
        request = self.factory.post(
            "/beneficiarios/",
            self._post_payload(),
            format="json",
        )
        force_authenticate(request, user=self.user)
        response = self.create_view(request)
        self.assertEqual(response.status_code, 201, response.data)

        beneficiario = Beneficiario.objects.get(empresa=self.empresa)
        eventos = OutboxEvent.objects.filter(topic="beneficiarios.creado.v1")
        self.assertEqual(eventos.count(), 1)
        evento = eventos.first()
        self.assertEqual(evento.tenant_id, self.empresa.pk)
        self.assertEqual(evento.payload["beneficiario_id"], beneficiario.pk)
        self.assertIn("snapshot", evento.payload)
        self.assertEqual(
            evento.payload["snapshot"]["tipo_beneficiario"],
            "PROVEEDOR",
        )

    def test_dedupe_key_creado_es_estable(self):
        request = self.factory.post(
            "/beneficiarios/",
            self._post_payload(),
            format="json",
        )
        force_authenticate(request, user=self.user)
        self.create_view(request)
        evento = OutboxEvent.objects.get(topic="beneficiarios.creado.v1")
        self.assertTrue(evento.dedupe_key.startswith("beneficiarios.creado.v1:"))
