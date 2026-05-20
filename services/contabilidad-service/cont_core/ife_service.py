"""IFE — Informe Financiero Estandarizado trimestral (F3.5.j).

Construye un JSON determinista basado en los EEFF (Balance, ECPN, EFE,
Notas) de la vigencia/trimestre solicitado.

Determinismo:
- ``Decimal`` → string con dos decimales (``f"{val:.2f}"``).
- ``json.dumps(payload, sort_keys=True, separators=(",", ":"))``.
- Mismo input ⇒ mismo JSON byte-a-byte ⇒ mismo SHA-256.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from decimal import Decimal

from .eeff_service import (
    BalanceComprobacionService,
    ECPNService,
    EFEService,
    NotasEstadosFinancierosService,
    ParametrizacionEntidadService,
)


def _trimestre_a_mes(trimestre: int) -> int:
    if trimestre < 1 or trimestre > 4:
        raise ValueError(f"Trimestre fuera de rango: {trimestre}")
    return trimestre * 3


def _normaliza(valor):
    if isinstance(valor, Decimal):
        return f"{valor:.2f}"
    if isinstance(valor, uuid.UUID):
        return str(valor)
    if isinstance(valor, dict):
        return {k: _normaliza(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_normaliza(v) for v in valor]
    return valor


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


class IFEService:
    """Genera el IFE trimestral a partir de los EEFF."""

    @classmethod
    def generar(
        cls, *, tenant_id, vigencia: int, trimestre: int
    ) -> tuple[bytes, str, dict]:
        mes = _trimestre_a_mes(trimestre)

        balance = BalanceComprobacionService.generar(
            tenant_id=tenant_id, vigencia=vigencia, mes=mes,
        )
        ecpn = ECPNService.generar(tenant_id=tenant_id, vigencia=vigencia)
        efe = EFEService.generar(
            tenant_id=tenant_id, vigencia=vigencia, metodo="DIRECTO",
        )
        notas = NotasEstadosFinancierosService.listar_arbol(
            tenant_id=tenant_id, vigencia=vigencia,
        )
        marco = ParametrizacionEntidadService.marco_normativo(tenant_id)

        payload = {
            "tenant_id": str(tenant_id),
            "vigencia": vigencia,
            "trimestre": trimestre,
            "marco_normativo": marco,
            "balance": balance,
            "ecpn": ecpn,
            "efe": efe,
            "notas": notas,
        }
        payload = _normaliza(payload)

        contenido = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
            default=str,
        ).encode("utf-8")
        return contenido, _sha256(contenido), payload
