"""
F3.6.4 — Generación de plantilla Excel profesional para Beneficiarios.

Tres hojas:
- ``Beneficiarios``    — encabezados + 10 ejemplos por categoría + listas
  desplegables (Data Validation) por columna restringida.
- ``Instrucciones``    — guía rápida de uso.
- ``Tipos_Validos``    — referencia de cada ``tipo_beneficiario`` con
  módulo principal y ``tipo_persona`` sugerido.

La plantilla incluye:
- Validaciones de datos vía ``openpyxl.worksheet.datavalidation`` para
  ``tipo_beneficiario``, ``tipo_persona``, ``tipo_identificacion``,
  ``estado`` y ``clase_empleado``.
- Colores por categoría (Nómina = azul, Contratación = verde, General =
  naranja).
- Bordes y alineaciones limpias.
- ``freeze_panes`` en encabezado.

Función pública:
    build_template_workbook() -> openpyxl.Workbook
"""

from __future__ import annotations

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.datavalidation import DataValidation

HEADERS = (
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
)

TIPOS_BENEFICIARIO = (
    "EMPLEADO",
    "PENSIONADO",
    "APRENDIZ",
    "CONTRATISTA",
    "CONSORCIO_UNION_TEMPORAL",
    "ESAL",
    "INTERVENTOR",
    "PROVEEDOR",
    "PERSONA_NATURAL_INDEPENDIENTE",
    "ENTIDAD_PUBLICA",
    "ENTIDAD_SEGURIDAD_SOCIAL",
    "ENTIDAD_FINANCIERA",
    "BENEFICIARIO_TRANSFERENCIA",
    "TERCERO",
    "OTRO",
)
TIPOS_PERSONA = ("NATURAL", "JURIDICA")
TIPOS_IDENTIFICACION = ("CC", "NIT", "CE", "PASAPORTE", "TI")
CLASES_EMPLEADO = (
    "CARRERA_ADMINISTRATIVA",
    "LIBRE_NOMBRAMIENTO",
    "PLANTA_TEMPORAL",
    "PROVISIONAL",
    "TRABAJADOR_OFICIAL",
    "CONTRATO_TERMINO_INDEFINIDO",
    "CONTRATO_TERMINO_FIJO",
    "OTRO",
)

EJEMPLOS = (
    (
        "EMPLEADO",
        "NATURAL",
        "CC",
        "12345678",
        "MARIA",
        "ELENA",
        "GOMEZ",
        "TORRES",
        "",
        "Calle 45 # 12-30",
        "Bogotá",
        "Cundinamarca",
        "3012345678",
        "m.gomez@entidad.gov.co",
        "Profesional",
        "CARRERA_ADMINISTRATIVA",
        "1985-06-15",
    ),
    (
        "PENSIONADO",
        "NATURAL",
        "CC",
        "45678901",
        "CARLOS",
        "",
        "RUIZ",
        "",
        "",
        "Av. 68 # 20-15",
        "Medellín",
        "Antioquia",
        "3109876543",
        "carlos.ruiz@email.com",
        "",
        "",
        "1960-03-22",
    ),
    (
        "APRENDIZ",
        "NATURAL",
        "TI",
        "1005678901",
        "SOFIA",
        "",
        "MENDEZ",
        "",
        "",
        "Carrera 7 # 32-11",
        "Bogotá",
        "Cundinamarca",
        "3201112233",
        "sofia.m@sena.edu.co",
        "Aprendiz",
        "OTRO",
        "2001-09-10",
    ),
    (
        "CONTRATISTA",
        "NATURAL",
        "CC",
        "87654321",
        "JUAN",
        "PABLO",
        "LOPEZ",
        "VERA",
        "",
        "Calle 100 # 15-40",
        "Bogotá",
        "Cundinamarca",
        "3151234567",
        "juan.lopez@gmail.com",
        "Consultor",
        "",
        "1978-12-01",
    ),
    (
        "CONSORCIO_UNION_TEMPORAL",
        "JURIDICA",
        "NIT",
        "900555000-1",
        "",
        "",
        "",
        "",
        "Consorcio Vías Norte 2025",
        "Cra 85 # 46-29 Of. 302",
        "Barranquilla",
        "Atlántico",
        "6051234567",
        "info@consorciovias.com",
        "Representante",
        "",
        "",
    ),
    (
        "ESAL",
        "JURIDICA",
        "NIT",
        "800333111-5",
        "",
        "",
        "",
        "",
        "Fundación Progreso Regional",
        "Calle 93 # 11-28 Piso 2",
        "Bogotá",
        "Cundinamarca",
        "3001112233",
        "contacto@fundacion.org",
        "Director",
        "",
        "",
    ),
    (
        "INTERVENTOR",
        "JURIDICA",
        "NIT",
        "830456789-2",
        "",
        "",
        "",
        "",
        "Interventorías SAS",
        "Av. Boyacá # 64-25",
        "Bogotá",
        "Cundinamarca",
        "6013456789",
        "info@interventorias.com",
        "Gerente",
        "",
        "",
    ),
    (
        "PROVEEDOR",
        "JURIDICA",
        "NIT",
        "900123456-7",
        "",
        "",
        "",
        "",
        "Suministros Tech Ltda.",
        "Calle 72 # 10-07",
        "Bogotá",
        "Cundinamarca",
        "6012345678",
        "ventas@suministros.com",
        "Comercial",
        "",
        "",
    ),
    (
        "ENTIDAD_SEGURIDAD_SOCIAL",
        "JURIDICA",
        "NIT",
        "800076001-3",
        "",
        "",
        "",
        "",
        "Nueva EPS S.A.",
        "Carrera 7 # 32-83",
        "Bogotá",
        "Cundinamarca",
        "6013300000",
        "info@nuevaeps.com.co",
        "",
        "",
        "",
    ),
    (
        "ENTIDAD_FINANCIERA",
        "JURIDICA",
        "NIT",
        "860002964-7",
        "",
        "",
        "",
        "",
        "Bancolombia S.A.",
        "Cra 7 # 33-98",
        "Bogotá",
        "Cundinamarca",
        "6017494949",
        "clientes@bancolombia.com",
        "",
        "",
        "",
    ),
)

