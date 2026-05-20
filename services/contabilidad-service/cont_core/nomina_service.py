"""Servicio de integración contable con nómina-service (F3.5.f).

Consume eventos del stream `events.nomina.*` y genera:
- ComprobanteEgresoNomina + DetalleEgresoNomina + asiento DB gasto / CR por pagar
- ComprobantePagoPILA + DetalleEmpleadoPILA + asiento DB aportes / CR por pagar PILA

Reglas:
- Idempotente por `periodo_nomina_id` (unique constraint).
- Valida que exista PeriodoContable abierto.
- Asiento contable se crea BORRADOR y se transiciona a CONTABILIZADO,
  para que el signal F3.5.c genere libros automáticamente.
- Si falta cuenta en ConfiguracionContable, se crea el comprobante de
  nómina/pila sin asiento (modo "parcial") y se emite warning.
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
    ComprobanteEgresoNomina,
    ComprobantePagoPILA,
    ConfiguracionContable,
    DetalleEgresoNomina,
    DetalleEmpleadoPILA,
    EstadoComprobante,
    EstadoPeriodo,
    OrigenReferencia,
    PeriodoContable,
    TipoComprobante,
    TipoEgresoNomina,
)
from .event_emitter import emit
from .events import EVENT_NOMINA_EGRESO_CREADO, EVENT_NOMINA_PILA_CREADA

logger = logging.getLogger(__name__)

ZERO = Decimal("0.00")
CODIGO_TIPO_NOMINA = "CN"
CODIGO_TIPO_PILA = "CP"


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


def _obtener_o_crear_tipo(tenant_id, codigo: str, nombre: str) -> TipoComprobante:
    tipo, _ = TipoComprobante.objects.select_for_update().get_or_create(
        tenant_id=tenant_id, codigo=codigo,
        defaults={"nombre": nombre},
    )
    return tipo


def _siguiente_consecutivo(tenant_id, codigo: str, nombre: str) -> TipoComprobante:
    tipo = _obtener_o_crear_tipo(tenant_id, codigo, nombre)
    tipo = TipoComprobante.objects.select_for_update().get(pk=tipo.pk)
    tipo.consecutivo_actual = (tipo.consecutivo_actual or 0) + 1
    tipo.save(update_fields=["consecutivo_actual", "updated_at"])
    return tipo


def _contabilizar(comprobante: ComprobanteContable) -> None:
    comprobante.estado = EstadoComprobante.CONTABILIZADO
    comprobante.contabilizado_at = timezone.now()
    comprobante.save(
        update_fields=[
            "estado", "contabilizado_at", "updated_at",
        ]
    )


# ----------------------------------------------------------------------
# Servicio
# ----------------------------------------------------------------------


class NominaIntegracionService:
    """Crea comprobantes contables a partir de eventos de nómina."""

    # ----- Egreso de nómina ------------------------------------------------

    @classmethod
    @transaction.atomic
    def procesar_periodo_nomina_aprobado(cls, event: dict) -> ComprobanteEgresoNomina:
        data = event.get("data") or {}
        tenant_id = _uuid(data["tenant_id"])
        periodo_nomina_id = _uuid(data["periodo_id"])
        fecha_pago = _parse_date(data["fecha_pago"])

        existente = ComprobanteEgresoNomina.objects.filter(
            tenant_id=tenant_id, periodo_nomina_id=periodo_nomina_id,
        ).first()
        if existente is not None:
            return existente  # idempotente

        periodo_contable = _periodo_para(tenant_id, fecha_pago)

        total_devengado = _dec(data.get("total_devengado"))
        total_deducciones = _dec(data.get("total_deducciones"))
        total_aportes_patronales = _dec(data.get("total_aportes_patronales"))
        total_pagar = _dec(data.get("total_pagar")) or (total_devengado - total_deducciones)

        comprobante_eg = ComprobanteEgresoNomina.objects.create(
            tenant_id=tenant_id,
            tipo=data.get("tipo", TipoEgresoNomina.CONSOLIDADO),
            periodo_nomina_id=periodo_nomina_id,
            fecha_pago=fecha_pago,
            vigencia=fecha_pago.year,
            mes=fecha_pago.month,
            total_devengado=total_devengado,
            total_deducciones=total_deducciones,
            total_aportes_patronales=total_aportes_patronales,
            total_pagar=total_pagar,
            snapshot_periodo=data,
        )

        # Detalles por empleado
        for det in data.get("detalles", []):
            DetalleEgresoNomina.objects.create(
                tenant_id=tenant_id,
                comprobante=comprobante_eg,
                empleado_id=_uuid(det["empleado_id"]),
                nombre_empleado=det.get("nombre", ""),
                devengado=_dec(det.get("devengado")),
                deduccion=_dec(det.get("deduccion")),
                aporte_patronal=_dec(det.get("aporte_patronal")),
            )

        comprobante_contable = cls._asiento_egreso(
            tenant_id, periodo_contable, comprobante_eg,
        )
        if comprobante_contable is not None:
            comprobante_eg.comprobante_contable = comprobante_contable
            comprobante_eg.save(update_fields=["comprobante_contable", "updated_at"])
        emit(
            EVENT_NOMINA_EGRESO_CREADO,
            tenant_id=tenant_id,
            resource_id=comprobante_eg.id,
            payload={
                "periodo_nomina_id": str(periodo_nomina_id),
                "fecha_pago": fecha_pago,
                "vigencia": comprobante_eg.vigencia,
                "mes": comprobante_eg.mes,
                "total_devengado": comprobante_eg.total_devengado,
                "total_deducciones": comprobante_eg.total_deducciones,
                "total_aportes_patronales": comprobante_eg.total_aportes_patronales,
                "total_pagar": comprobante_eg.total_pagar,
                "comprobante_contable_id": (
                    str(comprobante_contable.id) if comprobante_contable else None
                ),
            },
            dedupe_key=f"{EVENT_NOMINA_EGRESO_CREADO}:{tenant_id}:{periodo_nomina_id}",
        )
        return comprobante_eg

    @classmethod
    def _asiento_egreso(
        cls,
        tenant_id,
        periodo: PeriodoContable,
        egreso: ComprobanteEgresoNomina,
    ) -> ComprobanteContable | None:
        cfg = _config(tenant_id)
        if cfg is None or not cfg.cuenta_gasto_nomina_id or not cfg.cuenta_por_pagar_nomina_id:
            logger.warning(
                "Sin cuentas configuradas para nómina (tenant=%s); "
                "se crea egreso sin asiento.",
                tenant_id,
            )
            return None

        monto = egreso.total_devengado
        if monto <= ZERO:
            return None

        tipo = _siguiente_consecutivo(tenant_id, CODIGO_TIPO_NOMINA, "Comprobante Nómina")
        comprobante = ComprobanteContable.objects.create(
            tenant_id=tenant_id,
            tipo=tipo,
            numero=tipo.consecutivo_actual,
            fecha=egreso.fecha_pago,
            vigencia=egreso.vigencia,
            mes=egreso.mes,
            periodo=periodo,
            concepto=f"Egreso nómina período {egreso.periodo_nomina_id}",
            estado=EstadoComprobante.BORRADOR,
            origen_referencia=OrigenReferencia.NOMINA,
            origen_id=str(egreso.id),
        )
        AsientoContable.objects.create(
            tenant_id=tenant_id,
            comprobante=comprobante,
            cuenta_id=cfg.cuenta_gasto_nomina_id,
            debito=monto, credito=ZERO,
            detalle="Gasto nómina del período", orden=0,
        )
        AsientoContable.objects.create(
            tenant_id=tenant_id,
            comprobante=comprobante,
            cuenta_id=cfg.cuenta_por_pagar_nomina_id,
            debito=ZERO, credito=monto,
            detalle="Cuentas por pagar nómina", orden=1,
        )
        _contabilizar(comprobante)
        return comprobante

    # ----- PILA ------------------------------------------------------------

    @classmethod
    @transaction.atomic
    def procesar_pila_generada(cls, event: dict) -> ComprobantePagoPILA:
        data = event.get("data") or {}
        tenant_id = _uuid(data["tenant_id"])
        periodo_nomina_id = _uuid(data["periodo_id"])
        fecha_pago = _parse_date(data["fecha_pago"])

        existente = ComprobantePagoPILA.objects.filter(
            tenant_id=tenant_id, periodo_nomina_id=periodo_nomina_id,
        ).first()
        if existente is not None:
            return existente

        periodo_contable = _periodo_para(tenant_id, fecha_pago)

        total_ibc = _dec(data.get("total_ibc"))
        total_aportes = _dec(data.get("total_aportes"))

        pila = ComprobantePagoPILA.objects.create(
            tenant_id=tenant_id,
            periodo_nomina_id=periodo_nomina_id,
            fecha_pago=fecha_pago,
            vigencia=fecha_pago.year,
            mes=fecha_pago.month,
            total_ibc=total_ibc,
            total_aportes=total_aportes,
            snapshot_periodo=data,
        )

        for det in data.get("detalles", []):
            DetalleEmpleadoPILA.objects.create(
                tenant_id=tenant_id,
                comprobante_pila=pila,
                empleado_id=_uuid(det["empleado_id"]),
                ibc=_dec(det.get("ibc")),
                salud=_dec(det.get("salud")),
                pension=_dec(det.get("pension")),
                arl=_dec(det.get("arl")),
                parafiscales=_dec(det.get("parafiscales")),
            )

        comprobante_contable = cls._asiento_pila(tenant_id, periodo_contable, pila)
        if comprobante_contable is not None:
            pila.comprobante_contable = comprobante_contable
            pila.save(update_fields=["comprobante_contable", "updated_at"])
        emit(
            EVENT_NOMINA_PILA_CREADA,
            tenant_id=tenant_id,
            resource_id=pila.id,
            payload={
                "periodo_nomina_id": str(periodo_nomina_id),
                "fecha_pago": fecha_pago,
                "vigencia": pila.vigencia,
                "mes": pila.mes,
                "total_ibc": pila.total_ibc,
                "total_aportes": pila.total_aportes,
                "comprobante_contable_id": (
                    str(comprobante_contable.id) if comprobante_contable else None
                ),
            },
            dedupe_key=f"{EVENT_NOMINA_PILA_CREADA}:{tenant_id}:{periodo_nomina_id}",
        )
        return pila

    @classmethod
    def _asiento_pila(
        cls,
        tenant_id,
        periodo: PeriodoContable,
        pila: ComprobantePagoPILA,
    ) -> ComprobanteContable | None:
        cfg = _config(tenant_id)
        if cfg is None or not cfg.cuenta_aportes_patronales_id or not cfg.cuenta_por_pagar_pila_id:
            logger.warning(
                "Sin cuentas configuradas para PILA (tenant=%s); "
                "se crea PILA sin asiento.",
                tenant_id,
            )
            return None

        monto = pila.total_aportes
        if monto <= ZERO:
            return None

        tipo = _siguiente_consecutivo(tenant_id, CODIGO_TIPO_PILA, "Comprobante PILA")
        comprobante = ComprobanteContable.objects.create(
            tenant_id=tenant_id,
            tipo=tipo,
            numero=tipo.consecutivo_actual,
            fecha=pila.fecha_pago,
            vigencia=pila.vigencia,
            mes=pila.mes,
            periodo=periodo,
            concepto=f"PILA período {pila.periodo_nomina_id}",
            estado=EstadoComprobante.BORRADOR,
            origen_referencia=OrigenReferencia.NOMINA,
            origen_id=str(pila.id),
        )
        AsientoContable.objects.create(
            tenant_id=tenant_id,
            comprobante=comprobante,
            cuenta_id=cfg.cuenta_aportes_patronales_id,
            debito=monto, credito=ZERO,
            detalle="Aportes patronales PILA", orden=0,
        )
        AsientoContable.objects.create(
            tenant_id=tenant_id,
            comprobante=comprobante,
            cuenta_id=cfg.cuenta_por_pagar_pila_id,
            debito=ZERO, credito=monto,
            detalle="Cuentas por pagar PILA", orden=1,
        )
        _contabilizar(comprobante)
        return comprobante
