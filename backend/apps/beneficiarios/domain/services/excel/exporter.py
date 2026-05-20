"""
F3.6.4 — Exportación profesional de Beneficiarios a Excel.

Genera un ``Workbook`` con una hoja ``Beneficiarios`` que conserva el
mismo formato de encabezados que la plantilla de importación, de modo
que pueda re-importarse sin transformaciones manuales.

Función pública:
    export_beneficiarios_workbook(queryset) -> Workbook
"""

from __future__ import annotations

from collections.abc import Iterable

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.workbook import Workbook

from apps.beneficiarios.models import Beneficiario

from .template import HEADERS

_FILL_HEADER = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
_FONT_HEADER = Font(bold=True, color="FFFFFF", size=10)
_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)
_ALIGN_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)


def _valor_fila(beneficiario: Beneficiario, header: str) -> str:
    if header == "fecha_nacimiento":
        fecha = getattr(beneficiario, "fecha_nacimiento", None)
        return fecha.isoformat() if fecha else ""
    valor = getattr(beneficiario, header, "")
    if valor is None:
        return ""
    return str(valor)


def export_beneficiarios_workbook(queryset: Iterable[Beneficiario]) -> Workbook:
    """Genera el workbook con las filas del queryset (orden estable)."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Beneficiarios"

    for col_idx, header in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.fill = _FILL_HEADER
        cell.font = _FONT_HEADER
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = _BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = 22
    ws.row_dimensions[1].height = 24

    # Orden determinista por numero_identificacion para que el archivo sea reproducible.
    if hasattr(queryset, "order_by"):
        queryset = queryset.order_by("numero_identificacion", "pk")

    for row_idx, beneficiario in enumerate(queryset, 2):
        for col_idx, header in enumerate(HEADERS, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=_valor_fila(beneficiario, header))
            cell.border = _BORDER
            cell.alignment = _ALIGN_LEFT

    ws.freeze_panes = "A2"
    return wb


__all__ = ["export_beneficiarios_workbook"]
