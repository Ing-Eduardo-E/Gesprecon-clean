"""Tests de la configuración contable (singleton por tenant)."""

from __future__ import annotations

import pytest

from cont_core.models import ConfiguracionContable
from tests.factories import crear_cuenta

pytestmark = pytest.mark.django_db


def test_crear_configuracion_minima(contab_client, tenant_id):
    cuenta_caja = crear_cuenta(tenant_id=tenant_id, codigo="1105", nombre="Caja")
    resp = contab_client.post(
        "/api/contabilidad/configuracion/",
        {"cuenta_caja": str(cuenta_caja.id)},
        format="json",
    )
    assert resp.status_code == 201, resp.content


def test_configuracion_unica_por_tenant(contab_client, tenant_id):
    ConfiguracionContable.objects.create(tenant_id=tenant_id)
    resp = contab_client.post("/api/contabilidad/configuracion/", {}, format="json")
    assert resp.status_code in (400, 409)


def test_no_acepta_cuenta_de_otro_tenant(contab_client, tenant_id):
    import uuid
    cuenta_ajena = crear_cuenta(tenant_id=uuid.uuid4(), codigo="1105")
    resp = contab_client.post(
        "/api/contabilidad/configuracion/",
        {"cuenta_caja": str(cuenta_ajena.id)},
        format="json",
    )
    # 400 por validación cross-tenant o 404 porque queryset filtra por tenant.
    assert resp.status_code in (400, 404)
