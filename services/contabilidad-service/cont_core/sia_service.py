"""Servicios SIA (Contraloría) — F3.5.i.

Formatos:
- F01: Balance General resumido — clases 1, 2, 3.
- F03: Estado de Resultados resumido — clases 4, 5, 6.
- F06A: Ejecución presupuestal contable — agregados OP/PP/Ingresos.

CSV delimitado por `;`, encabezado oficial + filas, orden determinista.
Determinista ⇒ mismo input produce el mismo CSV byte-a-byte y mismo hash.
"""

from __future__ import annotations

import hashlib
import io
from decimal import Decimal
from typing import Iterable

from django.db.models import Sum

from .models import (
    ComprobanteContable,
    EstadoComprobante,
    LibroMayor,
    OrigenReferencia,
    PlanCuentas,
)

ZERO = Decimal("0.00")
DELIM = ";"


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _to_csv(headers: list[str], filas: Iterable[list]) -> bytes:
    buf = io.StringIO()
    buf.write(DELIM.join(headers) + "\n")
    for fila in filas:
        buf.write(DELIM.join(str(c) for c in fila) + "\n")
    return buf.getvalue().encode("utf-8")


def _saldos_por_clase(tenant_id, vigencia: int, mes_hasta: int, clases: Iterable[str]) -> dict:
    """Devuelve {clase: {'codigo': str, 'nombre': str, 'saldo': Decimal}[]}."""
    cuentas = {
        c.id: c for c in PlanCuentas.objects.filter(tenant_id=tenant_id)
    }
    mayor = LibroMayor.objects.filter(
        tenant_id=tenant_id, vigencia=vigencia, mes__lte=mes_hasta,
    ).values("cuenta_id").annotate(
        d=Sum("debitos"), c=Sum("creditos"),
    )
    saldos: dict = {clase: [] for clase in clases}
    for row in mayor:
        cuenta = cuentas.get(row["cuenta_id"])
        if cuenta is None:
            continue
        clase = cuenta.codigo[:1] if cuenta.codigo else ""
        if clase not in saldos:
            continue
        saldo = (row["d"] or ZERO) - (row["c"] or ZERO)
        saldos[clase].append({
            "codigo": cuenta.codigo,
            "nombre": cuenta.nombre,
            "saldo": saldo,
        })
    for clase in saldos:
        saldos[clase].sort(key=lambda f: f["codigo"])
    return saldos


# ----------------------------------------------------------------------
# F01 — Balance General resumido
# ----------------------------------------------------------------------


class SIAF01Service:
    HEADERS = ["clase", "codigo", "nombre", "saldo"]

    @classmethod
    def generar(cls, *, tenant_id, vigencia: int, mes: int = 12) -> tuple[bytes, str]:
        saldos = _saldos_por_clase(tenant_id, vigencia, mes, ("1", "2", "3"))
        filas = []
        for clase in ("1", "2", "3"):
            for r in saldos[clase]:
                filas.append([clase, r["codigo"], r["nombre"], f"{r['saldo']:.2f}"])
        contenido = _to_csv(cls.HEADERS, filas)
        return contenido, _sha256(contenido)


# ----------------------------------------------------------------------
# F03 — Estado de Resultados resumido
# ----------------------------------------------------------------------


class SIAF03Service:
    HEADERS = ["clase", "codigo", "nombre", "saldo"]

    @classmethod
    def generar(cls, *, tenant_id, vigencia: int, mes: int = 12) -> tuple[bytes, str]:
        saldos = _saldos_por_clase(tenant_id, vigencia, mes, ("4", "5", "6"))
        filas = []
        for clase in ("4", "5", "6"):
            for r in saldos[clase]:
                filas.append([clase, r["codigo"], r["nombre"], f"{r['saldo']:.2f}"])
        contenido = _to_csv(cls.HEADERS, filas)
        return contenido, _sha256(contenido)


# ----------------------------------------------------------------------
# F06A — Ejecución presupuestal contable
# ----------------------------------------------------------------------


class SIAF06AService:
    """Agrega por origen_referencia los comprobantes contabilizados.

    Devuelve totales de:
    - OP causadas
    - PP pagadas
    - Ingresos reconocidos
    - Ingresos recaudados
    """

    HEADERS = ["concepto", "cantidad_comprobantes", "total_debito", "total_credito"]

    ORIGENES = (
        ("OP_CAUSADA", OrigenReferencia.PRESUPUESTO_OP),
        ("PP_PAGADA", OrigenReferencia.PRESUPUESTO_PP),
        ("INGRESO_RECONOCIDO", OrigenReferencia.PRESUPUESTO_INGRESO_REC),
        ("INGRESO_RECAUDADO", OrigenReferencia.PRESUPUESTO_INGRESO_RECAUD),
    )

    @classmethod
    def generar(cls, *, tenant_id, vigencia: int, mes: int = 12) -> tuple[bytes, str]:
        filas = []
        for concepto, origen in cls.ORIGENES:
            qs = ComprobanteContable.objects.filter(
                tenant_id=tenant_id,
                vigencia=vigencia,
                mes__lte=mes,
                origen_referencia=origen,
                estado=EstadoComprobante.CONTABILIZADO,
            )
            cantidad = qs.count()
            total_db = ZERO
            total_cr = ZERO
            for comprobante in qs.prefetch_related("asientos"):
                for asiento in comprobante.asientos.all():
                    total_db += asiento.debito or ZERO
                    total_cr += asiento.credito or ZERO
            filas.append([
                concepto,
                str(cantidad),
                f"{total_db:.2f}",
                f"{total_cr:.2f}",
            ])
        contenido = _to_csv(cls.HEADERS, filas)
        return contenido, _sha256(contenido)
