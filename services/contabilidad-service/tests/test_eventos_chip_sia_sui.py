"""Tests F3.5.k — Eventos CHIP/SIA/SUI."""

from __future__ import annotations

import uuid

import pytest

from cont_core.events import (
    EVENT_CHIP_CAMBIOS_GENERADO,
    EVENT_SIA_F01_GENERADO,
    EVENT_SIA_F03_GENERADO,
    EVENT_SIA_F06A_GENERADO,
    EVENT_SUI_FC01_GENERADO,
    EVENT_SUI_FC03_GENERADO,
    EVENT_SUI_FC04_GENERADO,
    EVENT_SUI_FC09_GENERADO,
    EVENT_SUI_FC15_GENERADO,
)
from cont_core.models import (
    MapeoTaxonomiaSUI,
    Naturaleza,
    TaxonomiaSUI,
    TipoReporteCGN,
    TipoValorSUI,
)
from cont_outbox.models import Outbox
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


def _evs(event_type, tid):
    return Outbox.objects.filter(event_type=event_type, payload__tenant_id=str(tid))


# ---------------------------------------------------------------- CHIP


def test_chip_cambios_emite_evento_al_generar(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    resp = contab_client.post(
        "/api/contabilidad/reportes-generados/",
        {"tipo_reporte": TipoReporteCGN.CAMBIOS, "vigencia": 2025},
        format="json",
    )
    rid = resp.json()["id"]
    contab_client.post(f"/api/contabilidad/reportes-generados/{rid}/generar/")
    evs = _evs(EVENT_CHIP_CAMBIOS_GENERADO, tid)
    assert evs.count() == 1
    ev = evs.first()
    assert ev.payload["tipo_reporte"] == TipoReporteCGN.CAMBIOS
    assert ev.payload["vigencia"] == 2025
    # ReporteGenerado expone hash_contenido (no hash_sha256).
    assert "hash_contenido" in ev.payload


# ---------------------------------------------------------------- SIA / SUI helpers


@pytest.fixture
def movs_5_clases(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    tipo = crear_tipo(tenant_id=tid, codigo="CC")
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=6)
    activo = crear_cuenta(tenant_id=tid, codigo="110505", nombre="Caja", naturaleza=Naturaleza.DEBITO)
    pasivo = crear_cuenta(tenant_id=tid, codigo="240101", nombre="Por pagar", naturaleza=Naturaleza.CREDITO)
    ingreso = crear_cuenta(tenant_id=tid, codigo="411001", nombre="Ingreso", naturaleza=Naturaleza.CREDITO)
    gasto = crear_cuenta(tenant_id=tid, codigo="510101", nombre="Gasto", naturaleza=Naturaleza.DEBITO)

    p = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=activo.id, cuenta_cr_id=ingreso.id,
        vigencia=2025, mes=6, monto="1000.00",
    )
    cid = contab_client.post("/api/contabilidad/comprobantes/", p, format="json").json()["id"]
    contab_client.post(f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json")

    p2 = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=gasto.id, cuenta_cr_id=pasivo.id,
        vigencia=2025, mes=6, monto="400.00",
    )
    cid2 = contab_client.post("/api/contabilidad/comprobantes/", p2, format="json").json()["id"]
    contab_client.post(f"/api/contabilidad/comprobantes/{cid2}/contabilizar/", {}, format="json")
    return {"tid": tid, "caja": activo, "ingreso": ingreso}


# ---------------------------------------------------------------- SIA


def test_sia_f01_emite_evento(contab_client, movs_5_clases):
    tid = movs_5_clases["tid"]
    resp = contab_client.get("/api/contabilidad/sia/f01/?vigencia=2025&mes=6")
    assert resp.status_code == 200
    evs = _evs(EVENT_SIA_F01_GENERADO, tid)
    assert evs.count() == 1
    assert evs.first().payload["vigencia"] == 2025
    assert len(evs.first().payload["hash_sha256"]) == 64


def test_sia_f03_emite_evento(contab_client, movs_5_clases):
    contab_client.get("/api/contabilidad/sia/f03/?vigencia=2025&mes=6")
    assert _evs(EVENT_SIA_F03_GENERADO, movs_5_clases["tid"]).count() == 1


def test_sia_f06a_emite_evento(contab_client, movs_5_clases):
    contab_client.get("/api/contabilidad/sia/f06a/?vigencia=2025&mes=6")
    assert _evs(EVENT_SIA_F06A_GENERADO, movs_5_clases["tid"]).count() == 1


def test_sia_f01_dedupe_por_hash(contab_client, movs_5_clases):
    """Dos llamadas idénticas no duplican evento (mismo hash en dedupe_key)."""
    contab_client.get("/api/contabilidad/sia/f01/?vigencia=2025&mes=6")
    contab_client.get("/api/contabilidad/sia/f01/?vigencia=2025&mes=6")
    assert _evs(EVENT_SIA_F01_GENERADO, movs_5_clases["tid"]).count() == 1


# ---------------------------------------------------------------- SUI


@pytest.fixture
def setup_sui(movs_5_clases):
    tid = movs_5_clases["tid"]
    tax_activo = TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="FC01-100",
        descripcion="Activo", tipo_valor=TipoValorSUI.MONTO, formulario="FC01",
    )
    MapeoTaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui=tax_activo, cuenta_puc=movs_5_clases["caja"],
    )
    TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="FC03-100",
        descripcion="Patrimonio", tipo_valor=TipoValorSUI.MONTO, formulario="FC03",
    )
    tax_ing = TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="FC04-100",
        descripcion="Ingresos", tipo_valor=TipoValorSUI.MONTO, formulario="FC04",
    )
    MapeoTaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui=tax_ing, cuenta_puc=movs_5_clases["ingreso"],
        signo_invertido=True,
    )
    TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="FC09-001",
        descripcion="Texto", tipo_valor=TipoValorSUI.TEXTO, formulario="FC09",
    )
    TaxonomiaSUI.objects.create(
        tenant_id=tid, codigo_sui="FC15-001",
        descripcion="Cant", tipo_valor=TipoValorSUI.CANTIDAD, formulario="FC15",
    )
    return tid


@pytest.mark.parametrize("ruta,event_type", [
    ("fc01", EVENT_SUI_FC01_GENERADO),
    ("fc03", EVENT_SUI_FC03_GENERADO),
    ("fc04", EVENT_SUI_FC04_GENERADO),
    ("fc09", EVENT_SUI_FC09_GENERADO),
    ("fc15", EVENT_SUI_FC15_GENERADO),
])
def test_sui_formulario_emite_evento(contab_client, setup_sui, ruta, event_type):
    tid = setup_sui
    resp = contab_client.get(f"/api/contabilidad/sui/{ruta}/?vigencia=2025&mes=6")
    assert resp.status_code == 200, resp.content
    evs = _evs(event_type, tid)
    assert evs.count() == 1
    assert len(evs.first().payload["hash_sha256"]) == 64
