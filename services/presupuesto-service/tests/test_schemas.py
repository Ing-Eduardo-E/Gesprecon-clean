"""Verifica presencia de schemas presupuesto.* publicados."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

SCHEMAS_DIR = Path(__file__).resolve().parents[3] / "shared" / "events" / "presupuesto"

EVENTOS = [
    "ingreso_creado", "ingreso_actualizado",
    "gasto_creado", "gasto_actualizado",
    "cdp_creado", "rp_creado", "op_creado", "pp_creado",
    "modificacion_creada",
]


@pytest.mark.parametrize("evt", EVENTOS)
def test_schema_existe_y_tiene_titulo(evt):
    path = SCHEMAS_DIR / f"{evt}.schema.json"
    assert path.exists(), f"Falta {path}"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["title"].startswith("presupuesto."), data["title"]
    assert "tenant_id" in data["required"]


def test_total_schemas_publicados():
    schemas = list(SCHEMAS_DIR.glob("*.schema.json"))
    assert len(schemas) >= 9
