"""Tests ECIC (F3.5.h)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_core.chip_service import ChipECICService, ECICValidationError
from cont_core.models import EvaluacionECIC

pytestmark = pytest.mark.django_db


def _respuestas(valor=4):
    return {f"p{n}": str(valor) for n in range(1, 33)}


def test_ecic_valida_32_preguntas(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    eval_obj = EvaluacionECIC.objects.create(
        tenant_id=tid, vigencia=2025, respuestas={"p1": "5"},
    )
    with pytest.raises(ECICValidationError):
        ChipECICService.validar_respuestas(eval_obj.respuestas)


def test_ecic_rechaza_valores_fuera_de_rango():
    with pytest.raises(ECICValidationError):
        ChipECICService.validar_respuestas({**_respuestas(), "p1": "9"})


def test_ecic_genera_formulario_calcula_puntaje_y_valoracion(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    EvaluacionECIC.objects.create(
        tenant_id=tid, vigencia=2025, respuestas=_respuestas(valor=4),
    )
    payload, hash_ = ChipECICService.generar_formulario_ecic(
        tenant_id=tid, vigencia=2025,
    )
    assert Decimal(payload["puntaje_total"]) == Decimal("4.00")
    assert payload["valoracion_cualitativa"] == "ADECUADO"
    assert len(hash_) == 64


def test_ecic_eficiente_si_puntaje_alto(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    EvaluacionECIC.objects.create(
        tenant_id=tid, vigencia=2025, respuestas=_respuestas(valor=5),
    )
    payload, _ = ChipECICService.generar_formulario_ecic(
        tenant_id=tid, vigencia=2025,
    )
    assert payload["valoracion_cualitativa"] == "EFICIENTE"


def test_ecic_endpoint_crud(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/evaluaciones-ecic/",
        {"vigencia": 2025, "respuestas": _respuestas(valor=3)},
        format="json",
    )
    assert resp.status_code == 201, resp.content
    assert resp.json()["vigencia"] == 2025


def test_ecic_unica_por_tenant_vigencia(contab_client, tenant_id):
    EvaluacionECIC.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)), vigencia=2025,
    )
    resp = contab_client.post(
        "/api/contabilidad/evaluaciones-ecic/",
        {"vigencia": 2025},
        format="json",
    )
    assert resp.status_code in (400, 409)
