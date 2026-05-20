"""Documentos contractuales (generar/registrar) — Fase C."""

from __future__ import annotations

import base64

import pytest

pytestmark = pytest.mark.django_db


def _contrato_url(c, suffix):
    return f"/api/contratacion/contratos/{c.id}/{suffix}/"


def test_generar_documento_pdf(client, crear_contrato_factory):
    c = crear_contrato_factory()
    res = client.post(_contrato_url(c, "generar_documento"), {
        "tipo_documento": "ACTA_INICIO",
        "template_source": "Acta de {{ objeto }} firmada.",
        "contexto": {"objeto": "Inicio"},
        "formato": "PDF",
    }, format="json")
    assert res.status_code == 201, res.content
    assert res.json()["version"] == 1
    assert len(res.json()["sha256"]) == 64


def test_generar_documento_formato_invalido_400(client, crear_contrato_factory):
    c = crear_contrato_factory()
    res = client.post(_contrato_url(c, "generar_documento"), {
        "tipo_documento": "X", "template_source": "{{x}}",
        "contexto": {"x": "y"}, "formato": "TXT",
    }, format="json")
    assert res.status_code == 400


def test_registrar_documento_base64_valido(client, crear_contrato_factory):
    c = crear_contrato_factory()
    contenido = base64.b64encode(b"hola mundo").decode()
    res = client.post(_contrato_url(c, "registrar_documento"), {
        "tipo_documento": "ANEXO_TECNICO",
        "contenido_base64": contenido,
        "archivo_url": "",
        "metadata": {},
    }, format="json")
    assert res.status_code == 201
    # SHA-256 de "hola mundo"
    import hashlib
    assert res.json()["sha256"] == hashlib.sha256(b"hola mundo").hexdigest()


def test_registrar_documento_base64_invalido_400(client, crear_contrato_factory):
    c = crear_contrato_factory()
    res = client.post(_contrato_url(c, "registrar_documento"), {
        "tipo_documento": "X",
        "contenido_base64": "!!!no-base64!!!",
    }, format="json")
    assert res.status_code == 400


def test_versionado_automatico_por_tipo(client, crear_contrato_factory):
    c = crear_contrato_factory()
    contenido = base64.b64encode(b"v1").decode()
    r1 = client.post(_contrato_url(c, "registrar_documento"), {
        "tipo_documento": "ACTA", "contenido_base64": contenido,
    }, format="json")
    contenido2 = base64.b64encode(b"v2").decode()
    r2 = client.post(_contrato_url(c, "registrar_documento"), {
        "tipo_documento": "ACTA", "contenido_base64": contenido2,
    }, format="json")
    assert r1.json()["version"] == 1
    assert r2.json()["version"] == 2


def test_listar_documentos_contrato(client, crear_contrato_factory):
    c = crear_contrato_factory()
    contenido = base64.b64encode(b"x").decode()
    client.post(_contrato_url(c, "registrar_documento"), {
        "tipo_documento": "ACTA", "contenido_base64": contenido,
    }, format="json")
    res = client.get(_contrato_url(c, "documentos"))
    assert res.status_code == 200
    assert len(res.json()) >= 1
