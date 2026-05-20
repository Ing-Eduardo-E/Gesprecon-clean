"""Tests F3.0 — presencia de schemas y registry de handlers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core_consumer import handlers as handlers_module

SCHEMAS_DIR = Path(__file__).resolve().parents[4] / "shared" / "events" / "iam"


def test_schemas_iam_tenant_existen():
    for evt in ("tenant_created", "tenant_updated", "tenant_deleted"):
        path = SCHEMAS_DIR / f"{evt}.schema.json"
        assert path.exists(), f"Falta {path}"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["title"].startswith("iam.tenant.")


def test_registry_contiene_handlers_iam_tenant():
    """``HANDLERS`` debe registrar los 3 verbos: created/updated/deleted."""
    assert set(handlers_module.HANDLERS) >= {
        "iam.tenant.created.v1",
        "iam.tenant.updated.v1",
        "iam.tenant.deleted.v1",
    }


def test_get_handler_devuelve_callable():
    h = handlers_module.get_handler("iam.tenant.created.v1")
    assert callable(h)
    assert handlers_module.get_handler("desconocido") is None
