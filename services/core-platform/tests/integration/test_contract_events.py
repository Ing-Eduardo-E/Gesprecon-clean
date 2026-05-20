"""Contract tests: cada `event_type` válida payload contra JSON Schema en /shared/events/core/."""

from __future__ import annotations

import datetime as dt
import json
import uuid
from pathlib import Path

import jsonschema
from django.db import transaction
from django.test import TestCase

from common.models import Outbox
from configuracion.events import emit_festivo_created, emit_festivo_deleted
from tenants.events import emit_tenant_created, emit_tenant_updated
from vigencias.events import emit_vigencia_closed, emit_vigencia_opened


# repo root: services/core-platform/tests/integration/test_x.py → up 4
REPO_ROOT = Path(__file__).resolve().parents[4]
SCHEMAS_DIR = REPO_ROOT / "shared" / "events" / "core"


def _load_schema(filename: str) -> dict:
    path = SCHEMAS_DIR / filename
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


class _FakeEmpresa:
    def __init__(self):
        self.id = uuid.uuid4()
        self.schema_name = f"empresa_{uuid.uuid4().hex[:8]}"
        self.nombre = "Empresa Test"
        self.razon_social = "Empresa Test S.A.S."
        self.nit = "900123456-7"


class _FakeVigencia:
    def __init__(self, anio=2026):
        self.id = uuid.uuid4()
        self.empresa_id = uuid.uuid4()
        self.anio = anio
        self.fecha_apertura = dt.date(anio, 1, 1)
        self.fecha_cierre = dt.date(anio, 12, 31)


class _FakeFestivo:
    def __init__(self):
        self.id = uuid.uuid4()
        self.empresa_id = uuid.uuid4()
        self.fecha = dt.date(2026, 5, 20)
        self.nombre = "Festivo Empresa"
        self.es_recurrente = True


class ContractEventsTests(TestCase):
    def setUp(self):
        Outbox.objects.all().delete()

    def _ultimo_payload(self, event_type: str) -> dict:
        row = Outbox.objects.get(event_type=event_type)
        return row.payload

    def test_tenant_created_v1_cumple_schema(self):
        schema = _load_schema("tenant_created.schema.json")
        with transaction.atomic():
            emit_tenant_created(_FakeEmpresa())
        payload = self._ultimo_payload("core.tenant.created.v1")
        jsonschema.validate(instance=payload, schema=schema)

    def test_tenant_updated_v1_cumple_schema(self):
        schema = _load_schema("tenant_updated.schema.json")
        with transaction.atomic():
            emit_tenant_updated(
                _FakeEmpresa(),
                cambios=[{"campo": "razon_social", "anterior": "x", "nuevo": "y"}],
            )
        payload = self._ultimo_payload("core.tenant.updated.v1")
        jsonschema.validate(instance=payload, schema=schema)

    def test_vigencia_opened_v1_cumple_schema(self):
        schema = _load_schema("vigencia_opened.schema.json")
        with transaction.atomic():
            emit_vigencia_opened(_FakeVigencia())
        payload = self._ultimo_payload("core.vigencia.opened.v1")
        jsonschema.validate(instance=payload, schema=schema)

    def test_vigencia_closed_v1_cumple_schema(self):
        schema = _load_schema("vigencia_closed.schema.json")
        with transaction.atomic():
            emit_vigencia_closed(_FakeVigencia())
        payload = self._ultimo_payload("core.vigencia.closed.v1")
        jsonschema.validate(instance=payload, schema=schema)

    def test_festivo_created_v1_cumple_schema(self):
        schema = _load_schema("festivo_created.schema.json")
        with transaction.atomic():
            emit_festivo_created(_FakeFestivo())
        payload = self._ultimo_payload("core.festivo.created.v1")
        jsonschema.validate(instance=payload, schema=schema)

    def test_festivo_deleted_v1_cumple_schema(self):
        schema = _load_schema("festivo_deleted.schema.json")
        with transaction.atomic():
            emit_festivo_deleted(uuid.uuid4(), uuid.uuid4())
        payload = self._ultimo_payload("core.festivo.deleted.v1")
        jsonschema.validate(instance=payload, schema=schema)
