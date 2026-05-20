"""
Use Case: Exportar Catálogo Presupuestal a Excel
Sistema de Gestión Presupuestal - GESPRECON
"""
from typing import BinaryIO, Dict
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime

from apps.presupuestal.infrastructure.models import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)


class ExportarCatalogoUseCase:
    """
    Caso de uso para exportar catálogo presupuestal a Excel
    """

    MODEL_MAP = {
        'CCPET_INGRESOS_TERRITORIALES': CatalogoCCPETIngresos,
        'CCPET_GASTOS_TERRITORIALES': CatalogoCCPETGastos,
        'CCPET_INGRESOS_EICE': CatalogoEICEIngresos,
        'CCPET_GASTOS_EICE': CatalogoEICEGastos,
    }

    def execute(self, tipo_catalogo: str) -> tuple[BytesIO, str]:
        """
        Exporta el catálogo presupuestal a Excel
        
        Args:
            tipo_catalogo: Tipo de catálogo (CCPET_INGRESOS_TERRITORIALES/CCPET_GASTOS_TERRITORIALES/CCPET_INGRESOS_EICE/CCPET_GASTOS_EICE)
            
        Returns:
            Tuple con (buffer de Excel, nombre del archivo)
        """
        # Seleccionar el modelo correcto según el tipo
        modelo = self.MODEL_MAP.get(tipo_catalogo)
        if not modelo:
            raise ValueError(f"Tipo de catálogo inválido: {tipo_catalogo}")

        # Obtener rubros ordenados
        rubros = modelo.objects.all().order_by('codigo_completo')

        # Crear workbook
        wb = Workbook()
        ws = wb.active
        ws.title = f"Catálogo {tipo_catalogo}"

        # Estilos
        header_font = Font(bold=True, color="FFFFFF", size=12)
        header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        # Headers
        headers = [
            'Código',
            'Denominación',
            'Nivel',
            'Tipo',
            'Naturaleza',
            'Acumula en Cuenta',
            'Descripción'
        ]
        
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.value = header
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = border

        # Datos
        for row_num, rubro in enumerate(rubros, 2):
            ws.cell(row=row_num, column=1, value=rubro.codigo).border = border
            ws.cell(row=row_num, column=2, value=rubro.denominacion).border = border
            ws.cell(row=row_num, column=3, value=rubro.nivel).border = border
            ws.cell(row=row_num, column=4, value=rubro.tipo_rubro).border = border
            ws.cell(row=row_num, column=5, value=rubro.naturaleza).border = border
            ws.cell(row=row_num, column=6, value=rubro.acumula_en_cuenta or '').border = border
            ws.cell(row=row_num, column=7, value=rubro.descripcion or '').border = border

        # Ajustar anchos de columna
        column_widths = {
            'A': 15,  # Código
            'B': 50,  # Denominación
            'C': 10,  # Nivel
            'D': 15,  # Tipo
            'E': 12,  # Naturaleza
            'F': 20,  # Acumula en Cuenta
            'G': 40   # Descripción
        }
        
        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width

        # Agregar info al pie
        last_row = len(rubros) + 3
        ws.cell(row=last_row, column=1, value=f"Exportado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        ws.cell(row=last_row, column=1).font = Font(italic=True, size=9, color="666666")
        
        ws.cell(row=last_row + 1, column=1, value=f"Total registros: {len(rubros)}")
        ws.cell(row=last_row + 1, column=1).font = Font(bold=True, size=10)

        # Guardar en buffer
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        # Nombre del archivo
        fecha = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"catalogo_presupuestal_{tipo.value.lower()}_{fecha}.xlsx"

        return buffer, filename

