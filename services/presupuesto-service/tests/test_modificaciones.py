from __future__ import annotations

import datetime as _dt
import uuid
from decimal import Decimal

import pytest

from disponibilidad.services import aplicar_modificacion, crear_gasto
from modificaciones.models import ModificacionPresupuestal
from presu_outbox.models import Outbox

pytestmark = pytest.mark.django_db


def _today():
    return _dt.date(2026, 5, 17)


def _gasto(tenant_id, rubro_gasto, valor="1000.00"):
    return crear_gasto(
        tenant_id=uuid.UUID(tenant_id), user_id=None,
        rubro=rubro_gasto, valor_inicial=valor, descripcion="",
    )


def test_adicion_aumenta_valor_modificado(tenant_id, rubro_gasto):
    g = _gasto(tenant_id, rubro_gasto)
    aplicar_modificacion(
        tenant_id=uuid.UUID(tenant_id), user_id=None,
        tipo="ADICION", valor="500.00", fecha=_today(),
        rubro_destino_id=g.id,
    )
    g.refresh_from_db()
    assert g.valor_modificado == Decimal("1500.00")


def test_reduccion_disminuye_y_falla_si_excede(tenant_id, rubro_gasto):
    g = _gasto(tenant_id, rubro_gasto, "100.00")
    aplicar_modificacion(
        tenant_id=uuid.UUID(tenant_id), user_id=None,
        tipo="REDUCCION", valor="30.00", fecha=_today(),
        rubro_origen_id=g.id,
    )
    g.refresh_from_db()
    assert g.valor_modificado == Decimal("70.00")
    with pytest.raises(Exception):
        aplicar_modificacion(
            tenant_id=uuid.UUID(tenant_id), user_id=None,
            tipo="REDUCCION", valor="200.00", fecha=_today(),
            rubro_origen_id=g.id,
        )


def test_traslado_mueve_entre_rubros(tenant_id, rubro_gasto):
    from rubros.models import RubroPresupuestal, TipoRubro

    r2 = RubroPresupuestal.objects.create(
        tenant_id=tenant_id, codigo="2.2.99", nombre="Otros", tipo=TipoRubro.GASTO,
    )
    g1 = _gasto(tenant_id, rubro_gasto, "500.00")
    g2 = crear_gasto(tenant_id=uuid.UUID(tenant_id), user_id=None,
                      rubro=r2, valor_inicial="100.00", descripcion="")

    aplicar_modificacion(
        tenant_id=uuid.UUID(tenant_id), user_id=None,
        tipo="TRASLADO", valor="200.00", fecha=_today(),
        rubro_origen_id=g1.id, rubro_destino_id=g2.id,
    )
    g1.refresh_from_db(); g2.refresh_from_db()
    assert g1.valor_modificado == Decimal("300.00")
    assert g2.valor_modificado == Decimal("300.00")


def test_evento_modificacion_creada(tenant_id, rubro_gasto):
    g = _gasto(tenant_id, rubro_gasto)
    aplicar_modificacion(
        tenant_id=uuid.UUID(tenant_id), user_id=None,
        tipo="ADICION", valor="50.00", fecha=_today(), rubro_destino_id=g.id,
    )
    eventos = Outbox.objects.filter(event_type="presupuesto.modificacion.creada.v1")
    assert eventos.count() == 1
    assert eventos.first().payload["tipo"] == "ADICION"


def test_endpoint_modificaciones(client, rubro_gasto, tenant_id):
    g = _gasto(tenant_id, rubro_gasto, "1000.00")
    res = client.post("/api/presupuesto/modificaciones/",
                      {"tipo": "ADICION", "valor": "50.00",
                       "fecha": _today().isoformat(),
                       "rubro_destino_id": str(g.id)},
                      format="json")
    assert res.status_code == 201, res.content
    assert ModificacionPresupuestal.objects.count() == 1
