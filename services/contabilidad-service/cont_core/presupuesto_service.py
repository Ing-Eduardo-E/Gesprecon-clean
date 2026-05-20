"""Servicio de integración contable con presupuesto-service (F3.5.g).

Consume eventos del stream `events.presupuesto.*` y genera comprobantes
contables automáticamente para:
- OP causada       → DB cuenta_gasto      / CR cuenta_por_pagar
- PP pagada        → DB cuenta_por_pagar  / CR cuenta_bancos
- Ingreso reconocido → DB cuenta_por_cobrar / CR cuenta_ingresos
- Ingreso recaudado  → DB cuenta_bancos     / CR cuenta_por_cobrar

Reglas:
- Idempotente por (tenant_id, origen_referencia, origen_id).
- Valida período contable abierto via `_periodo_para`.
- Si faltan cuentas en ConfiguracionContable, se crea comprobante BORRADOR
  sin asientos y se emite warning.
- Si cuentas completas, comprobante se transiciona a CONTABILIZADO y el
  signal F3.5.c genera líneas en Libro Diario / Mayor.
"""

from __future__ import annotations

import logging
import uuid
from datetime import date
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from .models import (
    AsientoContable,
    ComprobanteContable,
    ConfiguracionContable,
    EstadoComprobante,
    EstadoPeriodo,
    OrigenReferencia,
    PeriodoContable,
    TipoComprobante,
)
from .event_emitter import emit
from .events import (
    EVENT_PRES_INGRESO_RECAUDADO,
    EVENT_PRES_INGRESO_RECONOCIDO,
    EVENT_PRES_OP_CONTABILIZADA,
    EVENT_PRES_PP_CONTABILIZADA,
)

logger = logging.getLogger(__name__)

ZERO = Decimal("0.00")
CODIGO_TIPO_OP = "OP"
CODIGO_TIPO_PP = "PP"
CODIGO_TIPO_ING_REC = "IR"
CODIGO_TIPO_ING_RECAUD = "IC"


class PeriodoContableNoAbiertoError(Exception):
    """No existe período contable abierto para la fecha del evento."""


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------


def _uuid(v: Any) -> uuid.UUID:
    return v if isinstance(v, uuid.UUID) else uuid.UUID(str(v))


def _dec(v: Any) -> Decimal:
    if v is None or v == "":
        return ZERO
    if isinstance(v, Decimal):
        return v
    return Decimal(str(v))


def _parse_date(v: Any) -> date:
    if isinstance(v, date):
        return v
    return date.fromisoformat(str(v))


def _periodo_para(tenant_id, fecha: date) -> PeriodoContable:
    periodo = PeriodoContable.objects.filter(
        tenant_id=tenant_id, vigencia=fecha.year, mes=fecha.month,
    ).first()
    if periodo is None or periodo.estado == EstadoPeriodo.CERRADA:
        raise PeriodoContableNoAbiertoError(
            f"No hay período abierto para {fecha.year}-{fecha.month:02d}."
        )
    return periodo


def _config(tenant_id) -> ConfiguracionContable | None:
    return ConfiguracionContable.objects.filter(tenant_id=tenant_id).first()


def _existe_comprobante(tenant_id, origen_ref: str, origen_id: str) -> ComprobanteContable | None:
    return ComprobanteContable.objects.filter(
        tenant_id=tenant_id,
        origen_referencia=origen_ref,
        origen_id=origen_id,
    ).first()


def _siguiente_consecutivo(tenant_id, codigo: str, nombre: str) -> TipoComprobante:
    tipo, _ = TipoComprobante.objects.select_for_update().get_or_create(
        tenant_id=tenant_id, codigo=codigo,
        defaults={"nombre": nombre},
    )
    tipo = TipoComprobante.objects.select_for_update().get(pk=tipo.pk)
    tipo.consecutivo_actual = (tipo.consecutivo_actual or 0) + 1
    tipo.save(update_fields=["consecutivo_actual", "updated_at"])
    return tipo


