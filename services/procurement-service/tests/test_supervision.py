"""Supervisión — Fase C."""

from __future__ import annotations

import uuid

import pytest

pytestmark = pytest.mark.django_db


URL = "/api/contratacion/supervision/"


def test_crear_supervision(client, crear_contrato_factory):
    c = crear_contrato_factory()
    res = client.post(URL, {
        "contrato": str(c.id),
        "supervisor_id": str(uuid.uuid4()),
    }, format="json")
    assert res.status_code == 201, res.content


def test_registrar_seguimiento_anexa_informe(client, crear_contrato_factory):
    c = crear_contrato_factory()
    r1 = client.post(URL, {
        "contrato": str(c.id), "supervisor_id": str(uuid.uuid4()),
    }, format="json")
    sid = r1.json()["id"]
    r2 = client.post(f"{URL}{sid}/registrar_seguimiento/", {
        "informe": {"avance_pct": 25, "observaciones": "ok"},
    }, format="json")
    assert r2.status_code == 200, r2.content
    assert len(r2.json()["informes"]) == 1


def test_registrar_seguimiento_emite_documento_creado(client, crear_contrato_factory):
    from proc_outbox.models import Outbox
    c = crear_contrato_factory()
    r1 = client.post(URL, {
        "contrato": str(c.id), "supervisor_id": str(uuid.uuid4()),
    }, format="json")
    sid = r1.json()["id"]
    before = Outbox.objects.filter(
        event_type="contratacion.documento.creado.v1",
        payload__tipo="INFORME_SUPERVISION").count()
    client.post(f"{URL}{sid}/registrar_seguimiento/", {
        "informe": {"avance_pct": 50},
    }, format="json")
    after = Outbox.objects.filter(
        event_type="contratacion.documento.creado.v1",
        payload__tipo="INFORME_SUPERVISION").count()
    assert after == before + 1


def test_registrar_seguimiento_informe_vacio_400(client, crear_contrato_factory):
    c = crear_contrato_factory()
    r1 = client.post(URL, {
        "contrato": str(c.id), "supervisor_id": str(uuid.uuid4()),
    }, format="json")
    sid = r1.json()["id"]
    r2 = client.post(f"{URL}{sid}/registrar_seguimiento/", {"informe": {}},
                      format="json")
    assert r2.status_code == 400
