"""Tests calendario de reportes CGN (F3.5.h)."""

from __future__ import annotations

import datetime as dt
import uuid

import pytest

from cont_core.models import CalendarioReportes, TipoReporteCGN

pytestmark = pytest.mark.django_db


def test_crear_evento_calendario(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/calendario-reportes/",
        {
            "tipo_reporte": TipoReporteCGN.BDME,
            "vigencia": 2025,
            "mes": 12,
            "fecha_vencimiento": "2026-01-31",
            "notas": "Cierre anual BDME",
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content


def test_calendario_unico_por_tipo_vigencia_mes(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    CalendarioReportes.objects.create(
        tenant_id=tid, tipo_reporte=TipoReporteCGN.BDME,
        vigencia=2025, mes=12, fecha_vencimiento=dt.date(2026, 1, 31),
    )
    resp = contab_client.post(
        "/api/contabilidad/calendario-reportes/",
        {
            "tipo_reporte": TipoReporteCGN.BDME,
            "vigencia": 2025, "mes": 12,
            "fecha_vencimiento": "2026-02-15",
        },
        format="json",
    )
    assert resp.status_code in (400, 409)


def test_calendario_aislado_por_tenant(otro_tenant_client, tenant_id):
    CalendarioReportes.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        tipo_reporte=TipoReporteCGN.ECIC,
        vigencia=2025,
        fecha_vencimiento=dt.date(2026, 2, 28),
    )
    resp = otro_tenant_client.get("/api/contabilidad/calendario-reportes/")
    assert resp.status_code == 200
    assert resp.json()["count"] == 0
