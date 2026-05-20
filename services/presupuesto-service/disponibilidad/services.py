"""Servicios del dominio presupuestal — reglas de ejecución y acumulados.

Garantías:
- Toda mutación de saldos corre en ``transaction.atomic()`` + ``select_for_update``.
- Cálculos monetarios con ``Decimal`` + ``quantize(0.01, ROUND_HALF_UP)``.
- Emite eventos `presupuesto.*` en outbox dentro de la misma TX.
"""

from __future__ import annotations

import datetime as _dt
import uuid
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from django.db import transaction
from rest_framework.exceptions import ValidationError

from flujo.models import CDP, EstadoCDP, EstadoOP, EstadoPP, EstadoRP, OP, PP, RP
from gastos.models import GastoPresupuestal
from ingresos.models import IngresoPresupuestal
from modificaciones.models import ModificacionPresupuestal, TipoModificacion
from presu_outbox.publish import enqueue_event

CENTAVO = Decimal("0.01")


def _money(value: Decimal | str | int | float) -> Decimal:
    return Decimal(str(value)).quantize(CENTAVO, rounding=ROUND_HALF_UP)


# ---------------------------------------------------------------------------
# Helpers de eventos
# ---------------------------------------------------------------------------

def _enqueue(event_type: str, data: dict[str, Any], *, tenant_id: uuid.UUID) -> None:
    enqueue_event(event_type, data, tenant_id=tenant_id)


# ---------------------------------------------------------------------------
# Ingresos / Gastos — alta + actualización (eventos)
# ---------------------------------------------------------------------------

@transaction.atomic
def crear_ingreso(*, tenant_id: uuid.UUID, user_id: uuid.UUID | None, **fields) -> IngresoPresupuestal:
    valor_inicial = _money(fields.get("valor_inicial", "0"))
    ingreso = IngresoPresupuestal.objects.create(
        tenant_id=tenant_id,
        created_by=user_id, updated_by=user_id,
        valor_inicial=valor_inicial,
        valor_modificado=valor_inicial,
        valor_recaudado=Decimal("0.00"),
        **{k: v for k, v in fields.items() if k != "valor_inicial"},
    )
    _enqueue(
        "presupuesto.ingreso.creado.v1",
        {
            "ingreso_id": str(ingreso.id),
            "rubro_id": str(ingreso.rubro_id),
            "valor_inicial": str(ingreso.valor_inicial),
        },
        tenant_id=tenant_id,
    )
    return ingreso


@transaction.atomic
def actualizar_ingreso(ingreso: IngresoPresupuestal, *, user_id: uuid.UUID | None,
                       **fields) -> IngresoPresupuestal:
    cambios: list[str] = []
    for k, v in fields.items():
        if v is None:
            continue
        if k in ("valor_inicial", "valor_modificado", "valor_recaudado"):
            v = _money(v)
        if getattr(ingreso, k) != v:
            setattr(ingreso, k, v)
            cambios.append(k)
    if cambios:
        ingreso.updated_by = user_id
        ingreso.save()
        _enqueue(
            "presupuesto.ingreso.actualizado.v1",
            {"ingreso_id": str(ingreso.id), "changed_fields": sorted(cambios)},
            tenant_id=ingreso.tenant_id,
        )
    return ingreso


@transaction.atomic
def crear_gasto(*, tenant_id: uuid.UUID, user_id: uuid.UUID | None, **fields) -> GastoPresupuestal:
    valor_inicial = _money(fields.get("valor_inicial", "0"))
    gasto = GastoPresupuestal.objects.create(
        tenant_id=tenant_id,
        created_by=user_id, updated_by=user_id,
        valor_inicial=valor_inicial,
        valor_modificado=valor_inicial,
        **{k: v for k, v in fields.items() if k != "valor_inicial"},
    )
    _enqueue(
        "presupuesto.gasto.creado.v1",
        {
            "gasto_id": str(gasto.id),
            "rubro_id": str(gasto.rubro_id),
            "valor_inicial": str(gasto.valor_inicial),
        },
        tenant_id=tenant_id,
    )
    return gasto


@transaction.atomic
def actualizar_gasto(gasto: GastoPresupuestal, *, user_id: uuid.UUID | None,
                     **fields) -> GastoPresupuestal:
    cambios: list[str] = []
    for k, v in fields.items():
        if v is None:
            continue
        if k.startswith("valor_"):
            v = _money(v)
        if getattr(gasto, k) != v:
            setattr(gasto, k, v)
            cambios.append(k)
    if cambios:
        gasto.updated_by = user_id
        gasto.save()
        _enqueue(
            "presupuesto.gasto.actualizado.v1",
            {"gasto_id": str(gasto.id), "changed_fields": sorted(cambios)},
            tenant_id=gasto.tenant_id,
        )
    return gasto


