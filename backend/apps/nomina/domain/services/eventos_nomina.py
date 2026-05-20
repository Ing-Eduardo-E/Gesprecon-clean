"""
F4.9 — Eventos del módulo Nómina (outbox transaccional).

Emite eventos al outbox central (``apps.comun.services.outbox``) para cada
transición de estado relevante. La inserción ocurre en ``on_commit`` de la
transacción que dispara la operación: si hay rollback, el evento NO persiste.

Topics emitidos:

Empleado:
- ``nomina.empleado.creado.v1``
- ``nomina.empleado.actualizado.v1``   (solo si hay cambios materiales)
- ``nomina.empleado.retirado.v1``
- ``nomina.empleado.reactivado.v1``
- ``nomina.empleado.salario_cambiado.v1``
- ``nomina.empleado.cargo_cambiado.v1``

Periodo:
- ``nomina.periodo.liquidado.v1``
- ``nomina.periodo.pagado.v1``

DIAN:
- ``nomina.dian.documento_emitido.v1``

Idempotencia: ``dedupe_key = build_dedupe_key(topic, tenant_id, objeto_id)``.
Un segundo intento con la misma clave se ignora silenciosamente.
"""
from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Topics
# ---------------------------------------------------------------------------

TOPIC_EMPLEADO_CREADO = "nomina.empleado.creado.v1"
TOPIC_EMPLEADO_ACTUALIZADO = "nomina.empleado.actualizado.v1"
TOPIC_EMPLEADO_RETIRADO = "nomina.empleado.retirado.v1"
TOPIC_EMPLEADO_REACTIVADO = "nomina.empleado.reactivado.v1"
TOPIC_EMPLEADO_SALARIO_CAMBIADO = "nomina.empleado.salario_cambiado.v1"
TOPIC_EMPLEADO_CARGO_CAMBIADO = "nomina.empleado.cargo_cambiado.v1"
TOPIC_PERIODO_LIQUIDADO = "nomina.periodo.liquidado.v1"
TOPIC_PERIODO_PAGADO = "nomina.periodo.pagado.v1"
TOPIC_DIAN_DOCUMENTO_EMITIDO = "nomina.dian.documento_emitido.v1"


# ---------------------------------------------------------------------------
# Campos observables del Empleado
# ---------------------------------------------------------------------------

# Solo campos *propios* del Empleado. Los datos personales viven como
# ``@property`` que delegan en Beneficiario y no se incluyen aquí: para esos
# cambios ya existe ``beneficiarios.actualizado.v1``.
CAMPOS_OBSERVABLES_EMPLEADO: tuple[str, ...] = (
    "codigo",
    "cargo",
    "area",
    "tipo_asignacion_cc",
    "centro_costo_id",
    "tipo_contrato",
    "tipo_salario",
    "fecha_ingreso",
    "fecha_retiro",
    "salario_base",
    "subsidio_transporte",
    "subsidio_alimentacion",
    "auxilio_conectividad",
    "eps_id",
    "fondo_pension_id",
    "fondo_cesantias_id",
    "caja_compensacion_id",
    "arl_id",
    "clase_riesgo_arl",
    "tipo_cotizante_pila",
    "banco_id",
    "tipo_cuenta",
    "numero_cuenta",
    "estado",
    "es_salario_integral",
    "alto_riesgo_pension",
    "tiene_horas_extras",
)


def snapshot_observables_empleado(empleado) -> dict[str, Any]:
    """Snapshot de los campos observables del Empleado."""
    return {campo: getattr(empleado, campo, None) for campo in CAMPOS_OBSERVABLES_EMPLEADO}


def diff_observables_empleado(
    antes: Mapping[str, Any],
    despues: Mapping[str, Any],
) -> dict[str, list]:
    """Devuelve ``{campo: [antes, despues]}`` solo para los que cambiaron."""
    cambios: dict[str, list] = {}
    for campo in CAMPOS_OBSERVABLES_EMPLEADO:
        a = antes.get(campo)
        b = despues.get(campo)
        if a != b:
            cambios[campo] = [a, b]
    return cambios