def _crear_comprobante(
    *,
    tenant_id,
    codigo_tipo: str,
    nombre_tipo: str,
    periodo: PeriodoContable,
    fecha: date,
    concepto: str,
    origen_ref: str,
    origen_id: str,
) -> ComprobanteContable:
    tipo = _siguiente_consecutivo(tenant_id, codigo_tipo, nombre_tipo)
    return ComprobanteContable.objects.create(
        tenant_id=tenant_id,
        tipo=tipo,
        numero=tipo.consecutivo_actual,
        fecha=fecha,
        vigencia=fecha.year,
        mes=fecha.month,
        periodo=periodo,
        concepto=concepto,
        estado=EstadoComprobante.BORRADOR,
        origen_referencia=origen_ref,
        origen_id=origen_id,
    )


def _add_asiento(comprobante, *, cuenta_id, debito=ZERO, credito=ZERO, detalle="", orden=0):
    return AsientoContable.objects.create(
        tenant_id=comprobante.tenant_id,
        comprobante=comprobante,
        cuenta_id=cuenta_id,
        debito=debito or ZERO,
        credito=credito or ZERO,
        detalle=detalle[:500],
        orden=orden,
    )


def _contabilizar(comprobante: ComprobanteContable) -> None:
    comprobante.estado = EstadoComprobante.CONTABILIZADO
    comprobante.contabilizado_at = timezone.now()
    comprobante.save(
        update_fields=["estado", "contabilizado_at", "updated_at"]
    )


# ----------------------------------------------------------------------
# Servicio
# ----------------------------------------------------------------------


