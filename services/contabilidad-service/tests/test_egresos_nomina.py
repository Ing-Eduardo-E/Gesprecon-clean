"""Tests endpoints de egresos de nómina (F3.5.f)."""

from __future__ import annotations

import datetime as dt
import uuid

import pytest

from cont_core.models import ComprobanteEgresoNomina, FirmanteComprobanteEgreso

pytestmark = pytest.mark.django_db


@pytest.fixture
def egreso_db(tenant_id):
    return ComprobanteEgresoNomina.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        tipo="CONSOLIDADO",
        periodo_nomina_id=uuid.uuid4(),
        fecha_pago=dt.date(2025, 4, 30),
        vigencia=2025, mes=4,
        total_devengado="1000.00",
    )


def test_listar_egresos_filtra_por_tenant(
    contab_client, egreso_db, otro_tenant_client,
):
    resp = contab_client.get("/api/contabilidad/egresos-nomina/")
    assert resp.status_code == 200
    assert resp.json()["count"] == 1

    resp2 = otro_tenant_client.get("/api/contabilidad/egresos-nomina/")
    assert resp2.status_code == 200
    assert resp2.json()["count"] == 0


def test_crear_egreso_manual(contab_client):
    resp = contab_client.post(
        "/api/contabilidad/egresos-nomina/",
        {
            "tipo": "INDIVIDUAL",
            "periodo_nomina_id": str(uuid.uuid4()),
            "fecha_pago": "2025-05-15",
            "total_devengado": "2000.00",
            "total_deducciones": "200.00",
            "total_aportes_patronales": "160.00",
            "total_pagar": "1800.00",
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
    assert resp.json()["tipo"] == "INDIVIDUAL"
    assert resp.json()["vigencia"] == 2025
    assert resp.json()["mes"] == 5


def test_periodo_nomina_unico_por_tenant(contab_client, egreso_db):
    resp = contab_client.post(
        "/api/contabilidad/egresos-nomina/",
        {
            "tipo": "CONSOLIDADO",
            "periodo_nomina_id": str(egreso_db.periodo_nomina_id),
            "fecha_pago": "2025-04-30",
            "total_devengado": "10.00",
        },
        format="json",
    )
    assert resp.status_code in (400, 409)


def test_crear_firmante(contab_client, egreso_db):
    resp = contab_client.post(
        "/api/contabilidad/firmantes-egreso/",
        {
            "comprobante": str(egreso_db.id),
            "nombre": "Carlos Pagador",
            "cargo": "Tesorero",
            "orden_firma": 1,
        },
        format="json",
    )
    assert resp.status_code == 201, resp.content
    assert FirmanteComprobanteEgreso.objects.filter(comprobante=egreso_db).count() == 1


def test_firmantes_filtran_por_egreso(contab_client, egreso_db, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    FirmanteComprobanteEgreso.objects.create(
        tenant_id=tid, comprobante=egreso_db,
        nombre="A", cargo="X", orden_firma=1,
    )
    otro = ComprobanteEgresoNomina.objects.create(
        tenant_id=tid, tipo="CONSOLIDADO",
        periodo_nomina_id=uuid.uuid4(),
        fecha_pago=dt.date(2025, 5, 31),
        vigencia=2025, mes=5,
    )
    FirmanteComprobanteEgreso.objects.create(
        tenant_id=tid, comprobante=otro,
        nombre="B", cargo="Y", orden_firma=1,
    )
    resp = contab_client.get(
        f"/api/contabilidad/firmantes-egreso/?egreso={egreso_db.id}"
    )
    assert resp.status_code == 200
    assert resp.json()["count"] == 1
