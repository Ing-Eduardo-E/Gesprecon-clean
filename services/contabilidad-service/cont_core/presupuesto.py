"""Integración mínima con presupuesto-service.

En F3.5.b la integración es mockeable: validamos que `origen_id` sea consistente
con `origen_referencia`. La verificación remota real se delega a F3.5.k.
"""

from __future__ import annotations

import re
import uuid

from rest_framework import serializers

from .models import OrigenReferencia

_REF_PRESUPUESTO = {
    OrigenReferencia.PRESUPUESTO_OP,
    OrigenReferencia.PRESUPUESTO_PP,
    OrigenReferencia.PRESUPUESTO_INGRESO_REC,
    OrigenReferencia.PRESUPUESTO_INGRESO_RECAUD,
}
_UUID_RE = re.compile(r"^[0-9a-fA-F-]{8,}$")


def validar_referencia_externa(origen_referencia: str, origen_id: str) -> None:
    """Si el comprobante referencia presupuesto/nómina/procurement, exige un id."""
    if origen_referencia == OrigenReferencia.MANUAL:
        return
    if not origen_id:
        raise serializers.ValidationError(
            f"`origen_id` es requerido cuando origen_referencia={origen_referencia}."
        )
    if origen_referencia in _REF_PRESUPUESTO:
        # Esperamos UUID (los services emiten UUIDs); aceptamos string equivalente.
        try:
            uuid.UUID(str(origen_id))
        except (ValueError, TypeError) as exc:
            raise serializers.ValidationError(
                f"`origen_id` para {origen_referencia} debe ser un UUID válido."
            ) from exc