# ---------------------------------------------------------------------------
# Flujo CDP → RP → OP → PP
# ---------------------------------------------------------------------------

@transaction.atomic
def crear_cdp(*, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
              gasto_id: uuid.UUID, valor: Decimal | str,
              fecha: _dt.date) -> CDP:
    gasto = GastoPresupuestal.objects.select_for_update().get(id=gasto_id, tenant_id=tenant_id)
    valor_d = _money(valor)
    disponible = gasto.disponible
    if valor_d > disponible:
        raise ValidationError({
            "valor": f"CDP {valor_d} excede disponible {disponible}.",
        })

    cdp = CDP.objects.create(
        tenant_id=tenant_id, gasto=gasto, valor=valor_d, fecha=fecha,
        estado=EstadoCDP.CERTIFICADO,
        created_by=user_id, updated_by=user_id,
    )
    gasto.valor_comprometido = _money(gasto.valor_comprometido + valor_d)
    gasto.save(update_fields=["valor_comprometido", "updated_at"])

    _enqueue(
        "presupuesto.cdp.creado.v1",
        {
            "cdp_id": str(cdp.id), "gasto_id": str(gasto.id),
            "valor": str(valor_d), "fecha": fecha.isoformat(),
        },
        tenant_id=tenant_id,
    )
    return cdp


@transaction.atomic
def crear_rp(*, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
             cdp_id: uuid.UUID, valor: Decimal | str, fecha: _dt.date) -> RP:
    cdp = CDP.objects.select_for_update().select_related("gasto").get(
        id=cdp_id, tenant_id=tenant_id,
    )
    if cdp.estado != EstadoCDP.CERTIFICADO:
        raise ValidationError({"cdp": f"CDP en estado {cdp.estado} no permite RP."})

    valor_d = _money(valor)
    ya_rp = sum(
        (Decimal(r.valor) for r in cdp.rps.filter(estado=EstadoRP.EXPEDIDO)),
        Decimal("0"),
    )
    if valor_d > Decimal(cdp.valor) - ya_rp:
        raise ValidationError(
            {"valor": f"RP {valor_d} excede saldo del CDP {Decimal(cdp.valor) - ya_rp}."}
        )

    rp = RP.objects.create(
        tenant_id=tenant_id, cdp=cdp, valor=valor_d, fecha=fecha,
        estado=EstadoRP.EXPEDIDO,
        created_by=user_id, updated_by=user_id,
    )
    _enqueue(
        "presupuesto.rp.creado.v1",
        {"rp_id": str(rp.id), "cdp_id": str(cdp.id),
         "valor": str(valor_d), "fecha": fecha.isoformat()},
        tenant_id=tenant_id,
    )
    return rp


@transaction.atomic
def crear_op(*, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
             rp_id: uuid.UUID, valor: Decimal | str, fecha: _dt.date) -> OP:
    rp = RP.objects.select_for_update().select_related("cdp__gasto").get(
        id=rp_id, tenant_id=tenant_id,
    )
    if rp.estado != EstadoRP.EXPEDIDO:
        raise ValidationError({"rp": f"RP en estado {rp.estado} no permite OP."})

    valor_d = _money(valor)
    ya_op = sum(
        (Decimal(o.valor) for o in rp.ops.exclude(estado=EstadoOP.ANULADA)),
        Decimal("0"),
    )
    if valor_d > Decimal(rp.valor) - ya_op:
        raise ValidationError({"valor": f"OP {valor_d} excede saldo del RP."})

    op = OP.objects.create(
        tenant_id=tenant_id, rp=rp, valor=valor_d, fecha=fecha,
        estado=EstadoOP.CAUSADA,
        created_by=user_id, updated_by=user_id,
    )
    gasto = rp.cdp.gasto
    GastoPresupuestal.objects.filter(pk=gasto.pk).update(
        valor_obligado=_money(gasto.valor_obligado + valor_d),
    )

    _enqueue(
        "presupuesto.op.creado.v1",
        {"op_id": str(op.id), "rp_id": str(rp.id),
         "valor": str(valor_d), "fecha": fecha.isoformat()},
        tenant_id=tenant_id,
    )
    return op


