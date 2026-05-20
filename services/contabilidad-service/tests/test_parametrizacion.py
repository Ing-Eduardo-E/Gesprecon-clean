"""Tests de Parametrización de la entidad (F3.5.d)."""

from __future__ import annotations

import uuid

import pytest

from cont_core.eeff_service import ParametrizacionEntidadService
from cont_core.models import MarcoNormativo, ParametrizacionEntidad

pytestmark = pytest.mark.django_db


def test_crear_parametrizacion(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/parametrizacion-eeff/",
        {
            "razon_social": "Entidad Demo",
            "nit": "900123456",
            "codigo_entidad_cgn": "111001",
            "marco_normativo": MarcoNormativo.GOBIERNO,
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
    assert resp.json()["marco_normativo"] == MarcoNormativo.GOBIERNO


def test_parametrizacion_unica_por_tenant(contab_client, tenant_id):
    ParametrizacionEntidad.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        razon_social="X", nit="1",
    )
    resp = contab_client.post(
        "/api/contabilidad/parametrizacion-eeff/",
        {"razon_social": "Y", "nit": "2"},
        format="json",
    )
    assert resp.status_code in (400, 409)


def test_marco_eice(contab_client, tenant_id):
    ParametrizacionEntidad.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        razon_social="Empresa Industrial",
        nit="800111222",
        marco_normativo=MarcoNormativo.EICE,
    )
    marco = ParametrizacionEntidadService.marco_normativo(uuid.UUID(str(tenant_id)))
    assert marco == MarcoNormativo.EICE


def test_marco_default_es_gobierno(tenant_id):
    marco = ParametrizacionEntidadService.marco_normativo(uuid.UUID(str(tenant_id)))
    assert marco == MarcoNormativo.GOBIERNO
