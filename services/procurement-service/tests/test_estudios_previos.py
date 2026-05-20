"""Estudios previos — Fase C."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db


URL = "/api/contratacion/estudios-previos/"


def test_crear_estudio_previo_v1(client, crear_proceso_factory, secciones_validas):
    p = crear_proceso_factory()
    res = client.post(URL, {
        "proceso": str(p.id),
        "secciones": secciones_validas,
    }, format="json")
    assert res.status_code == 201, res.content
    body = res.json()
    assert body["version"] == 1
    assert len(body["sha256"]) == 64


def test_crear_estudio_secciones_insuficientes_400(client, crear_proceso_factory):
    p = crear_proceso_factory()
    res = client.post(URL, {
        "proceso": str(p.id),
        "secciones": {"objeto": "x", "valor_estimado": "y"},
    }, format="json")
    assert res.status_code == 400


def test_crear_estudio_seccion_no_canonica_400(client, crear_proceso_factory,
                                                  secciones_validas):
    p = crear_proceso_factory()
    bad = dict(secciones_validas)
    bad["seccion_inventada"] = "x"
    res = client.post(URL, {"proceso": str(p.id), "secciones": bad}, format="json")
    assert res.status_code == 400


def test_actualizar_estudio_crea_v2(client, crear_proceso_factory, secciones_validas):
    p = crear_proceso_factory()
    r1 = client.post(URL, {"proceso": str(p.id), "secciones": secciones_validas},
                      format="json")
    estudio_id = r1.json()["id"]
    nuevas = dict(secciones_validas)
    nuevas["objeto"] = "Objeto modificado"
    r2 = client.post(f"{URL}{estudio_id}/actualizar/", {"secciones": nuevas},
                      format="json")
    assert r2.status_code == 201, r2.content
    assert r2.json()["version"] == 2
    assert r2.json()["sha256"] != r1.json()["sha256"]


def test_estudio_emite_evento_documento_creado(client, crear_proceso_factory,
                                                  secciones_validas):
    from proc_outbox.models import Outbox
    p = crear_proceso_factory()
    before = Outbox.objects.filter(event_type="contratacion.documento.creado.v1").count()
    client.post(URL, {"proceso": str(p.id), "secciones": secciones_validas},
                 format="json")
    after = Outbox.objects.filter(event_type="contratacion.documento.creado.v1").count()
    assert after == before + 1
