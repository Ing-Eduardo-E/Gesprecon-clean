"""Tests cambios relevantes CGN (F3.5.h)."""

from __future__ import annotations

import datetime as dt
import uuid

import pytest

from cont_core.chip_service import ChipCambiosRelevantesService
from cont_core.models import CambioRelevanteCGN

pytestmark = pytest.mark.django_db


def test_cambios_endpoint_crud(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/cambios-relevantes/",
        {
            "vigencia": 2025,
            "descripcion": "Reclasificación cuenta 1110",
            "justificacion": "Convergencia NICSP",
            "fecha": "2025-06-30",
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content


def test_cambios_listado_aislado_por_tenant(
    contab_client, otro_tenant_client, tenant_id,
):
    CambioRelevanteCGN.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        vigencia=2025,
        descripcion="X", justificacion="Y",
        fecha=dt.date(2025, 1, 1),
    )
    assert otro_tenant_client.get(
        "/api/contabilidad/cambios-relevantes/"
    ).json()["count"] == 0


def test_servicio_genera_reporte_cambios(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    CambioRelevanteCGN.objects.create(
        tenant_id=tid, vigencia=2025,
        descripcion="Cambio 1", justificacion="Razón 1",
        fecha=dt.date(2025, 3, 15),
    )
    CambioRelevanteCGN.objects.create(
        tenant_id=tid, vigencia=2025,
        descripcion="Cambio 2", justificacion="Razón 2",
        fecha=dt.date(2025, 7, 20),
    )
    payload, hash_ = ChipCambiosRelevantesService.generar_reporte_cambios(
        tenant_id=tid, vigencia=2025,
    )
    assert len(payload["cambios"]) == 2
    assert payload["cambios"][0]["descripcion"] == "Cambio 1"
    assert len(hash_) == 64


def test_servicio_cambios_vacio_si_no_hay_registros(tenant_id):
    payload, _ = ChipCambiosRelevantesService.generar_reporte_cambios(
        tenant_id=uuid.UUID(str(tenant_id)), vigencia=2025,
    )
    assert payload["cambios"] == []
