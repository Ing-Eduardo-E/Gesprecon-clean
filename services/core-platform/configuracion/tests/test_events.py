"""Tests de eventos del dominio Configuración (festivos)."""

from __future__ import annotations

import datetime as dt
import uuid

from django.db import transaction
from django.test import TestCase

from common.models import Outbox
from configuracion.events import emit_festivo_created, emit_festivo_deleted


class _FakeFestivo:
    def __init__(self, **overrides):
        self.id = uuid.uuid4()
        self.empresa_id = uuid.uuid4()
        self.fecha = dt.date(2026, 6, 30)
        self.nombre = "Aniversario"
        self.es_recurrente = True
        self.__dict__.update(overrides)


class FestivoEventsTests(TestCase):
    def setUp(self):
        Outbox.objects.all().delete()

    def test_emit_created_v1_estructura(self):
        f = _FakeFestivo()
        with transaction.atomic():
            emit_festivo_created(f)
        row = Outbox.objects.get(event_type="core.festivo.created.v1")
        self.assertEqual(row.payload["festivo_id"], str(f.id))
        self.assertEqual(row.payload["empresa_id"], str(f.empresa_id))
        self.assertEqual(row.payload["nombre"], "Aniversario")
        self.assertTrue(row.payload["recurrente"])
        self.assertEqual(row.payload["fecha"], "2026-06-30")

    def test_emit_deleted_v1_estructura(self):
        festivo_id = uuid.uuid4()
        empresa_id = uuid.uuid4()
        with transaction.atomic():
            emit_festivo_deleted(festivo_id, empresa_id)
        row = Outbox.objects.get(event_type="core.festivo.deleted.v1")
        self.assertEqual(row.payload["festivo_id"], str(festivo_id))
        self.assertEqual(row.payload["empresa_id"], str(empresa_id))
        self.assertEqual(row.payload["tenant_id"], str(empresa_id))
