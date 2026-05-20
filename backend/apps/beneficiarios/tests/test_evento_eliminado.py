"""
F3.6.5 — Evento ``beneficiarios.eliminado.v1``.

Ejecutar:
    python manage.py test apps.beneficiarios.tests.test_evento_eliminado -v 2 --keepdb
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
_SEQ = [852_000_000]


def _nxt() -> int:
    _SEQ[0] += 1
    return _SEQ[0]


def _empresa() -> Empresa:
    n = _nxt()
    return Empresa.objects.create(
        nombre=f"Emp F365-DEL {n}",
        nit=f"{n}-1",
        tipo="PUBLICA",
        email=f"del{n}@test.co",
        ciudad="Bogota D.C.",
    )


def _beneficiario(empresa: Empresa) -> Beneficiario:
    n = _nxt()
    return Beneficiario.objects.create(
        empresa=empresa,
        tipo_identificacion="CC",
        numero_identificacion=str(n),
        tipo_persona="NATURAL",
        tipo_beneficiario="PROVEEDOR",
        primer_nombre="ELIM",
        primer_apellido="TEST",
        direccion="Calle 80 No 10-20 Bogotá",
        estado="ACTIVO",
        created_by="test",
    )


class EventoEliminadoTests(TransactionTestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()
        self.empresa = _empresa()
        self.user = _User.objects.create_user(
            email=f"u{_nxt()}@test.co",
            password="Pass1234!",
            empresa=self.empresa,
        )
        self.destroy = BeneficiarioViewSet.as_view({"delete": "destroy"})
        OutboxEvent.objects.all().delete()

    def test_delete_emite_evento_eliminado(self):
        beneficiario = _beneficiario(self.empresa)
        bid = beneficiario.pk
        nid = beneficiario.numero_identificacion

        request = self.factory.delete(f"/beneficiarios/{bid}/")
        force_authenticate(request, user=self.user)
        response = self.destroy(request, pk=bid)
        self.assertEqual(response.status_code, 204, response.data)

        eventos = OutboxEvent.objects.filter(topic="beneficiarios.eliminado.v1")
        self.assertEqual(eventos.count(), 1)
        evento = eventos.first()
        self.assertEqual(evento.tenant_id, self.empresa.pk)
        self.assertEqual(evento.payload["beneficiario_id"], bid)
        self.assertEqual(evento.payload["snapshot"]["numero_identificacion"], nid)

    def test_delete_bloqueado_no_emite(self):
        beneficiario = _beneficiario(self.empresa)
        from unittest.mock import patch

        request = self.factory.delete(f"/beneficiarios/{beneficiario.pk}/")
        force_authenticate(request, user=self.user)
        with patch(
            "apps.beneficiarios.views.beneficiario_views.verificar_relaciones",
            return_value={"nomina": ["x"]},
        ):
            response = self.destroy(request, pk=beneficiario.pk)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            OutboxEvent.objects.filter(topic="beneficiarios.eliminado.v1").count(),
            0,
        )