def _tenant_de(empleado) -> int | None:
    tenant = getattr(empleado, "tenant_id", None)
    if tenant is None:
        empresa_id = getattr(empleado, "empresa_id", None)
        return int(empresa_id) if empresa_id is not None else None
    return int(tenant)


# ---------------------------------------------------------------------------
# Emisión real — F4.9: llama a emit_outbox_event dentro de on_commit.
# Los imports de outbox son diferidos para evitar ciclos en el arranque.
# ---------------------------------------------------------------------------

def emitir_empleado_creado(empleado) -> None:
    from apps.comun.services.outbox import build_dedupe_key, emit_outbox_event
    tenant_id = _tenant_de(empleado)
    empleado_id = getattr(empleado, "pk", None)
    emit_outbox_event(
        topic=TOPIC_EMPLEADO_CREADO,
        payload={
            "empleado_id": empleado_id,
            "empresa_id": tenant_id,
            "snapshot": snapshot_observables_empleado(empleado),
        },
        tenant_id=tenant_id,
        dedupe_key=build_dedupe_key(TOPIC_EMPLEADO_CREADO, tenant_id, empleado_id),
    )


def emitir_empleado_actualizado(empleado, cambios: Mapping[str, list]) -> bool:
    if not cambios:
        return False
    from apps.comun.services.outbox import build_dedupe_key, emit_outbox_event
    tenant_id = _tenant_de(empleado)
    empleado_id = getattr(empleado, "pk", None)
    emit_outbox_event(
        topic=TOPIC_EMPLEADO_ACTUALIZADO,
        payload={
            "empleado_id": empleado_id,
            "empresa_id": tenant_id,
            "cambios": dict(cambios),
        },
        tenant_id=tenant_id,
        dedupe_key=build_dedupe_key(TOPIC_EMPLEADO_ACTUALIZADO, tenant_id, empleado_id),
    )
    return True


def emitir_empleado_retirado(empleado, *, motivo: str | None = None) -> None:
    from apps.comun.services.outbox import build_dedupe_key, emit_outbox_event
    tenant_id = _tenant_de(empleado)
    empleado_id = getattr(empleado, "pk", None)
    emit_outbox_event(
        topic=TOPIC_EMPLEADO_RETIRADO,
        payload={
            "empleado_id": empleado_id,
            "empresa_id": tenant_id,
            "fecha_retiro": getattr(empleado, "fecha_retiro", None),
            "motivo": motivo,
        },
        tenant_id=tenant_id,
        dedupe_key=build_dedupe_key(TOPIC_EMPLEADO_RETIRADO, tenant_id, empleado_id),
    )


def emitir_empleado_reactivado(empleado) -> None:
    from apps.comun.services.outbox import build_dedupe_key, emit_outbox_event
    tenant_id = _tenant_de(empleado)
    empleado_id = getattr(empleado, "pk", None)
    emit_outbox_event(
        topic=TOPIC_EMPLEADO_REACTIVADO,
        payload={
            "empleado_id": empleado_id,
            "empresa_id": tenant_id,
        },
        tenant_id=tenant_id,
        dedupe_key=build_dedupe_key(TOPIC_EMPLEADO_REACTIVADO, tenant_id, empleado_id),
    )


def emitir_empleado_salario_cambiado(empleado, *, anterior, nuevo, fecha_efectiva) -> None:
    from apps.comun.services.outbox import build_dedupe_key, emit_outbox_event
    tenant_id = _tenant_de(empleado)
    empleado_id = getattr(empleado, "pk", None)
    emit_outbox_event(
        topic=TOPIC_EMPLEADO_SALARIO_CAMBIADO,
        payload={
            "empleado_id": empleado_id,
            "empresa_id": tenant_id,
            "anterior": anterior,
            "nuevo": nuevo,
            "fecha_efectiva": fecha_efectiva,
        },
        tenant_id=tenant_id,
        dedupe_key=build_dedupe_key(TOPIC_EMPLEADO_SALARIO_CAMBIADO, tenant_id, empleado_id),
    )


