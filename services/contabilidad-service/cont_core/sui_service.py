"""Servicios SUI (SSPD) — F3.5.i.

Formularios:
- FC01: Información financiera básica
- FC03: Balance General
- FC04: Estado de Resultados
- FC09: Detalle por servicio
- FC15: Indicadores financieros

Cada formulario:
1. Obtiene la taxonomía SUI del tenant filtrada por `formulario=FC0X`.
2. Para cada código:
   - Lee los mapeos `MapeoTaxonomiaSUI` asociados.
   - Suma saldos del Libro Mayor para las cuentas mapeadas.
   - Aplica factor y signo_invertido del mapeo.
   - Aplica regla JSON si existe (filtros: centro_costo, tercero_id).
3. Devuelve CSV `;` ordenado por `codigo_sui`.
"""

from __future__ import annotations

import hashlib
import io
from decimal import Decimal
from typing import Iterable

from django.db.models import Sum

from .models import (
    LibroDiario,
    LibroMayor,
    MapeoTaxonomiaSUI,
    TaxonomiaSUI,
    TipoValorSUI,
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


def _formatea_valor(valor: Decimal | int | str, tipo: str) -> str:
    if tipo == TipoValorSUI.MONTO:
        return f"{Decimal(str(valor)):.2f}"
    if tipo == TipoValorSUI.CANTIDAD:
        return str(int(Decimal(str(valor))))
    return str(valor)


def _aplica_regla(regla_expresion: dict | None, mayor_qs):
    """Aplica filtros JSON simples del campo `regla.expresion`.

    Soportado:
    - {"centro_costo": "<uuid>"}  → filtra Diario por centro_costo_id
    - {"tercero_id": "<uuid>"}    → filtra Diario por tercero_id
    """
    if not regla_expresion:
        return mayor_qs, None
    # Las reglas requieren agregar via LibroDiario porque LibroMayor no
    # almacena tercero/centro. Indicamos al caller que use el Diario.
    return None, regla_expresion


def _saldo_para_mapeo(
    tenant_id, vigencia: int, mes: int, mapeo: MapeoTaxonomiaSUI,
) -> Decimal:
    regla_expr = mapeo.regla.expresion if mapeo.regla_id else None
    if regla_expr:
        qs = LibroDiario.objects.filter(
            tenant_id=tenant_id,
            vigencia=vigencia, mes__lte=mes,
            cuenta_id=mapeo.cuenta_puc_id,
        )
        if "centro_costo" in regla_expr and regla_expr["centro_costo"]:
            qs = qs.filter(centro_costo_id=regla_expr["centro_costo"])
        if "tercero_id" in regla_expr and regla_expr["tercero_id"]:
            qs = qs.filter(tercero_id=regla_expr["tercero_id"])
        agg = qs.aggregate(d=Sum("debito"), c=Sum("credito"))
        saldo = (agg["d"] or ZERO) - (agg["c"] or ZERO)
    else:
        agg = LibroMayor.objects.filter(
            tenant_id=tenant_id, vigencia=vigencia, mes__lte=mes,
            cuenta_id=mapeo.cuenta_puc_id,
        ).aggregate(d=Sum("debitos"), c=Sum("creditos"))
        saldo = (agg["d"] or ZERO) - (agg["c"] or ZERO)

    saldo = saldo * (mapeo.factor or Decimal("1"))
    if mapeo.signo_invertido:
        saldo = -saldo
    return saldo


def _generar_formulario(
    formulario_codigo: str, *, tenant_id, vigencia: int, mes: int,
) -> tuple[bytes, str]:
    taxonomia = list(
        TaxonomiaSUI.objects.filter(
            tenant_id=tenant_id, formulario=formulario_codigo, activo=True,
        ).order_by("codigo_sui")
    )
    headers = ["codigo_sui", "descripcion", "tipo_valor", "valor"]
    filas = []
    for tax in taxonomia:
        mapeos = (
            MapeoTaxonomiaSUI.objects
            .filter(tenant_id=tenant_id, codigo_sui=tax)
            .select_related("regla")
        )
        if tax.tipo_valor == TipoValorSUI.MONTO:
            total = ZERO
            for m in mapeos:
                total += _saldo_para_mapeo(tenant_id, vigencia, mes, m)
            valor = _formatea_valor(total, tax.tipo_valor)
        elif tax.tipo_valor == TipoValorSUI.CANTIDAD:
            total = sum(
                int(_saldo_para_mapeo(tenant_id, vigencia, mes, m))
                for m in mapeos
            ) or 0
            valor = _formatea_valor(total, tax.tipo_valor)
        else:  # TEXTO
            valor = tax.descripcion
        filas.append([tax.codigo_sui, tax.descripcion, tax.tipo_valor, valor])

    contenido = _to_csv(headers, filas)
    return contenido, _sha256(contenido)


# ----------------------------------------------------------------------
# Formularios concretos
# ----------------------------------------------------------------------


class _BaseSUIService:
    FORMULARIO = ""

    @classmethod
    def generar(cls, *, tenant_id, vigencia: int, mes: int = 12) -> tuple[bytes, str]:
        return _generar_formulario(
            cls.FORMULARIO, tenant_id=tenant_id, vigencia=vigencia, mes=mes,
        )


class SUIFC01Service(_BaseSUIService):
    FORMULARIO = "FC01"


class SUIFC03Service(_BaseSUIService):
    FORMULARIO = "FC03"


class SUIFC04Service(_BaseSUIService):
    FORMULARIO = "FC04"


class SUIFC09Service(_BaseSUIService):
    FORMULARIO = "FC09"


class SUIFC15Service(_BaseSUIService):
    FORMULARIO = "FC15"
