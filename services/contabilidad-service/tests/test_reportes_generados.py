"""Tests ReporteGenerado + action generar/enviar/estado (F3.5.h)."""

from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

import pytest

from cont_core.models import (
    CambioRelevanteCGN,
    DeudorMorosoBDME,
    EstadoReporte,
    EvaluacionECIC,
    ReporteGenerado,
    TipoReporteCGN,
)

pytestmark = pytest.mark.django_db


def _crear_reporte(client, tipo, vigencia=2025, mes=None):
    payload = {"tipo_reporte": tipo, "vigencia": vigencia}
    if mes is not None:
        payload["mes"] = mes
    resp = client.post(
        "/api/contabilidad/reportes-generados/", payload, format="json",
    )
    assert resp.status_code == 201, resp.content
    return resp.json()["id"]


def test_generar_bdme_marca_estado_generado(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    DeudorMorosoBDME.objects.create(
        tenant_id=tid, tercero_id=uuid.uuid4(),
        identificacion="900-1", nombre_tercero="X",
        valor_mora=Decimal("8000000.00"),
        dias_vencidos=200, supera_umbral=True,
        vigencia=2025, mes=12,
    )
    rid = _crear_reporte(contab_client, TipoReporteCGN.BDME, mes=12)
    resp = contab_client.post(f"/api/contabilidad/reportes-generados/{rid}/generar/")
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body["estado"] == EstadoReporte.GENERADO
    assert len(body["hash_contenido"]) == 64
    assert body["archivo"]  # archivo guardado


def test_generar_ecic_requiere_evaluacion_completa(contab_client, tenant_id):
    rid = _crear_reporte(contab_client, TipoReporteCGN.ECIC)
    # Sin EvaluacionECIC creada → debe fallar
    resp = contab_client.post(f"/api/contabilidad/reportes-generados/{rid}/generar/")
    assert resp.status_code == 400


def test_generar_ecic_ok(contab_client, tenant_id):
    EvaluacionECIC.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        vigencia=2025,
        respuestas={f"p{n}": "4" for n in range(1, 33)},
    )
    rid = _crear_reporte(contab_client, TipoReporteCGN.ECIC)
    resp = contab_client.post(f"/api/contabilidad/reportes-generados/{rid}/generar/")
    assert resp.status_code == 200, resp.content
    body = resp.json()
    assert body["payload"]["valoracion_cualitativa"] == "ADECUADO"


def test_enviar_solo_si_generado(contab_client):
    rid = _crear_reporte(contab_client, TipoReporteCGN.CAMBIOS)
    # En estado PENDIENTE no se puede enviar
    resp = contab_client.post(f"/api/contabilidad/reportes-generados/{rid}/enviar/")
    assert resp.status_code == 400


def test_flujo_generar_enviar_estado(contab_client):
    rid = _crear_reporte(contab_client, TipoReporteCGN.CAMBIOS)
    contab_client.post(f"/api/contabilidad/reportes-generados/{rid}/generar/")
    resp_env = contab_client.post(f"/api/contabilidad/reportes-generados/{rid}/enviar/")
    assert resp_env.status_code == 200
    assert resp_env.json()["estado"] == EstadoReporte.ENVIADO

    resp_est = contab_client.post(
        f"/api/contabilidad/reportes-generados/{rid}/estado/",
        {"estado": EstadoReporte.ACEPTADO, "respuesta": "OK CGN"},
        format="json",
    )
    assert resp_est.status_code == 200
    assert resp_est.json()["estado"] == EstadoReporte.ACEPTADO
    assert resp_est.json()["respuesta_cgn"] == "OK CGN"
