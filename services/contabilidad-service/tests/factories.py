"""Factories internas para tests del núcleo contable."""

from __future__ import annotations

import uuid
from decimal import Decimal

from django.utils import timezone

from cont_core.models import (
    ComprobanteContable,
    EstadoComprobante,
    EstadoPeriodo,
    Naturaleza,
    OrigenReferencia,
    PeriodoContable,
    PlanCuentas,
    TipoComprobante,
)


def crear_cuenta(
    *,
    tenant_id,
    codigo: str,
    nombre: str = "Cuenta",
    naturaleza: str = Naturaleza.DEBITO,
    nivel: int = 4,
    padre: PlanCuentas | None = None,
    es_imputable: bool = True,
) -> PlanCuentas:
    return PlanCuentas.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        codigo=codigo,
        nombre=nombre,
        naturaleza=naturaleza,
        nivel=nivel,
        padre=padre,
        es_imputable=es_imputable,
    )


def crear_tipo(*, tenant_id, codigo: str = "CE", nombre: str = "Comprobante Egreso") -> TipoComprobante:
    return TipoComprobante.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        codigo=codigo,
        nombre=nombre,
    )


def crear_periodo(
    *,
    tenant_id,
    vigencia: int = 2025,
    mes: int = 1,
    estado: str = EstadoPeriodo.ABIERTA,
) -> PeriodoContable:
    return PeriodoContable.objects.create(
        tenant_id=uuid.UUID(str(tenant_id)),
        vigencia=vigencia,
        mes=mes,
        estado=estado,
        fecha_apertura=timezone.localdate(),
    )


def payload_comprobante_balanceado(
    *,
    tipo_id,
    periodo_id,
    cuenta_db_id,
    cuenta_cr_id,
    vigencia: int = 2025,
    mes: int = 1,
    monto: str = "100.00",
    concepto: str = "Test partida doble",
    origen_referencia: str = OrigenReferencia.MANUAL,
    origen_id: str = "",
) -> dict:
    return {
        "tipo": str(tipo_id),
        "fecha": timezone.localdate().isoformat(),
        "vigencia": vigencia,
        "mes": mes,
        "periodo": str(periodo_id),
        "concepto": concepto,
        "origen_referencia": origen_referencia,
        "origen_id": origen_id,
        "asientos": [
            {"cuenta": str(cuenta_db_id), "debito": monto, "credito": "0.00", "orden": 0},
            {"cuenta": str(cuenta_cr_id), "debito": "0.00", "credito": monto, "orden": 1},
        ],
    }
