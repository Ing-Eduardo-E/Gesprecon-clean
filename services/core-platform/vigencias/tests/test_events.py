"""Tests de eventos del dominio Vigencia."""

from __future__ import annotations

import datetime as dt
import uuid

from django.db import transaction
from django.test import TestCase

from common.models import Outbox
from vigencias.events import emit_vigencia_closed, emit_vigencia_opened


class _FakeVigencia:
    def __init__(self, **overrides):
        self.id = uuid.uuid4()
        self.empresa_id = uuid.uuid4()
        self.anio = 2026
        self.fecha_apertura = dt.date(2026, 1, 1)
        self.fecha_cierre = None
        self.__dict__.update(overrides)


class VigenciaEventsTests(TestCase):
    def setUp(self):
        Outbox.objects.all().delete()

    def test_emit_opened_v1_estructura(self):
        v = _FakeVigencia()
        with transaction.atomic():
            emit_vigencia_opened(v)
        row = Outbox.objects.get(event_type="core.vigencia.opened.v1")
        self.assertEqual(row.payload["vigencia_id"], str(v.id))
        self.assertEqual(row.payload["empresa_id"], str(v.empresa_id))
        self.assertEqual(row.payload["anio"], 2026)
        self.assertEqual(row.payload["fecha_apertura"], "2026-01-01")
        self.assertEqual(row.payload["tenant_id"], str(v.empresa_id))

    def test_emit_closed_v1_estructura(self):
        v = _FakeVigencia(fecha_cierre=dt.date(2026, 12, 31))
        with transaction.atomic():
            emit_vigencia_closed(v)
        row = Outbox.objects.get(event_type="core.vigencia.closed.v1")
        self.assertEqual(row.payload["fecha_cierre"], "2026-12-31")
        self.assertEqual(row.payload["anio"], 2026)

    def test_emit_opened_fecha_apertura_null_serializa_none(self):
        v = _FakeVigencia(fecha_apertura=None)
        with transaction.atomic():
            emit_vigencia_opened(v)
        row = Outbox.objects.get(event_type="core.vigencia.opened.v1")
        self.assertIsNone(row.payload["fecha_apertura"])