def emitir_empleado_cargo_cambiado(empleado, *, anterior, nuevo, fecha_efectiva) -> None:
    from apps.comun.services.outbox import build_dedupe_key, emit_outbox_event
    tenant_id = _tenant_de(empleado)
    empleado_id = getattr(empleado, "pk", None)
    emit_outbox_event(
        topic=TOPIC_EMPLEADO_CARGO_CAMBIADO,
        payload={
            "empleado_id": empleado_id,
            "empresa_id": tenant_id,
            "anterior": anterior,
            "nuevo": nuevo,
            "fecha_efectiva": fecha_efectiva,
        },
        tenant_id=tenant_id,
        dedupe_key=build_dedupe_key(TOPIC_EMPLEADO_CARGO_CAMBIADO, tenant_id, empleado_id),
    )


def emitir_periodo_liquidado(
    *,
    empresa_id: int,
    periodo_id: int,
    anio: int,
    mes: int,
    tipo_periodo: str,
) -> None:
    """Emite evento cuando un periodo de nómina es liquidado (calculado/cerrado)."""
    from apps.comun.services.outbox import build_dedupe_key, emit_outbox_event
    emit_outbox_event(
        topic=TOPIC_PERIODO_LIQUIDADO,
        payload={
            "periodo_id": periodo_id,
            "empresa_id": empresa_id,
            "anio": anio,
            "mes": mes,
            "tipo_periodo": tipo_periodo,
        },
        tenant_id=empresa_id,
        dedupe_key=build_dedupe_key(TOPIC_PERIODO_LIQUIDADO, empresa_id, periodo_id),
    )


def emitir_periodo_pagado(
    *,
    empresa_id: int,
    periodo_id: int,
    anio: int,
    mes: int,
    tipo_periodo: str,
) -> None:
    """Emite evento cuando un periodo de nómina es pagado."""
    from apps.comun.services.outbox import build_dedupe_key, emit_outbox_event
    emit_outbox_event(
        topic=TOPIC_PERIODO_PAGADO,
        payload={
            "periodo_id": periodo_id,
            "empresa_id": empresa_id,
            "anio": anio,
            "mes": mes,
            "tipo_periodo": tipo_periodo,
        },
        tenant_id=empresa_id,
        dedupe_key=build_dedupe_key(TOPIC_PERIODO_PAGADO, empresa_id, periodo_id),
    )


def emitir_dian_documento_emitido(
    *,
    empresa_id: int,
    documento_id: int,
    cune: str | None,
    tipo_documento: str,
    numero: str,
) -> None:
    """Emite evento cuando un documento nómina electrónica es enviado y aceptado por DIAN."""
    from apps.comun.services.outbox import build_dedupe_key, emit_outbox_event
    emit_outbox_event(
        topic=TOPIC_DIAN_DOCUMENTO_EMITIDO,
        payload={
            "documento_id": documento_id,
            "empresa_id": empresa_id,
            "cune": cune,
            "tipo_documento": tipo_documento,
            "numero": numero,
        },
        tenant_id=empresa_id,
        dedupe_key=build_dedupe_key(TOPIC_DIAN_DOCUMENTO_EMITIDO, empresa_id, documento_id),
    )


__all__ = [
    # topics — empleado
    "TOPIC_EMPLEADO_CREADO",
    "TOPIC_EMPLEADO_ACTUALIZADO",
    "TOPIC_EMPLEADO_RETIRADO",
    "TOPIC_EMPLEADO_REACTIVADO",
    "TOPIC_EMPLEADO_SALARIO_CAMBIADO",
    "TOPIC_EMPLEADO_CARGO_CAMBIADO",
    # topics — periodo
    "TOPIC_PERIODO_LIQUIDADO",
    "TOPIC_PERIODO_PAGADO",
    # topics — DIAN
    "TOPIC_DIAN_DOCUMENTO_EMITIDO",
    # observables
    "CAMPOS_OBSERVABLES_EMPLEADO",
    "snapshot_observables_empleado",
    "diff_observables_empleado",
    # emisores — empleado
    "emitir_empleado_creado",
    "emitir_empleado_actualizado",
    "emitir_empleado_retirado",
    "emitir_empleado_reactivado",
    "emitir_empleado_salario_cambiado",
    "emitir_empleado_cargo_cambiado",
    # emisores — periodo
    "emitir_periodo_liquidado",
    "emitir_periodo_pagado",
    # emisores — DIAN
    "emitir_dian_documento_emitido",
]
