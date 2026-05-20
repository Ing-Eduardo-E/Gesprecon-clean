"""Stub HTTP client → beneficiarios-service (F3.6 todavía no existe).

En F3.4 se deja contrato de interfaz para que use_cases lo invoque y los
tests puedan monkeypatchearlo. Al integrarse el servicio real (F3.6) basta
con reemplazar el cuerpo de las funciones por llamadas httpx reales.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)


class BeneficiariosIntegrationError(RuntimeError):
    """Error de integración con beneficiarios-service."""


def obtener_tercero(
    tercero_id: uuid.UUID, *, token: str | None = None,
) -> dict[str, Any]:
    """Stub F3.4 — retorna payload mínimo simulando un tercero válido.

    F3.6: cambiar por ``httpx.get(f"{BENEFICIARIOS_URL}/api/terceros/{id}/")``.
    """
    enabled = getattr(settings, "BENEFICIARIOS_SERVICE_ENABLED", False)
    if enabled:
        raise BeneficiariosIntegrationError(
            f"beneficiarios-service flag activado pero cliente no implementado "
            f"(tercero_id={tercero_id})."
        )
    logger.debug("STUB obtener_tercero %s", tercero_id)
    return {
        "id": str(tercero_id),
        "tipo": "PERSONA_NATURAL",
        "documento": "STUB-000",
        "nombre": "Tercero stub F3.4",
        "estado": "ACTIVO",
    }


def validar_contratista(
    tercero_id: uuid.UUID, *, token: str | None = None,
) -> bool:
    """Stub F3.4 — valida elegibilidad como contratista (Ley 80, Art. 8).

    En F3.6 chequea: inhabilidades, RUP vigente, capacidad jurídica, etc.
    """
    data = obtener_tercero(tercero_id, token=token)
    return data.get("estado") == "ACTIVO"