@transaction.atomic
def crear_pp(*, tenant_id: uuid.UUID, user_id: uuid.UUID | None,
             op_id: uuid.UUID, valor: Decimal | str, fecha: _dt.date) -> PP:
    op = OP.objects.select_for_update().select_related("rp__cdp__gasto").get(
        id=op_id, tenant_id=tenant_id,
    )
    if op.estado not in (EstadoOP.CAUSADA, EstadoOP.PAGADA):
        raise ValidationError({"op": f"OP en estado {op.estado} no permite PP."})

    valor_d = _money(valor)
    ya_pp = sum(
        (Decimal(p.valor) for p in op.pps.filter(estado=EstadoPP.PAGADO)),
        Decimal("0"),
    )
    if valor_d > Decimal(op.valor) - ya_pp:
        raise ValidationError({"valor": f"PP {valor_d} excede saldo de la OP."})

    pp = PP.objects.create(
        tenant_id=tenant_id, op=op, valor=valor_d, fecha=fecha,
        estado=EstadoPP.PAGADO,
        created_by=user_id, updated_by=user_id,
    )
    gasto = op.rp.cdp.gasto
    GastoPresupuestal.objects.filter(pk=gasto.pk).update(
        valor_pagado=_money(gasto.valor_pagado + valor_d),
    )
    # Si la OP queda totalmente pagada, marcamos su estado.
    if Decimal(op.valor) - ya_pp - valor_d == Decimal("0"):
        OP.objects.filter(pk=op.pk).update(estado=EstadoOP.PAGADA)

    _enqueue(
        "presupuesto.pp.creado.v1",
        {"pp_id": str(pp.id), "op_id": str(op.id),
         "valor": str(valor_d), "fecha": fecha.isoformat()},
        tenant_id=tenant_id,
    )
    return pp


# ---------------------------------------------------------------------------
# Modificaciones
# ---------------------------------------------------------------------------

@transaction.atomic
def aplicar_modificacion(
    *,
    tenant_id: uuid.UUID, user_id: uuid.UUID | None,
    tipo: str, valor: Decimal | str, fecha: _dt.date,
    rubro_origen_id: uuid.UUID | None = None,
    rubro_destino_id: uuid.UUID | None = None,
    descripcion: str = "",
) -> ModificacionPresupuestal:
    valor_d = _money(valor)
    if valor_d <= 0:
        raise ValidationError({"valor": "Debe ser positivo."})

    origen = None
    destino = None
    if rubro_origen_id:
        origen = GastoPresupuestal.objects.select_for_update().get(
            id=rubro_origen_id, tenant_id=tenant_id,
        )
    if rubro_destino_id:
        destino = GastoPresupuestal.objects.select_for_update().get(
            id=rubro_destino_id, tenant_id=tenant_id,
        )

    if tipo == TipoModificacion.ADICION:
        if destino is None:
            raise ValidationError({"rubro_destino": "Requerido para ADICION."})
        destino.valor_modificado = _money(destino.valor_modificado + valor_d)
        destino.save(update_fields=["valor_modificado", "updated_at"])
    elif tipo == TipoModificacion.REDUCCION:
        if origen is None:
            raise ValidationError({"rubro_origen": "Requerido para REDUCCION."})
        if origen.disponible < valor_d:
            raise ValidationError(
                {"valor": f"Reducción {valor_d} excede disponible {origen.disponible}."}
            )
        origen.valor_modificado = _money(origen.valor_modificado - valor_d)
        origen.save(update_fields=["valor_modificado", "updated_at"])
    elif tipo == TipoModificacion.TRASLADO:
        if origen is None or destino is None:
            raise ValidationError({"detail": "TRASLADO requiere origen y destino."})
        if origen.disponible < valor_d:
            raise ValidationError(
                {"valor": f"Traslado {valor_d} excede disponible {origen.disponible}."}
            )
        origen.valor_modificado = _money(origen.valor_modificado - valor_d)
        destino.valor_modificado = _money(destino.valor_modificado + valor_d)
        origen.save(update_fields=["valor_modificado", "updated_at"])
        destino.save(update_fields=["valor_modificado", "updated_at"])
    else:
        raise ValidationError({"tipo": f"Tipo inválido: {tipo}."})

    mod = ModificacionPresupuestal.objects.create(
        tenant_id=tenant_id, tipo=tipo, valor=valor_d, fecha=fecha,
        rubro_origen=origen, rubro_destino=destino,
        descripcion=descripcion,
        created_by=user_id, updated_by=user_id,
    )
    _enqueue(
        "presupuesto.modificacion.creada.v1",
        {
            "modificacion_id": str(mod.id),
            "tipo": tipo,
            "valor": str(valor_d),
            "rubro_origen_id": str(origen.id) if origen else None,
            "rubro_destino_id": str(destino.id) if destino else None,
            "fecha": fecha.isoformat(),
        },
        tenant_id=tenant_id,
    )
    return mod
