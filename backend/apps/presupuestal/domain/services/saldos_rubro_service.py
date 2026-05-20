"""
Servicio de dominio: mutaciones de saldos de Rubros Presupuestales.

Centraliza las reglas de negocio para reservar, liberar, comprometer y liberar
saldos sobre el modelo `RubroPresupuestal`. Reemplaza las copias dispersas que
existían en `CertificadoDisponibilidadPresupuestal.certificar/anular` y
`RegistroPresupuestal.expedir/anular`.

Invariante única del rubro:
    disponible = presupuesto_actual - ejecutado - cdps_certificados

Reglas:
- Todas las mutaciones de saldos se hacen sobre instancias bloqueadas con
  `select_for_update()` (responsabilidad del caller dentro de `transaction.atomic()`).
- Todos los valores se redondean a 2 decimales con `ROUND_HALF_UP`.
- Si una operación dejara `cdps_certificados` negativo (por desfase de redondeo
  o anulación inconsistente), se hace clamp a 0.

Estas funciones NO tocan el ORM más allá de los campos del rubro pasado por
parámetro y NO hacen `save()`: el caller decide cuándo persistir y con qué
`update_fields`. Esto las hace fáciles de probar sin BD.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import TYPE_CHECKING

from django.core.exceptions import ValidationError

if TYPE_CHECKING:  # pragma: no cover
    from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal


CENTAVO = Decimal('0.01')
CERO = Decimal('0.00')


def _q(valor: Decimal) -> Decimal:
    """Cuantiza un Decimal a 2 decimales con redondeo financiero."""
    return Decimal(valor).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def recalcular_disponible(rubro: 'RubroPresupuestal') -> None:
    """Recalcula `rubro.disponible` aplicando la invariante del rubro."""
    rubro.disponible = _q(
        rubro.presupuesto_actual - rubro.ejecutado - rubro.cdps_certificados
    )


def validar_disponibilidad(rubro: 'RubroPresupuestal', valor_solicitado: Decimal) -> None:
    """
    Verifica que el rubro tenga saldo suficiente para reservar `valor_solicitado`.

    Lanza `ValidationError` con detalle del desglose si no hay disponibilidad.
    """
    disponible_real = (
        rubro.presupuesto_actual - rubro.ejecutado - rubro.cdps_certificados
    )
    if disponible_real < valor_solicitado:
        raise ValidationError(
            f'Saldo insuficiente en rubro {rubro.codigo_completo}. '
            f'Presupuesto Actual: ${rubro.presupuesto_actual:,.2f}, '
            f'Ejecutado (RPs): ${rubro.ejecutado:,.2f}, '
            f'CDPs Certificados: ${rubro.cdps_certificados:,.2f}, '
            f'Disponible: ${disponible_real:,.2f}, '
            f'Solicitado: ${valor_solicitado:,.2f}'
        )


def reservar_cdp(rubro: 'RubroPresupuestal', valor: Decimal) -> None:
    """
    Reserva saldo en el rubro al certificar un CDP.

    Efectos: incrementa `cdps_certificados` y recalcula `disponible`.
    El caller debe haber validado disponibilidad previamente.
    """
    rubro.cdps_certificados = _q(rubro.cdps_certificados + valor)
    recalcular_disponible(rubro)


def liberar_cdp(rubro: 'RubroPresupuestal', valor: Decimal) -> None:
    """
    Libera saldo del rubro al anular un CDP que estaba CERTIFICADO.

    Efectos: decrementa `cdps_certificados` (clamp a 0) y recalcula `disponible`.
    """
    rubro.cdps_certificados = _q(rubro.cdps_certificados - valor)
    if rubro.cdps_certificados < CERO:
        rubro.cdps_certificados = CERO
    recalcular_disponible(rubro)


def comprometer_rp(rubro: 'RubroPresupuestal', valor: Decimal) -> None:
    """
    Compromete saldo al expedir un RP.

    El compromiso transfiere el valor de `cdps_certificados` (reserva) a
    `ejecutado` (ya comprometido contra un contrato/acto).

    Efectos: ejecutado +=, cdps_certificados -= (clamp a 0), recalcula disponible.
    """
    rubro.ejecutado = _q(rubro.ejecutado + valor)
    rubro.cdps_certificados = _q(rubro.cdps_certificados - valor)
    if rubro.cdps_certificados < CERO:
        rubro.cdps_certificados = CERO
    recalcular_disponible(rubro)


def liberar_rp(rubro: 'RubroPresupuestal', valor: Decimal) -> None:
    """
    Libera el compromiso al anular un RP que estaba EXPEDIDO.

    Devuelve el valor de `ejecutado` a `cdps_certificados` (la reserva original
    del CDP queda nuevamente vigente).

    Efectos: ejecutado -=, cdps_certificados +=, recalcula disponible.
    """
    rubro.ejecutado = _q(rubro.ejecutado - valor)
    rubro.cdps_certificados = _q(rubro.cdps_certificados + valor)
    recalcular_disponible(rubro)


# Campos que típicamente se actualizan tras estas operaciones.
# El caller los pasa a `save(update_fields=...)` para evitar reescrituras
# innecesarias y reducir el riesgo de race conditions sobre otros campos.
UPDATE_FIELDS_SALDO = ['ejecutado', 'cdps_certificados', 'disponible', 'updated_at']
