"""Reglas de dominio del núcleo contable."""

from __future__ import annotations

from decimal import Decimal
from typing import Iterable

from rest_framework import serializers

from .models import (
    AsientoContable,
    EstadoComprobante,
    EstadoPeriodo,
    PeriodoContable,
    PlanCuentas,
)

CENTAVO = Decimal("0.01")
ZERO = Decimal("0.00")


def validar_asiento_valores(debito: Decimal, credito: Decimal) -> None:
    """No negativos + no ambos > 0 + al menos uno > 0."""
    if debito is None or credito is None:
        raise serializers.ValidationError(
            "Cada asiento requiere `debito` y `credito` (use 0.00 cuando no aplique)."
        )
    if debito < ZERO or credito < ZERO:
        raise serializers.ValidationError("Valores de débito/crédito no pueden ser negativos.")
    if debito > ZERO and credito > ZERO:
        raise serializers.ValidationError(
            "Un asiento no puede tener débito y crédito simultáneamente; "
            "use dos asientos separados."
        )
    if debito == ZERO and credito == ZERO:
        raise serializers.ValidationError(
            "Un asiento debe tener un valor mayor que 0 en débito o crédito."
        )


def validar_cuenta_imputable(cuenta: PlanCuentas) -> None:
    if not cuenta.activo:
        raise serializers.ValidationError(
            f"La cuenta {cuenta.codigo} está inactiva."
        )
    if not cuenta.es_imputable:
        raise serializers.ValidationError(
            f"La cuenta {cuenta.codigo} no es imputable (no admite movimientos directos)."
        )


def validar_partida_doble(asientos: Iterable[dict] | Iterable[AsientoContable]) -> None:
    """Suma(DB) == Suma(CR) con tolerancia de un centavo."""
    total_db = ZERO
    total_cr = ZERO
    count = 0
    for a in asientos:
        count += 1
        if isinstance(a, AsientoContable):
            total_db += a.debito or ZERO
            total_cr += a.credito or ZERO
        else:
            total_db += Decimal(str(a.get("debito") or "0"))
            total_cr += Decimal(str(a.get("credito") or "0"))
    if count < 2:
        raise serializers.ValidationError(
            "Un comprobante debe tener al menos 2 asientos (partida doble)."
        )
    if abs(total_db - total_cr) > CENTAVO:
        raise serializers.ValidationError(
            f"Partida doble desbalanceada: débitos={total_db} ≠ créditos={total_cr}."
        )


def validar_periodo_abierto(periodo: PeriodoContable) -> None:
    if periodo.estado == EstadoPeriodo.CERRADA:
        raise serializers.ValidationError(
            f"El período {periodo.vigencia}-{periodo.mes:02d} está CERRADO."
        )


def validar_comprobante_editable(estado: str) -> None:
    if estado != EstadoComprobante.BORRADOR:
        raise serializers.ValidationError(
            f"Sólo se pueden modificar comprobantes en estado BORRADOR (actual: {estado})."
        )
