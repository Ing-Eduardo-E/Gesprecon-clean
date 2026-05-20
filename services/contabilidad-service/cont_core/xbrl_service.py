"""Servicio XBRL R414 (CGN) — F3.5.j.

Genera XML XBRL para reporte trimestral CGN. Usa `xml.etree.ElementTree`
para no introducir dependencias externas.

Expresión soportada en `ReglaXBRL.expresion`:
    {
        "cuentas": ["1105", "1110"],   # prefijos PUC
        "factor": 1,                   # multiplicador
        "signo_invertido": false       # invierte signo del saldo
    }

Determinismo:
- Elementos ordenados por `codigo_xbrl`.
- `tostring(encoding="utf-8", xml_declaration=True)`.
- Mismo input ⇒ mismo XML byte-a-byte ⇒ mismo SHA-256.
"""

from __future__ import annotations

import hashlib
from decimal import Decimal
from xml.etree import ElementTree as ET

from django.db.models import Q, Sum

from .models import LibroMayor, PlanCuentas, ReglaXBRL, TipoValorXBRL

ZERO = Decimal("0.00")

NS_R414 = "http://cgn.gov.co/xbrl/r414"
NS_XSI = "http://www.w3.org/2001/XMLSchema-instance"


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _trimestre_a_mes(trimestre: int) -> int:
    if trimestre < 1 or trimestre > 4:
        raise ValueError(f"Trimestre fuera de rango: {trimestre}")
    return trimestre * 3


def _saldo_para_regla(tenant_id, vigencia: int, mes_hasta: int, regla: ReglaXBRL) -> Decimal:
    expr = regla.expresion or {}
    prefijos = expr.get("cuentas") or []
    if not prefijos:
        return ZERO

    q = Q()
    for p in prefijos:
        q |= Q(codigo__startswith=p)
    cuenta_ids = list(
        PlanCuentas.objects.filter(tenant_id=tenant_id).filter(q).values_list("id", flat=True)
    )
    if not cuenta_ids:
        return ZERO

    agg = LibroMayor.objects.filter(
        tenant_id=tenant_id, vigencia=vigencia, mes__lte=mes_hasta,
        cuenta_id__in=cuenta_ids,
    ).aggregate(d=Sum("debitos"), c=Sum("creditos"))
    saldo = (agg["d"] or ZERO) - (agg["c"] or ZERO)
    factor = Decimal(str(expr.get("factor", 1)))
    saldo = saldo * factor
    if expr.get("signo_invertido"):
        saldo = -saldo
    return saldo


class XBRLService:
    @classmethod
    def generar_r414(
        cls, *, tenant_id, vigencia: int, trimestre: int
    ) -> tuple[bytes, str, dict]:
        mes_hasta = _trimestre_a_mes(trimestre)
        reglas = list(
            ReglaXBRL.objects.filter(tenant_id=tenant_id, activo=True).order_by("codigo_xbrl")
        )

        root = ET.Element(
            f"{{{NS_R414}}}xbrl",
            attrib={f"{{{NS_XSI}}}schemaLocation": f"{NS_R414} r414.xsd"},
        )
        meta = ET.SubElement(root, f"{{{NS_R414}}}contexto")
        ET.SubElement(meta, f"{{{NS_R414}}}vigencia").text = str(vigencia)
        ET.SubElement(meta, f"{{{NS_R414}}}trimestre").text = str(trimestre)
        ET.SubElement(meta, f"{{{NS_R414}}}tenant").text = str(tenant_id)

        payload: dict[str, str] = {}
        for regla in reglas:
            if regla.tipo_valor == TipoValorXBRL.MONTO:
                saldo = _saldo_para_regla(tenant_id, vigencia, mes_hasta, regla)
                valor = f"{saldo:.2f}"
            else:  # TEXTO
                valor = regla.descripcion
            elem = ET.SubElement(
                root,
                f"{{{NS_R414}}}elemento",
                attrib={"codigo": regla.codigo_xbrl, "tipo": regla.tipo_valor},
            )
            elem.text = valor
            payload[regla.codigo_xbrl] = valor

        ET.register_namespace("", NS_R414)
        ET.register_namespace("xsi", NS_XSI)
        contenido = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        return contenido, _sha256(contenido), payload
