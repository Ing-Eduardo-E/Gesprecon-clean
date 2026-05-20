from __future__ import annotations

import datetime as _dt
import uuid
from decimal import Decimal

import pytest

from disponibilidad.services import (
    crear_cdp, crear_gasto, crear_op, crear_pp, crear_rp,
)
from flujo.models import CDP, EstadoCDP, EstadoOP, EstadoPP, EstadoRP, OP, PP, RP
from gastos.models import GastoPresupuestal
from presu_outbox.models import Outbox

pytestmark = pytest.mark.django_db


def _today():
    return _dt.date(2026, 5, 17)


def _setup_gasto(tenant_id, rubro_gasto, valor: str = "10000.00") -> GastoPresupuestal:
    return crear_gasto(
        tenant_id=uuid.UUID(tenant_id),
        user_id=None,
        rubro=rubro_gasto,
        valor_inicial=valor,
        descripcion="",
    )


def test_crear_cdp_ok(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "1000.00")
    cdp = crear_cdp(
        tenant_id=uuid.UUID(tenant_id), user_id=None,
        gasto_id=g.id, valor="500.00", fecha=_today(),
    )
    assert cdp.estado == EstadoCDP.CERTIFICADO
    g.refresh_from_db()
    assert g.valor_comprometido == Decimal("500.00")
    assert g.disponible == Decimal("500.00")


def test_crear_cdp_excede_disponible_falla(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "100.00")
    with pytest.raises(Exception):
        crear_cdp(
            tenant_id=uuid.UUID(tenant_id), user_id=None,
            gasto_id=g.id, valor="200.00", fecha=_today(),
        )


def test_evento_cdp_creado(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "1000.00")
    crear_cdp(tenant_id=uuid.UUID(tenant_id), user_id=None,
              gasto_id=g.id, valor="100.00", fecha=_today())
    assert Outbox.objects.filter(event_type="presupuesto.cdp.creado.v1").count() == 1


def test_crear_rp_ok(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "1000.00")
    cdp = crear_cdp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                     gasto_id=g.id, valor="500.00", fecha=_today())
    rp = crear_rp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   cdp_id=cdp.id, valor="500.00", fecha=_today())
    assert rp.estado == EstadoRP.EXPEDIDO


def test_rp_excede_cdp_falla(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "1000.00")
    cdp = crear_cdp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                     gasto_id=g.id, valor="100.00", fecha=_today())
    with pytest.raises(Exception):
        crear_rp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                  cdp_id=cdp.id, valor="200.00", fecha=_today())


def test_evento_rp_creado(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "1000.00")
    cdp = crear_cdp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                     gasto_id=g.id, valor="100.00", fecha=_today())
    crear_rp(tenant_id=uuid.UUID(tenant_id), user_id=None,
              cdp_id=cdp.id, valor="100.00", fecha=_today())
    assert Outbox.objects.filter(event_type="presupuesto.rp.creado.v1").count() == 1


def test_op_aumenta_valor_obligado(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "1000.00")
    cdp = crear_cdp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                     gasto_id=g.id, valor="500.00", fecha=_today())
    rp = crear_rp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   cdp_id=cdp.id, valor="500.00", fecha=_today())
    op = crear_op(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   rp_id=rp.id, valor="200.00", fecha=_today())
    assert op.estado == EstadoOP.CAUSADA
    g.refresh_from_db()
    assert g.valor_obligado == Decimal("200.00")
    assert g.saldo_por_obligar == Decimal("300.00")


def test_op_excede_rp_falla(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "1000.00")
    cdp = crear_cdp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                     gasto_id=g.id, valor="100.00", fecha=_today())
    rp = crear_rp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   cdp_id=cdp.id, valor="100.00", fecha=_today())
    with pytest.raises(Exception):
        crear_op(tenant_id=uuid.UUID(tenant_id), user_id=None,
                  rp_id=rp.id, valor="200.00", fecha=_today())


def test_evento_op_creado(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "1000.00")
    cdp = crear_cdp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                     gasto_id=g.id, valor="100.00", fecha=_today())
    rp = crear_rp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   cdp_id=cdp.id, valor="100.00", fecha=_today())
    crear_op(tenant_id=uuid.UUID(tenant_id), user_id=None,
              rp_id=rp.id, valor="100.00", fecha=_today())
    assert Outbox.objects.filter(event_type="presupuesto.op.creado.v1").count() == 1


def test_pp_paga_op_y_marca_pagada(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "1000.00")
    cdp = crear_cdp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                     gasto_id=g.id, valor="500.00", fecha=_today())
    rp = crear_rp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   cdp_id=cdp.id, valor="500.00", fecha=_today())
    op = crear_op(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   rp_id=rp.id, valor="200.00", fecha=_today())
    pp = crear_pp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   op_id=op.id, valor="200.00", fecha=_today())
    assert pp.estado == EstadoPP.PAGADO
    op.refresh_from_db()
    assert op.estado == EstadoOP.PAGADA
    g.refresh_from_db()
    assert g.valor_pagado == Decimal("200.00")


def test_pp_excede_op_falla(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "1000.00")
    cdp = crear_cdp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                     gasto_id=g.id, valor="500.00", fecha=_today())
    rp = crear_rp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   cdp_id=cdp.id, valor="500.00", fecha=_today())
    op = crear_op(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   rp_id=rp.id, valor="100.00", fecha=_today())
    with pytest.raises(Exception):
        crear_pp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                  op_id=op.id, valor="200.00", fecha=_today())


def test_evento_pp_creado(tenant_id, rubro_gasto):
    g = _setup_gasto(tenant_id, rubro_gasto, "1000.00")
    cdp = crear_cdp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                     gasto_id=g.id, valor="500.00", fecha=_today())
    rp = crear_rp(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   cdp_id=cdp.id, valor="500.00", fecha=_today())
    op = crear_op(tenant_id=uuid.UUID(tenant_id), user_id=None,
                   rp_id=rp.id, valor="100.00", fecha=_today())
    crear_pp(tenant_id=uuid.UUID(tenant_id), user_id=None,
              op_id=op.id, valor="100.00", fecha=_today())
    assert Outbox.objects.filter(event_type="presupuesto.pp.creado.v1").count() == 1


def test_endpoint_cdp_crea_via_api(client, rubro_gasto, tenant_id):
    g = _setup_gasto(tenant_id, rubro_gasto, "500.00")
    res = client.post("/api/presupuesto/cdp/",
                      {"gasto": str(g.id), "valor": "100.00",
                       "fecha": _today().isoformat()},
                      format="json")
    assert res.status_code == 201, res.content
    assert CDP.objects.count() == 1