class PresupuestoIntegracionService:
    """Genera comprobantes contables a partir de eventos de presupuesto."""

    # ----- OP causada ---------------------------------------------------

    @classmethod
    @transaction.atomic
    def procesar_op_causada(cls, event: dict) -> ComprobanteContable:
        return cls._procesar(
            event,
            origen_ref=OrigenReferencia.PRESUPUESTO_OP,
            codigo_tipo=CODIGO_TIPO_OP,
            nombre_tipo="Comprobante OP",
            concepto_fmt="Causación OP {origen_id}",
            obtener_asientos=cls._asientos_op,
            id_field="op_id",
            event_type=EVENT_PRES_OP_CONTABILIZADA,
        )

    # ----- PP pagada ----------------------------------------------------

    @classmethod
    @transaction.atomic
    def procesar_pp_pagada(cls, event: dict) -> ComprobanteContable:
        return cls._procesar(
            event,
            origen_ref=OrigenReferencia.PRESUPUESTO_PP,
            codigo_tipo=CODIGO_TIPO_PP,
            nombre_tipo="Comprobante PP",
            concepto_fmt="Pago PP {origen_id}",
            obtener_asientos=cls._asientos_pp,
            id_field="pp_id",
            event_type=EVENT_PRES_PP_CONTABILIZADA,
        )

    # ----- Ingreso reconocido -------------------------------------------

    @classmethod
    @transaction.atomic
    def procesar_ingreso_reconocido(cls, event: dict) -> ComprobanteContable:
        return cls._procesar(
            event,
            origen_ref=OrigenReferencia.PRESUPUESTO_INGRESO_REC,
            codigo_tipo=CODIGO_TIPO_ING_REC,
            nombre_tipo="Ingreso Reconocido",
            concepto_fmt="Reconocimiento ingreso {origen_id}",
            obtener_asientos=cls._asientos_ingreso_reconocido,
            id_field="ingreso_id",
            event_type=EVENT_PRES_INGRESO_RECONOCIDO,
        )

    # ----- Ingreso recaudado --------------------------------------------

    @classmethod
    @transaction.atomic
    def procesar_ingreso_recaudado(cls, event: dict) -> ComprobanteContable:
        return cls._procesar(
            event,
            origen_ref=OrigenReferencia.PRESUPUESTO_INGRESO_RECAUD,
            codigo_tipo=CODIGO_TIPO_ING_RECAUD,
            nombre_tipo="Ingreso Recaudado",
            concepto_fmt="Recaudo ingreso {origen_id}",
            obtener_asientos=cls._asientos_ingreso_recaudado,
            id_field="ingreso_id",
            event_type=EVENT_PRES_INGRESO_RECAUDADO,
        )

    # ----- Orquestación común -------------------------------------------

    @classmethod
    def _procesar(
        cls,
        event: dict,
        *,
        origen_ref: str,
        codigo_tipo: str,
        nombre_tipo: str,
        concepto_fmt: str,
        obtener_asientos,
        id_field: str,
        event_type: str,
    ) -> ComprobanteContable:
        data = event.get("data") or {}
        tenant_id = _uuid(data["tenant_id"])
        origen_id = str(data[id_field])
        fecha = _parse_date(data["fecha"])
        monto = _dec(data.get("monto"))

        existente = _existe_comprobante(tenant_id, origen_ref, origen_id)
        if existente is not None:
            return existente

        periodo = _periodo_para(tenant_id, fecha)
        comprobante = _crear_comprobante(
            tenant_id=tenant_id,
            codigo_tipo=codigo_tipo,
            nombre_tipo=nombre_tipo,
            periodo=periodo,
            fecha=fecha,
            concepto=concepto_fmt.format(origen_id=origen_id),
            origen_ref=origen_ref,
            origen_id=origen_id,
        )

        cfg = _config(tenant_id)
        asientos = obtener_asientos(comprobante, cfg, monto, data)
        if asientos is None or monto <= ZERO:
            logger.warning(
                "Comprobante %s sin asientos (sin cuentas o monto=0); "
                "queda BORRADOR (tenant=%s, origen=%s).",
                comprobante.id, tenant_id, origen_ref,
            )
            return comprobante

        _contabilizar(comprobante)
        emit(
            event_type,
            tenant_id=tenant_id,
            resource_id=comprobante.id,
            payload={
                "comprobante_id": str(comprobante.id),
                "origen_referencia": origen_ref,
                "origen_id": origen_id,
                "monto": monto,
                "fecha": fecha,
                "vigencia": comprobante.vigencia,
                "mes": comprobante.mes,
            },
            dedupe_key=f"{event_type}:{tenant_id}:{origen_id}",
        )
        return comprobante

    # ----- Construcción de asientos por tipo ----------------------------

    @staticmethod
    def _asientos_op(comprobante, cfg, monto, data) -> bool | None:
        if cfg is None or not cfg.cuenta_gasto_general_id or not cfg.cuenta_por_pagar_id:
            return None
        _add_asiento(comprobante, cuenta_id=cfg.cuenta_gasto_general_id, debito=monto, detalle="Causación gasto OP", orden=0)
        _add_asiento(comprobante, cuenta_id=cfg.cuenta_por_pagar_id, credito=monto, detalle="Cuentas por pagar OP", orden=1)
        return True

    @staticmethod
    def _asientos_pp(comprobante, cfg, monto, data) -> bool | None:
        if cfg is None or not cfg.cuenta_por_pagar_id or not cfg.cuenta_banco_id:
            return None
        _add_asiento(comprobante, cuenta_id=cfg.cuenta_por_pagar_id, debito=monto, detalle="Cancelación por pagar PP", orden=0)
        _add_asiento(comprobante, cuenta_id=cfg.cuenta_banco_id, credito=monto, detalle="Egreso bancos PP", orden=1)
        return True

    @staticmethod
    def _asientos_ingreso_reconocido(comprobante, cfg, monto, data) -> bool | None:
        if cfg is None or not cfg.cuenta_por_cobrar_id or not cfg.cuenta_ingresos_id:
            return None
        _add_asiento(comprobante, cuenta_id=cfg.cuenta_por_cobrar_id, debito=monto, detalle="Cuentas por cobrar", orden=0)
        _add_asiento(comprobante, cuenta_id=cfg.cuenta_ingresos_id, credito=monto, detalle="Ingreso reconocido", orden=1)
        return True

    @staticmethod
    def _asientos_ingreso_recaudado(comprobante, cfg, monto, data) -> bool | None:
        if cfg is None or not cfg.cuenta_banco_id or not cfg.cuenta_por_cobrar_id:
            return None
        _add_asiento(comprobante, cuenta_id=cfg.cuenta_banco_id, debito=monto, detalle="Recaudo bancos", orden=0)
        _add_asiento(comprobante, cuenta_id=cfg.cuenta_por_cobrar_id, credito=monto, detalle="Cancelación por cobrar", orden=1)
        return True
