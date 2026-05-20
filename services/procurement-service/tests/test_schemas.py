"""Conformidad de JSON Schemas de eventos contratación — Fase C."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest

jsonschema = pytest.importorskip("jsonschema")


SCHEMAS_DIR = (
    Path(__file__).resolve().parents[3] / "shared" / "events" / "contratacion"
)


def _load(name: str) -> dict:
    return json.loads((SCHEMAS_DIR / f"{name}.schema.json").read_text(encoding="utf-8"))


def _tid() -> str:
    return str(uuid.uuid4())


PAYLOADS_VALIDOS = {
    "proceso_creado": {
        "proceso_id": _tid(),
        "objeto": "x", "modalidad": "LICITACION_PUBLICA",
        "valor_estimado": "100", "tenant_id": _tid(),
    },
    "proceso_actualizado": {
        "proceso_id": _tid(), "changed_fields": ["estado"],
        "tenant_id": _tid(),
    },
    "contrato_creado": {
        "contrato_id": _tid(), "proceso_id": _tid(),
        "valor": "100", "tenant_id": _tid(),
    },
    "contrato_actualizado": {
        "contrato_id": _tid(), "changed_fields": ["valor"],
        "tenant_id": _tid(),
    },
    "documento_creado": {
        "tipo": "ESTUDIO_PREVIO", "tenant_id": _tid(),
    },
    "modificacion_creada": {
        "modificacion_id": _tid(), "contrato_id": _tid(),
        "tipo": "ADICION", "tenant_id": _tid(),
    },
    "liquidacion_creada": {
        "liquidacion_id": _tid(), "contrato_id": _tid(),
        "fecha": "2026-12-31", "tenant_id": _tid(),
    },
}


@pytest.mark.parametrize("nombre,payload", list(PAYLOADS_VALIDOS.items()))
def test_payload_minimo_es_valido(nombre, payload):
    schema = _load(nombre)
    jsonschema.Draft202012Validator(schema).validate(payload)


def test_proceso_creado_falla_sin_required():
    schema = _load("proceso_creado")
    with pytest.raises(jsonschema.exceptions.ValidationError):
        jsonschema.Draft202012Validator(schema).validate(
            {"objeto": "x", "tenant_id": _tid()},
        )
