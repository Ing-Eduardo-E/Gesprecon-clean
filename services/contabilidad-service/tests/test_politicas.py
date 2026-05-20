"""Tests de Políticas Contables (F3.5.d)."""

from __future__ import annotations

import datetime as dt
import uuid

import pytest

from cont_core.models import PoliticaContable
from tests.factories import crear_cuenta

pytestmark = pytest.mark.django_db


def test_crear_politica_basica(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/politicas/",
        {
            "codigo": "POL-001",
            "titulo": "Reconocimiento de ingresos",
            "contenido": "Se reconocen al devengo según NICSP 9.",
            "referencia_normativa": "NICSP 9",
            "vigente_desde": "2025-01-01",
            "activa": True,
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
    assert resp.json()["codigo"] == "POL-001"


def test_politica_codigo_unico_por_tenant(contab_client, tenant_id):
    PoliticaContable.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        codigo="POL-001", titulo="x", contenido="y",
        vigente_desde=dt.date(2025, 1, 1),
    )
    resp = contab_client.post(
        "/api/contabilidad/politicas/",
        {
            "codigo": "POL-001", "titulo": "Dup", "contenido": "z",
            "vigente_desde": "2025-01-01",
        },
        format="json",
    )
    assert resp.status_code in (400, 409)


def test_politica_relaciona_cuentas(contab_client, tenant_id):
    cuenta = crear_cuenta(tenant_id=tenant_id, codigo="413505", nombre="Servicios")
    resp = contab_client.post(
        "/api/contabilidad/politicas/",
        {
            "codigo": "POL-002",
            "titulo": "Ingresos por servicios",
            "contenido": "Detalle...",
            "vigente_desde": "2025-01-01",
            "cuentas_afectadas": [str(cuenta.id)],
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
    assert str(cuenta.id) in resp.json()["cuentas_afectadas"]


def test_politica_rechaza_cuenta_otro_tenant(contab_client):
    cuenta_ajena = crear_cuenta(tenant_id=uuid.uuid4(), codigo="411005")
    resp = contab_client.post(
        "/api/contabilidad/politicas/",
        {
            "codigo": "POL-003", "titulo": "x", "contenido": "y",
            "vigente_desde": "2025-01-01",
            "cuentas_afectadas": [str(cuenta_ajena.id)],
        },
        format="json",
    )
    assert resp.status_code in (400, 404)
