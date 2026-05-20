"""Procesos de contratación — Fase C."""

from __future__ import annotations

import uuid

import pytest

pytestmark = pytest.mark.django_db


URL = "/api/contratacion/procesos/"


def test_crear_proceso_201(client):
    res = client.post(URL, {
        "objeto": "Obra civil",
        "modalidad": "LICITACION_PUBLICA",
        "valor_estimado": "500000.00",
    }, format="json")
    assert res.status_code == 201, res.content
    body = res.json()
    assert body["estado"] == "BORRADOR"
    assert body["modalidad"] == "LICITACION_PUBLICA"


def test_crear_proceso_modalidad_invalida_400(client):
    res = client.post(URL, {
        "objeto": "x", "modalidad": "INVALIDA", "valor_estimado": "1.00",
    }, format="json")
    assert res.status_code == 400


def test_listar_procesos_filtrado_por_tenant(client, crear_proceso_factory):
    crear_proceso_factory()
    crear_proceso_factory()
    res = client.get(URL)
    assert res.status_code == 200
    assert res.json()["count"] >= 2


def test_publicar_proceso(client, crear_proceso_factory):
    p = crear_proceso_factory()
    res = client.post(f"{URL}{p.id}/publicar/")
    assert res.status_code == 200, res.content
    assert res.json()["estado"] == "PUBLICADO"


def test_publicar_proceso_desde_publicado_400(client, crear_proceso_factory):
    p = crear_proceso_factory(estado="PUBLICADO")
    res = client.post(f"{URL}{p.id}/publicar/")
    assert res.status_code == 400


def test_anular_proceso(client, crear_proceso_factory):
    p = crear_proceso_factory()
    res = client.post(f"{URL}{p.id}/anular/", {"motivo": "test"}, format="json")
    assert res.status_code == 200
    assert res.json()["estado"] == "ANULADO"


def test_anular_proceso_con_contrato_activo_400(client, crear_contrato_factory):
    c = crear_contrato_factory()
    res = client.post(f"{URL}{c.proceso_id}/anular/", {}, format="json")
    assert res.status_code == 400


def test_clonar_proceso(client, crear_proceso_factory):
    p = crear_proceso_factory()
    res = client.post(f"{URL}{p.id}/clonar/")
    assert res.status_code == 201
    body = res.json()
    assert body["id"] != str(p.id)
    assert body["objeto"].startswith("(Copia)")


def test_validar_cdp_sin_cdp_400(client, crear_proceso_factory):
    p = crear_proceso_factory()
    res = client.post(f"{URL}{p.id}/validar_cdp/")
    assert res.status_code == 400


def test_validar_cdp_mock_ok(client, crear_proceso_factory, monkeypatch):
    """Inyecta CDP y verifica que el endpoint local responde 200."""
    cdp_id = uuid.uuid4()
    p = crear_proceso_factory(cdp_id=cdp_id)
    # Aunque el endpoint actual no llama al cliente remoto, mockeamos para
    # cubrir la firma esperada por la spec.
    from common import presupuesto_client
    monkeypatch.setattr(
        presupuesto_client, "validar_cdp",
        lambda cdp_id, **_: {"estado": "CERTIFICADO", "valor": "1.00"},
    )
    res = client.post(f"{URL}{p.id}/validar_cdp/")
    assert res.status_code == 200
    assert res.json()["validado"] is True


def test_crear_desde_cdp(client):
    res = client.post(f"{URL}crear_desde_cdp/", {
        "cdp_id": str(uuid.uuid4()),
        "objeto": "Dotación",
        "modalidad": "MINIMA_CUANTIA",
        "valor_estimado": "1000.00",
    }, format="json")
    assert res.status_code == 201
    assert res.json()["cdp_id"] is not None


def test_proceso_creado_emite_outbox(client):
    from proc_outbox.models import Outbox
    before = Outbox.objects.filter(event_type="contratacion.proceso.creado.v1").count()
    client.post(URL, {
        "objeto": "x", "modalidad": "MINIMA_CUANTIA", "valor_estimado": "1.00",
    }, format="json")
    after = Outbox.objects.filter(event_type="contratacion.proceso.creado.v1").count()
    assert after == before + 1
