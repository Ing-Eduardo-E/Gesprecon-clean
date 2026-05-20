"""Tests de Notas a los Estados Financieros (F3.5.d)."""

from __future__ import annotations

import uuid

import pytest

from cont_core.models import NotaEstadosFinancieros, TipoEstadoFinanciero

pytestmark = pytest.mark.django_db


def test_crear_nota_basica(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/notas/",
        {
            "numero": 1,
            "titulo": "Nota 1 — Bases de preparación",
            "contenido": "Texto",
            "tipo": "GENERAL",
            "tipo_estado_financiero": TipoEstadoFinanciero.SITUACION_FINANCIERA,
            "vigencia": 2025,
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
    assert resp.json()["numero"] == 1


def test_nota_unica_por_tenant_vigencia_numero(contab_client, tenant_id):
    NotaEstadosFinancieros.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        numero=2, titulo="X", contenido="y", vigencia=2025,
    )
    resp = contab_client.post(
        "/api/contabilidad/notas/",
        {"numero": 2, "titulo": "Dup", "contenido": "z", "vigencia": 2025},
        format="json",
    )
    assert resp.status_code in (400, 409)


def test_nota_arbol_jerarquico(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    raiz = NotaEstadosFinancieros.objects.create(
        tenant_id=tid, numero=1, titulo="Raíz", contenido="r", vigencia=2025,
    )
    NotaEstadosFinancieros.objects.create(
        tenant_id=tid, numero=2, titulo="Hija 1", contenido="h1",
        vigencia=2025, padre=raiz,
    )
    NotaEstadosFinancieros.objects.create(
        tenant_id=tid, numero=3, titulo="Hija 2", contenido="h2",
        vigencia=2025, padre=raiz,
    )
    resp = contab_client.get("/api/contabilidad/notas/arbol/?vigencia=2025")
    assert resp.status_code == 200, resp.content
    arbol = resp.json()
    assert len(arbol) == 1
    assert arbol[0]["titulo"] == "Raíz"
    assert len(arbol[0]["hijas"]) == 2


def test_nota_padre_otra_vigencia_rechazada(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    raiz = NotaEstadosFinancieros.objects.create(
        tenant_id=tid, numero=1, titulo="2024", contenido="x", vigencia=2024,
    )
    resp = contab_client.post(
        "/api/contabilidad/notas/",
        {
            "numero": 2, "titulo": "Hija", "contenido": "h",
            "vigencia": 2025, "padre": str(raiz.id),
        },
        format="json",
    )
    assert resp.status_code == 400


def test_notas_aisladas_por_tenant(contab_client, otro_tenant_client, tenant_id):
    NotaEstadosFinancieros.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        numero=9, titulo="Solo mi tenant", contenido="x", vigencia=2025,
    )
    resp = otro_tenant_client.get("/api/contabilidad/notas/?vigencia=2025")
    assert resp.status_code == 200
    assert resp.json()["count"] == 0
