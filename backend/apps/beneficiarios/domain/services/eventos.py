"""
F3.6.5 — Emisión de eventos del módulo Beneficiarios al outbox central.

Topics expuestos:
- beneficiarios.creado.v1
- beneficiarios.actualizado.v1   (solo si hay cambios reales)
- beneficiarios.eliminado.v1
- beneficiarios.activado.v1
- beneficiarios.inactivado.v1
- beneficiarios.importacion_masiva.v1

Payload base estándar::

    {
        "beneficiario_id": int,
        "tenant_id": int,
        "timestamp": ISO-8601,
        "cambios": {campo: [antes, despues]},
    }

La emisión real se difiere a ``transaction.on_commit`` (ver
``apps.comun.services.outbox``). Si la transacción de negocio hace
rollback, el evento NO se persiste.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from django.utils import timezone

from apps.comun.services.outbox import (
    build_dedupe_key,
    emit_outbox_event,
    serialize_for_payload,
)

TOPIC_CREADO = "beneficiarios.creado.v1"
TOPIC_ACTUALIZADO = "beneficiarios.actualizado.v1"
TOPIC_ELIMINADO = "beneficiarios.eliminado.v1"
TOPIC_ACTIVADO = "beneficiarios.activado.v1"
TOPIC_INACTIVADO = "beneficiarios.inactivado.v1"
TOPIC_IMPORTACION = "beneficiarios.importacion_masiva.v1"


# Campos relevantes para detectar cambios materiales (excluye auditoría).
CAMPOS_OBSERVABLES = (
    "tipo_beneficiario",
    "tipo_persona",
    "tipo_identificacion",
    "numero_identificacion",
    "primer_nombre",
    "segundo_nombre",
    "primer_apellido",
    "segundo_apellido",
    "razon_social",
    "direccion",
    "ciudad",
    "departamento",
    "telefono",
    "email",
    "cargo",
    "clase_empleado",
    "fecha_nacimiento",
    "metodo_pago",
    "banco_id",
    "tipo_cuenta",
    "numero_cuenta",
    "estado",
)


def _tenant_de(beneficiario) -> int | None:
    tenant = getattr(beneficiario, "tenant_id", None)
    return int(tenant) if tenant is not None else None


def _payload_base(beneficiario, cambios: Mapping[str, list] | None = None) -> dict:
    return {
        "beneficiario_id": beneficiario.pk,
        "tenant_id": _tenant_de(beneficiario),
        "timestamp": timezone.now().isoformat(),
        "cambios": serialize_for_payload(dict(cambios or {})),
    }


def snapshot_observables(beneficiario) -> dict[str, Any]:
    """Devuelve un dict con los campos observables actuales del beneficiario."""
    snap: dict[str, Any] = {}
    for campo in CAMPOS_OBSERVABLES:
        snap[campo] = getattr(beneficiario, campo, None)
    return snap


def diff_observables(antes: Mapping[str, Any], despues: Mapping[str, Any]) -> dict[str, list]:
    """Devuelve ``{campo: [antes, despues]}`` solo para los que cambiaron."""
    cambios: dict[str, list] = {}
    for campo in CAMPOS_OBSERVABLES:
        a = antes.get(campo)
        b = despues.get(campo)
        if a != b:
            cambios[campo] = [a, b]
    return cambios


# ----------------------------------------------------------------------
# API pública
# ----------------------------------------------------------------------


def emitir_creado(beneficiario) -> None:
    payload = _payload_base(beneficiario, cambios=None)
    payload["snapshot"] = serialize_for_payload(snapshot_observables(beneficiario))
    emit_outbox_event(
        topic=TOPIC_CREADO,
        payload=payload,
        tenant_id=_tenant_de(beneficiario),
        dedupe_key=build_dedupe_key(TOPIC_CREADO, _tenant_de(beneficiario), beneficiario.pk),
    )


def emitir_actualizado(beneficiario, cambios: Mapping[str, list]) -> bool:
    """Emite ``actualizado.v1`` SOLO si ``cambios`` tiene contenido.

    Returns:
        True si se programó la emisión, False si no había cambios reales.
    """
    if not cambios:
        return False
    payload = _payload_base(beneficiario, cambios=cambios)
    emit_outbox_event(
        topic=TOPIC_ACTUALIZADO,
        payload=payload,
        tenant_id=_tenant_de(beneficiario),
        dedupe_key=build_dedupe_key(
            TOPIC_ACTUALIZADO,
            _tenant_de(beneficiario),
            beneficiario.pk,
            sorted(cambios.keys()),
            payload["timestamp"],
        ),
    )
    return True


def emitir_eliminado(beneficiario_snapshot: Mapping[str, Any]) -> None:
    """
    Se emite ANTES del delete (con un snapshot) o DESPUÉS usando datos
    capturados. Recibe un dict para no depender de la instancia DB.
    """
    tenant_id = beneficiario_snapshot.get("tenant_id")
    beneficiario_id = beneficiario_snapshot.get("beneficiario_id")
    payload = {
        "beneficiario_id": beneficiario_id,
        "tenant_id": tenant_id,
        "timestamp": timezone.now().isoformat(),
        "snapshot": serialize_for_payload(beneficiario_snapshot),
    }
    emit_outbox_event(
        topic=TOPIC_ELIMINADO,
        payload=payload,
        tenant_id=tenant_id,
        dedupe_key=build_dedupe_key(TOPIC_ELIMINADO, tenant_id, beneficiario_id),
    )


def emitir_activado(beneficiario) -> None:
    payload = _payload_base(beneficiario, cambios={"estado": ["INACTIVO", "ACTIVO"]})
    emit_outbox_event(
        topic=TOPIC_ACTIVADO,
        payload=payload,
        tenant_id=_tenant_de(beneficiario),
        dedupe_key=build_dedupe_key(
            TOPIC_ACTIVADO,
            _tenant_de(beneficiario),
            beneficiario.pk,
            payload["timestamp"],
        ),
    )


def emitir_inactivado(beneficiario) -> None:
    payload = _payload_base(beneficiario, cambios={"estado": ["ACTIVO", "INACTIVO"]})
    emit_outbox_event(
        topic=TOPIC_INACTIVADO,
        payload=payload,
        tenant_id=_tenant_de(beneficiario),
        dedupe_key=build_dedupe_key(
            TOPIC_INACTIVADO,
            _tenant_de(beneficiario),
            beneficiario.pk,
            payload["timestamp"],
        ),
    )


def emitir_importacion_masiva(*, tenant_id: int, reporte: Mapping[str, Any]) -> None:
    """Emite resumen agregado de una importación Excel."""
    payload = {
        "tenant_id": tenant_id,
        "timestamp": timezone.now().isoformat(),
        "resumen": {
            "total": int(reporte.get("total", 0)),
            "creados": int(reporte.get("creados", 0)),
            "omitidos": int(reporte.get("omitidos", 0)),
            "errores": int(reporte.get("errores", 0)),
            "rolled_back": bool(reporte.get("rolled_back", False)),
        },
    }
    emit_outbox_event(
        topic=TOPIC_IMPORTACION,
        payload=payload,
        tenant_id=tenant_id,
        dedupe_key=build_dedupe_key(
            TOPIC_IMPORTACION,
            tenant_id,
            payload["timestamp"],
            payload["resumen"]["creados"],
            payload["resumen"]["errores"],
        ),
    )


__all__ = [
    "TOPIC_CREADO",
    "TOPIC_ACTUALIZADO",
    "TOPIC_ELIMINADO",
    "TOPIC_ACTIVADO",
    "TOPIC_INACTIVADO",
    "TOPIC_IMPORTACION",
    "CAMPOS_OBSERVABLES",
    "snapshot_observables",
    "diff_observables",
    "emitir_creado",
    "emitir_actualizado",
    "emitir_eliminado",
    "emitir_activado",
    "emitir_inactivado",
    "emitir_importacion_masiva",
]
