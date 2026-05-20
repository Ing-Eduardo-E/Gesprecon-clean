"""Tests Taxonomía SUI (F3.5.i)."""

from __future__ import annotations

import uuid

import pytest

from cont_core.models import TaxonomiaSUI, TipoValorSUI

pytestmark = pytest.mark.django_db


def test_crear_taxonomia(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/taxonomia-sui/",
        {
            "codigo_sui": "FC01-001",
            "descripcion": "Activo total",
            "tipo_valor": TipoValorSUI.MONTO,
            "formulario": "FC01",
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content


def test_codigo_sui_unico_por_tenant(contab_client, tenant_id):
    TaxonomiaSUI.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        codigo_sui="X-1", descripcion="X", tipo_valor=TipoValorSUI.MONTO,
    )
    resp = contab_client.post(
        "/api/contabilidad/taxonomia-sui/",
        {"codigo_sui": "X-1", "descripcion": "dup", "tipo_valor": TipoValorSUI.MONTO},
        format="json",
    )
    assert resp.status_code in (400, 409)


def test_filtrar_taxonomia_por_formulario(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="A", descripcion="a",
        tipo_valor=TipoValorSUI.MONTO, formulario="FC01",
    )
    TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="B", descripcion="b",
        tipo_valor=TipoValorSUI.MONTO, formulario="FC03",
    )
    resp = contab_client.get("/api/contabilidad/taxonomia-sui/")
    assert resp.json()["count"] == 2
