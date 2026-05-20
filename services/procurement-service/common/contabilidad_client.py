"""Stub HTTP client → contabilidad-service (F3.5 todavía no existe).

Cuando un contrato se perfecciona o se paga, se debe crear un comprobante
contable. En F3.4 el cliente es un stub que solo loguea y devuelve un id
ficticio; en F3.5 se reemplaza por una llamada httpx real.
"""

from __future__ import annotations

import logging
import uuid
from decimal import Decimal
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)


class ContabilidadIntegrationError(RuntimeError):
    """Error de integración con contabilidad-service."""


def crear_comprobante_egreso(
    *,
    tenant_id: uuid.UUID,
    contrato_id: uuid.UUID,
    valor: Decimal,
    concepto: str,
    token: str | None = None,
) -> dict[str, Any]:
    """Stub F3.4 — devuelve un comprobante ficticio.

    F3.5: ``httpx.post(f"{CONTABILIDAD_URL}/api/contabilidad/comprobantes/")``.
    """
    enabled = getattr(settings, "CONTABILIDAD_SERVICE_ENABLED", False)
    if enabled:
        raise ContabilidadIntegrationError(
            "contabilidad-service flag activado pero cliente no implementado."
        )
    comprobante_id = uuid.uuid4()
    logger.debug(
        "STUB crear_comprobante_egreso tenant=%s contrato=%s valor=%s -> %s",
        tenant_id, contrato_id, valor, comprobante_id,
    )
    return {
        "id": str(comprobante_id),
        "contrato_id": str(contrato_id),
        "valor": str(valor),
        "concepto": concepto,
        "estado": "REGISTRADO",
    }
