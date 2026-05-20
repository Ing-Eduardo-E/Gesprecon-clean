"""
Servicio de dominio: aplicar movimientos de modificación presupuestal.

Centraliza la mutación de `presupuesto_actual` de un rubro según el
`TipoMovimiento` definido en `domain/value_objects/estados_modificacion.py`.
Reemplaza las dos copias divergentes que existían en
`crear_solicitud_use_case._actualizar_presupuesto_rubros` y
`ejecutar_modificacion_use_case.execute`.

Invariante preservada (igual que `saldos_rubro_service`):
    disponible = presupuesto_actual - ejecutado - cdps_certificados

Bugs corregidos al centralizar:
1. `crear_solicitud_use_case` calculaba `disponible = presupuesto_actual -
   ejecutado` (sin restar `cdps_certificados`). Eso violaba la invariante.
2. `ejecutar_modificacion_use_case` hacía `disponible +=/-= monto` sin
   recalcular desde la invariante, perpetuando cualquier drift previo.

Como en `saldos_rubro_service`, las funciones son puras: NO hacen `save()`.
El caller controla la transacción y los `update_fields`.
"""
from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from rest_framework.exceptions import ValidationError

from apps.presupuestal.domain.services import saldos_rubro_service
from apps.presupuestal.domain.value_objects.estados_modificacion import TipoMovimiento

if TYPE_CHECKING:  # pragma: no cover
    from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal


# Movimientos que incrementan el presupuesto del rubro
MOVIMIENTOS_AUMENTO = (TipoMovimiento.AUMENTO, TipoMovimiento.CREDITO)
# Movimientos que decrementan el presupuesto del rubro
MOVIMIENTOS_DISMINUCION = (TipoMovimiento.DISMINUCION, TipoMovimiento.CONTRACREDITO)
# Movimientos que NO modifican `presupuesto_actual` (solo congelan recursos
# en una tabla auxiliar de aplazamientos)
MOVIMIENTOS_SIN_MUTACION = (TipoMovimiento.APLAZAMIENTO, TipoMovimiento.DESAPLAZAMIENTO)

UPDATE_FIELDS_MODIFICACION = ['presupuesto_actual', 'disponible', 'updated_at']


def aplicar_movimiento(
    rubro: 'RubroPresupuestal',
    tipo_movimiento: str,
    monto: Decimal,
    *,
    validar_saldo_para_disminucion: bool = True,
) -> bool:
    """
    Aplica un movimiento de modificación sobre `rubro.presupuesto_actual` y
    recalcula `rubro.disponible` preservando la invariante presupuestal.

    Args:
        rubro: Instancia de RubroPresupuestal (ya bloqueada con
            `select_for_update()` por el caller dentro de `transaction.atomic()`).
        tipo_movimiento: Valor de `TipoMovimiento` (string).
        monto: Decimal positivo a aplicar.
        validar_saldo_para_disminucion: Si True, lanza `ValidationError` cuando
            una disminución dejaría el rubro sin saldo disponible. Útil al
            EJECUTAR la modificación; en CREAR la solicitud se valida antes.

    Returns:
        True si se mutó el rubro, False si el movimiento es de aplazamiento
        (que no toca `presupuesto_actual`).

    Raises:
        ValidationError: si el tipo es desconocido o si una disminución
            sobrepasa el disponible (cuando `validar_saldo_para_disminucion`).
    """
    if tipo_movimiento in MOVIMIENTOS_SIN_MUTACION:
        return False

    monto = saldos_rubro_service._q(monto)

    if tipo_movimiento in MOVIMIENTOS_AUMENTO:
        rubro.presupuesto_actual = saldos_rubro_service._q(
            rubro.presupuesto_actual + monto
        )
    elif tipo_movimiento in MOVIMIENTOS_DISMINUCION:
        if validar_saldo_para_disminucion:
            disponible_real = (
                rubro.presupuesto_actual - rubro.ejecutado - rubro.cdps_certificados
            )
            if disponible_real < monto:
                raise ValidationError(
                    f'Rubro {rubro.codigo_completo} no tiene saldo disponible '
                    f'suficiente. Disponible: {disponible_real}, Requerido: {monto}'
                )
        rubro.presupuesto_actual = saldos_rubro_service._q(
            rubro.presupuesto_actual - monto
        )
    else:
        raise ValidationError(
            f'Tipo de movimiento no reconocido: {tipo_movimiento}'
        )

    # Recalcular disponible con la invariante completa
    # (presupuesto_actual - ejecutado - cdps_certificados).
    saldos_rubro_service.recalcular_disponible(rubro)
    return True
