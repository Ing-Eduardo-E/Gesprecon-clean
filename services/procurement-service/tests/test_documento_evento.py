"""Tests del evento contratacion.documento.creado.v1."""

from __future__ import annotations

import base64
import hashlib

import pytest

pytestmark = pytest.mark.django_db


EVENT_TYPE = "contratacion.documento.creado.v1"


def _payloads_evento(event_type=EVENT_TYPE):
    from proc_outbox.models import Outbox
    return [
        o.payload for o in Outbox.objects.filter(event_type=event_type).order_by("id")
    ]


def _ultimo_payload():
    from proc_outbox.models import Outbox
    o = Outbox.objects.filter(event_type=EVENT_TYPE).order_by("-id").first()
    assert o is not None, "No se emitió el evento documento.creado.v1"
    return o.payload


def test_registrar_documento_emite_evento(client, crear_contrato_factory, tenant_id):
    c = crear_contrato_factory()
    contenido = b"contenido binario X"
    res = client.post(
        f"/api/contratacion/contratos/{c.id}/registrar_documento/",
        {
            "tipo_documento": "ACTA_INICIO",
            "contenido_base64": base64.b64encode(contenido).decode(),
        },
        format="json",
    )
    assert res.status_code == 201, res.content
    payload = _ultimo_payload()
    assert payload["tipo"] == "ACTA_INICIO"
    assert payload["contrato_id"] == str(c.id)
    assert payload["version"] == 1
    assert payload["sha256"] == hashlib.sha256(contenido).hexdigest()
    assert payload["tenant_id"] == tenant_id
    assert "documento_id" in payload


def test_generar_documento_emite_evento_con_sha256(
    client, crear_contrato_factory, tenant_id,
):
    c = crear_contrato_factory()
    res = client.post(
        f"/api/contratacion/contratos/{c.id}/generar_documento/",
        {
            "tipo_documento": "ACTA",
            "template_source": "Cuerpo {{ x }}",
            "contexto": {"x": "uno"},
            "formato": "PDF",
        },
        format="json",
    )
    assert res.status_code == 201, res.content
    payload = _ultimo_payload()
    assert payload["tipo"] == "ACTA"
    assert payload["version"] == 1
    assert len(payload["sha256"]) == 64
    assert payload["tenant_id"] == tenant_id


def test_versionado_se_refleja_en_eventos(client, crear_contrato_factory):
    c = crear_contrato_factory()
    for i in range(3):
        client.post(
            f"/api/contratacion/contratos/{c.id}/registrar_documento/",
            {
                "tipo_documento": "ACTA",
                "contenido_base64": base64.b64encode(f"v{i}".encode()).decode(),
            },
            format="json",
        )
    payloads = [
        p for p in _payloads_evento() if p.get("contrato_id") == str(c.id)
    ]
    versiones = sorted(p["version"] for p in payloads)
    assert versiones == [1, 2, 3]


def test_evento_tiene_tenant_id_siempre(
    client, crear_contrato_factory, tenant_id,
):
    c = crear_contrato_factory()
    client.post(
        f"/api/contratacion/contratos/{c.id}/registrar_documento/",
        {
            "tipo_documento": "ANEXO",
            "contenido_base64": base64.b64encode(b"x").decode(),
        },
        format="json",
    )
    for p in _payloads_evento():
        assert p.get("tenant_id") == tenant_id
