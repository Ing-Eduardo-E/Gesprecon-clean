"""Tests de eventos del dominio Tenant."""

from __future__ import annotations

import uuid
from unittest.mock import patch

from django.db import transaction
from django.test import TestCase

from common.models import Outbox
from tenants.events import emit_tenant_created, emit_tenant_updated


class _FakeEmpresa:
    def __init__(self):
        self.id = uuid.uuid4()
        self.schema_name = "emp_test"
        self.nombre = "Empresa Test"
        self.nit = "900123456-7"


class TenantEventsTests(TestCase):
    def setUp(self):
        Outbox.objects.all().delete()
        self.empresa = _FakeEmpresa()

    def test_emit_tenant_created_persiste_evento_v1(self):
        with transaction.atomic():
            emit_tenant_created(self.empresa)
        rows = list(Outbox.objects.all())
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row.event_type, "core.tenant.created.v1")
        self.assertEqual(row.payload["empresa_id"], str(self.empresa.id))
        self.assertEqual(row.payload["schema_name"], "emp_test")
        self.assertEqual(row.payload["nit"], "900123456-7")
        self.assertEqual(row.payload["tenant_id"], str(self.empresa.id))

    def test_emit_tenant_updated_serializa_cambios(self):
        cambios = [{"field": "nombre", "old": "A", "new": "B"}]
        with transaction.atomic():
            emit_tenant_updated(self.empresa, cambios)
        row = Outbox.objects.get(event_type="core.tenant.updated.v1")
        self.assertEqual(row.payload["empresa_id"], str(self.empresa.id))
        self.assertEqual(row.payload["cambios"], cambios)
