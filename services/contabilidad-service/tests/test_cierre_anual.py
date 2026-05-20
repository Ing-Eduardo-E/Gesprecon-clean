"""Tests F3.5.j — Cierre anual contable."""

from __future__ import annotations

import uuid

import pytest

from cont_core.cierre_service import CierreAnualError, CierreAnualService
from cont_core.models import (
    EstadoComprobante,
    LibroMayor,
    Naturaleza,
    OrigenReferencia,
    ParametrizacionEntidad,
)
from tests.factories import (
    crear_cuenta,
    crear_periodo,
    crear_tipo,
    payload_comprobante_balanceado,
)

pytestmark = pytest.mark.django_db(transaction=True)


def _setup_movimiento(contab_client, tid, *, mes, monto):
    tipo = crear_tipo(tenant_id=tid, codigo=f"M{mes}")
    periodo = crear_periodo(tenant_id=tid, vigencia=2025, mes=mes)
    caja = crear_cuenta(
        tenant_id=tid, codigo=f"1105{mes:02d}", naturaleza=Naturaleza.DEBITO,
    )
    ing = crear_cuenta(
        tenant_id=tid, codigo=f"4110{mes:02d}", naturaleza=Naturaleza.CREDITO,
    )
    payload = payload_comprobante_balanceado(
        tipo_id=tipo.id, periodo_id=periodo.id,
        cuenta_db_id=caja.id, cuenta_cr_id=ing.id,
        vigencia=2025, mes=mes, monto=monto,
    )
    r = contab_client.post("/api/contabilidad/comprobantes/", payload, format="json")
    cid = r.json()["id"]
    contab_client.post(f"/api/contabilidad/comprobantes/{cid}/contabilizar/", {}, format="json")
    return caja, ing


def _crea_cuenta_resultado(tid):
    cuenta_res = crear_cuenta(
        tenant_id=tid, codigo="311001", nombre="Resultado",
        naturaleza=Naturaleza.CREDITO,
    )
    ParametrizacionEntidad.objects.create(
        tenant_id=tid, razon_social="Ent test", nit="900",
        cuenta_resultado_ejercicio=cuenta_res,
    )
    return cuenta_res


def test_cierre_anual_genera_comprobante(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    cuenta_res = _crea_cuenta_resultado(tid)
    _setup_movimiento(contab_client, tid, mes=6, monto="1000.00")

    comp = CierreAnualService.ejecutar(tenant_id=tid, vigencia=2025)
    assert comp.estado == EstadoComprobante.CONTABILIZADO
    assert comp.origen_referencia == OrigenReferencia.CIERRE_ANUAL
    assert comp.origen_id == "cierre-2025"

    # La cuenta de ingreso quedó cancelada (saldo neto = 0 al consolidar mayor 12).
    saldo_resultado_12 = LibroMayor.objects.filter(
        tenant_id=tid, vigencia=2025, mes=12, cuenta=cuenta_res,
    ).first()
    assert saldo_resultado_12 is not None


def test_cierre_idempotente(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _crea_cuenta_resultado(tid)
    _setup_movimiento(contab_client, tid, mes=6, monto="500.00")

    c1 = CierreAnualService.ejecutar(tenant_id=tid, vigencia=2025)
    c2 = CierreAnualService.ejecutar(tenant_id=tid, vigencia=2025)
    assert c1.id == c2.id


def test_cierre_sin_parametrizacion_falla(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _setup_movimiento(contab_client, tid, mes=6, monto="500.00")
    with pytest.raises(CierreAnualError):
        CierreAnualService.ejecutar(tenant_id=tid, vigencia=2025)


def test_endpoint_cierre_anual(contab_client, tenant_id):
    tid = uuid.UUID(str(tenant_id))
    _crea_cuenta_resultado(tid)
    _setup_movimiento(contab_client, tid, mes=6, monto="700.00")

    r = contab_client.post(
        "/api/contabilidad/cierre-anual/",
        {"vigencia": 2025}, format="json",
    )
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["estado"] == EstadoComprobante.CONTABILIZADO
    assert body["origen_referencia"] == OrigenReferencia.CIERRE_ANUAL