# ---- Estilos ----
_FILL_HEADER = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
_FONT_HEADER = Font(bold=True, color="FFFFFF", size=10)
_FILL_NOMINA = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
_FILL_CONTRA = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
_FILL_GRAL = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)
_ALIGN_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
_ALIGN_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)

TIPOS_NOMINA = {
    "EMPLEADO",
    "PENSIONADO",
    "APRENDIZ",
    "ENTIDAD_SEGURIDAD_SOCIAL",
    "ENTIDAD_FINANCIERA",
}
TIPOS_CONTRATA = {
    "CONTRATISTA",
    "CONSORCIO_UNION_TEMPORAL",
    "ESAL",
    "INTERVENTOR",
    "PROVEEDOR",
    "PERSONA_NATURAL_INDEPENDIENTE",
}


def _fill_por_tipo(tipo: str) -> PatternFill:
    if tipo in TIPOS_NOMINA:
        return _FILL_NOMINA
    if tipo in TIPOS_CONTRATA:
        return _FILL_CONTRA
    return _FILL_GRAL


def _add_dv(ws, formula: str, col_idx: int, max_row: int = 500) -> None:
    """Agrega una lista desplegable a una columna completa."""
    dv = DataValidation(type="list", formula1=formula, allow_blank=True)
    dv.error = "Valor fuera de la lista permitida"
    dv.errorTitle = "Valor inválido"
    col = get_column_letter(col_idx)
    dv.add(f"{col}2:{col}{max_row}")
    ws.add_data_validation(dv)


def _build_hoja_beneficiarios(ws) -> None:
    # Encabezados
    for col_idx, header in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.fill = _FILL_HEADER
        cell.font = _FONT_HEADER
        cell.alignment = _ALIGN_CENTER
        cell.border = _BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = 22
    ws.row_dimensions[1].height = 28

    # Ejemplos
    for row_idx, fila in enumerate(EJEMPLOS, 2):
        fill = _fill_por_tipo(fila[0])
        for col_idx, valor in enumerate(fila, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=str(valor) if valor else "")
            cell.border = _BORDER
            cell.alignment = _ALIGN_LEFT
            cell.fill = fill

    # Validaciones (listas desplegables) — column index 1-based
    col_index = {h: i + 1 for i, h in enumerate(HEADERS)}
    _add_dv(ws, '"' + ",".join(TIPOS_BENEFICIARIO) + '"', col_index["tipo_beneficiario"])
    _add_dv(ws, '"' + ",".join(TIPOS_PERSONA) + '"', col_index["tipo_persona"])
    _add_dv(ws, '"' + ",".join(TIPOS_IDENTIFICACION) + '"', col_index["tipo_identificacion"])
    _add_dv(ws, '"' + ",".join(CLASES_EMPLEADO) + '"', col_index["clase_empleado"])

    ws.freeze_panes = "A2"


