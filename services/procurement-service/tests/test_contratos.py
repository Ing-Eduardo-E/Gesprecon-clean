"""Contratos — Fase C."""

from __future__ import annotations

import uuid
from datetime import date

import pytest

pytestmark = pytest.mark.django_db


URL = "/api/contratacion/contratos/"


def test_crear_contrato_desde_rp(client, crear_proceso_factory):
    p = crear_proceso_factory()
    res = client.post(f"{URL}crear_desde_rp/", {
        "proceso_id": str(p.id),
        "rp_id": str(uuid.uuid4()),
        "contratista_id": str(uuid.uuid4()),
        "supervisor_id": str(uuid.uuid4()),
        "valor": "500000.00",
        "fecha_inicio": "2026-01-01",
        "fecha_fin": "2026-12-31",
    }, format="json")
    assert res.status_code == 201, res.content
    body = res.json()
    assert body["estado"] == "PERFECCIONADO"
    assert body["valor"] == "500000.00"


def test_crear_contrato_desde_rp_proceso_anulado_400(client, crear_proceso_factory):
    p = crear_proceso_factory(estado="ANULADO")
    res = client.post(f"{URL}crear_desde_rp/", {
        "proceso_id": str(p.id),
        "rp_id": str(uuid.uuid4()),
        "contratista_id": str(uuid.uuid4()),
        "supervisor_id": str(uuid.uuid4()),
        "valor": "1.00",
        "fecha_inicio": "2026-01-01",
        "fecha_fin": "2026-06-01",
    }, format="json")
    assert res.status_code == 400


def test_contrato_crea_evento_outbox(client, crear_proceso_factory):
    from proc_outbox.models import Outbox
    p = crear_proceso_factory()
    before = Outbox.objects.filter(event_type="contratacion.contrato.creado.v1").count()
    client.post(f"{URL}crear_desde_rp/", {
        "proceso_id": str(p.id),
        "rp_id": str(uuid.uuid4()),
        "contratista_id": str(uuid.uuid4()),
        "supervisor_id": str(uuid.uuid4()),
        "valor": "100.00",
        "fecha_inicio": "2026-01-01",
        "fecha_fin": "2026-06-01",
    }, format="json")
    after = Outbox.objects.filter(event_type="contratacion.contrato.creado.v1").count()
    assert after == before + 1


def test_listar_contratos(client, crear_contrato_factory):
    crear_contrato_factory()
    crear_contrato_factory()
    res = client.get(URL)
    assert res.status_code == 200
    assert res.json()["count"] >= 2


def test_retrieve_contrato(client, crear_contrato_factory):
    c = crear_contrato_factory()
    res = client.get(f"{URL}{c.id}/")
    assert res.status_code == 200
    assert res.json()["id"] == str(c.id)


def test_filtrar_contratos_por_estado(client, crear_contrato_factory):
    crear_contrato_factory()
    crear_contrato_factory(estado="LIQUIDADO")
    res = client.get(f"{URL}?estado=LIQUIDADO")
    assert res.status_code == 200
    for c in res.json()["results"]:
        assert c["estado"] == "LIQUIDADO"


def test_flujo_estados_contrato(client, crear_contrato_factory):
    """BORRADOR/PERFECCIONADO → EN_EJECUCION → SUSPENDIDO → TERMINADO → LIQUIDADO."""
    from contratos.models import Contrato, EstadoContrato
    c = crear_contrato_factory()
    secuencia = ["EN_EJECUCION", "SUSPENDIDO", "EN_EJECUCION", "TERMINADO", "LIQUIDADO"]
    for nuevo in secuencia:
        c.estado = nuevo
        c.save(update_fields=["estado"])
        c.refresh_from_db()
        assert c.estado == nuevo
    assert c.estado == EstadoContrato.LIQUIDADO
