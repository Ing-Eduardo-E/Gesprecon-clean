"""Tests Mapeo Taxonomía SUI ↔ PUC (F3.5.i)."""

from __future__ import annotations

import uuid
from decimal import Decimal

import pytest

from cont_core.models import (
    MapeoTaxonomiaSUI,
    ReglaMapeoPUC,
    TaxonomiaSUI,
    TipoValorSUI,
)
from tests.factories import crear_cuenta

pytestmark = pytest.mark.django_db


@pytest.fixture
def base(tenant_id):
    tid = uuid.UUID(str(tenant_id))
    tax = TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="FC01-100", descripcion="Activo",
        tipo_valor=TipoValorSUI.MONTO, formulario="FC01",
    )
    cuenta = crear_cuenta(tenant_id=tid, codigo="110505", nombre="Caja")
    return {"tid": tid, "tax": tax, "cuenta": cuenta}


def test_crear_mapeo(contab_client, base):
    resp = contab_client.post(
        "/api/contabilidad/mapeo-sui/",
        {
            "codigo_sui": str(base["tax"].id),
            "cuenta_puc": str(base["cuenta"].id),
            "factor": "1.0000",
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content


def test_mapeo_unico_codigo_cuenta(contab_client, base):
    MapeoTaxonomiaSUI.objects.create(
        tenant_id=base["tid"], codigo_sui=base["tax"], cuenta_puc=base["cuenta"],
    )
    resp = contab_client.post(
        "/api/contabilidad/mapeo-sui/",
        {
            "codigo_sui": str(base["tax"].id),
            "cuenta_puc": str(base["cuenta"].id),
        },
        format="json",
    )
    assert resp.status_code in (400, 409)


def test_mapeo_rechaza_taxonomia_otro_tenant(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    tax_ajeno = TaxonomiaSUI.objects.create(
        tenant_id=uuid.uuid4(),
        codigo_sui="X", descripcion="x", tipo_valor=TipoValorSUI.MONTO,
    )
    cuenta = crear_cuenta(tenant_id=tid, codigo="110505")
    resp = contab_client.post(
        "/api/contabilidad/mapeo-sui/",
        {"codigo_sui": str(tax_ajeno.id), "cuenta_puc": str(cuenta.id)},
        format="json",
    )
    assert resp.status_code in (400, 404)


def test_regla_mapeo_crud(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/reglas-mapeo/",
        {
            "codigo": "R-CC-1",
            "descripcion": "Filtrar por centro de costo",
            "expresion": {"centro_costo": str(uuid.uuid4())},
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
