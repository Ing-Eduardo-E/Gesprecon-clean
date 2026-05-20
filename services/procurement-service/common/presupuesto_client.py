"""Cliente HTTP a presupuesto-service para validar CDP/RP.

En tests se monkeypatchea ``validar_cdp`` / ``validar_rp`` para evitar red.
F3.x: añadir circuit breaker + caché local con TTL.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

import httpx
from django.conf import settings

logger = logging.getLogger(__name__)


class PresupuestoIntegrationError(RuntimeError):
    pass


def _get(url: str, *, token: str | None = None) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        r = httpx.get(url, headers=headers, timeout=settings.PRESUPUESTO_TIMEOUT_SECONDS)
        r.raise_for_status()
        return r.json()
    except httpx.HTTPError as exc:
        raise PresupuestoIntegrationError(f"Falló GET {url}: {exc}") from exc


def validar_cdp(cdp_id: uuid.UUID, *, token: str | None = None) -> dict[str, Any]:
    """Confirma existencia + estado del CDP. Devuelve payload del servidor."""
    url = f"{settings.PRESUPUESTO_SERVICE_URL.rstrip('/')}/api/presupuesto/cdp/{cdp_id}/"
    data = _get(url, token=token)
    if data.get("estado") not in ("CERTIFICADO", "ELABORADO"):
        raise PresupuestoIntegrationError(
            f"CDP {cdp_id} en estado {data.get('estado')} no admite contratación."
        )
    return data


def validar_rp(rp_id: uuid.UUID, *, token: str | None = None) -> dict[str, Any]:
    url = f"{settings.PRESUPUESTO_SERVICE_URL.rstrip('/')}/api/presupuesto/rp/{rp_id}/"
    data = _get(url, token=token)
    if data.get("estado") != "EXPEDIDO":
        raise PresupuestoIntegrationError(
            f"RP {rp_id} en estado {data.get('estado')} no admite perfeccionamiento."
        )
    return data