def _build_hoja_instrucciones(ws) -> None:
    ws.column_dimensions["A"].width = 36
    ws.column_dimensions["B"].width = 60
    titulo_font = Font(bold=True, color="FFFFFF", size=13)
    titulo_fill = _FILL_HEADER
    seccion_font = Font(bold=True, size=11, color="1F3864")
    normal_font = Font(size=10)

    lines: list[tuple[str, str, Font, PatternFill | None]] = [
        ("PLANTILLA DE IMPORTACIÓN — GESPRECON", "", titulo_font, titulo_fill),
        ("", "", normal_font, None),
        ("CAMPOS OBLIGATORIOS", "", seccion_font, None),
        ("tipo_beneficiario", "Lista desplegable en la hoja Beneficiarios", normal_font, None),
        ("tipo_persona", "NATURAL | JURIDICA", normal_font, None),
        ("tipo_identificacion", "CC | NIT | CE | PASAPORTE | TI", normal_font, None),
        ("numero_identificacion", "Sin puntos. NIT con guión: 900123456-7", normal_font, None),
        ("direccion", "Mínimo 10 caracteres", normal_font, None),
        ("", "", normal_font, None),
        ("PERSONA NATURAL", "", seccion_font, None),
        ("primer_nombre / primer_apellido", "Obligatorios para NATURAL", normal_font, None),
        ("fecha_nacimiento", "Formato AAAA-MM-DD (opcional)", normal_font, None),
        ("", "", normal_font, None),
        ("PERSONA JURÍDICA", "", seccion_font, None),
        ("razon_social", "Obligatorio para JURIDICA", normal_font, None),
        ("", "", normal_font, None),
        ("NOTAS", "", seccion_font, None),
        ("1.", "No modificar nombres de columnas", normal_font, None),
        ("2.", "Registros duplicados (mismo NID en la empresa) se omiten", normal_font, None),
        ("3.", "EMPLEADO debe ser NATURAL y exige clase_empleado", normal_font, None),
        ("4.", "CONSORCIO_UNION_TEMPORAL debe ser JURIDICA con razón social", normal_font, None),
    ]
    for row_idx, (c1, c2, font, fill) in enumerate(lines, 1):
        a = ws.cell(row=row_idx, column=1, value=c1)
        b = ws.cell(row=row_idx, column=2, value=c2)
        a.font = font
        b.font = normal_font
        if fill is not None:
            a.fill = fill
            b.fill = fill


def _build_hoja_tipos_validos(ws) -> None:
    ws.column_dimensions["A"].width = 34
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 22
    headers = ("tipo_beneficiario", "Módulo principal", "tipo_persona sugerido")
    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.fill = _FILL_HEADER
        cell.font = _FONT_HEADER

    referencia = (
        ("EMPLEADO", "Nómina", "NATURAL"),
        ("PENSIONADO", "Nómina", "NATURAL"),
        ("APRENDIZ", "Nómina", "NATURAL"),
        ("ENTIDAD_SEGURIDAD_SOCIAL", "Nómina", "JURIDICA"),
        ("ENTIDAD_FINANCIERA", "Nómina", "JURIDICA"),
        ("CONTRATISTA", "Contratación", "NATURAL o JURIDICA"),
        ("CONSORCIO_UNION_TEMPORAL", "Contratación", "JURIDICA"),
        ("ESAL", "Contratación", "JURIDICA"),
        ("INTERVENTOR", "Contratación", "NATURAL o JURIDICA"),
        ("PERSONA_NATURAL_INDEPENDIENTE", "Contratación", "NATURAL"),
        ("PROVEEDOR", "General", "NATURAL o JURIDICA"),
        ("ENTIDAD_PUBLICA", "General", "JURIDICA"),
        ("BENEFICIARIO_TRANSFERENCIA", "General", "NATURAL o JURIDICA"),
        ("TERCERO", "General", "NATURAL o JURIDICA"),
        ("OTRO", "General", "NATURAL o JURIDICA"),
    )
    for row_idx, fila in enumerate(referencia, 2):
        for col_idx, valor in enumerate(fila, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=valor)
            cell.font = Font(size=10)
            cell.border = _BORDER


def build_template_workbook() -> Workbook:
    """Construye el ``Workbook`` con las tres hojas oficiales."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Beneficiarios"
    _build_hoja_beneficiarios(ws)

    ws_instr = wb.create_sheet("Instrucciones")
    _build_hoja_instrucciones(ws_instr)

    ws_tipos = wb.create_sheet("Tipos_Validos")
    _build_hoja_tipos_validos(ws_tipos)
    return wb


__all__ = ["HEADERS", "build_template_workbook"]
