"""
Use Case: Exportar Catálogo Contable a Excel
Sistema de Gestión Presupuestal - GESPRECON
"""
from typing import BinaryIO
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from datetime import datetime

from apps.presupuestal.infrastructure.models import CatalogoContable, TipoEntidadContable


class ExportarCatalogoContableUseCase:
    """
    Caso de uso para exportar catálogo contable a Excel
    """

    def execute(self, tipo_entidad: str) -> tuple[BytesIO, str]:
        """
        Exporta el catálogo contable a Excel
        
        Args:
            tipo_entidad: Tipo de entidad (PUBLICA/EICE)
            
        Returns:
            Tuple con (buffer de Excel, nombre del archivo)
        """
        # Validar tipo de entidad
        try:
            tipo = TipoEntidadContable(tipo_entidad)
        except ValueError:
            raise ValueError(f"Tipo de entidad inválido: {tipo_entidad}")

        # Obtener cuentas ordenadas
        cuentas = CatalogoContable.objects.filter(
            tipo_entidad=tipo
        ).order_by('codigo')

        # Crear workbook
        wb = Workbook()
        ws = wb.active
        ws.title = f"Catálogo {tipo.value}"

        # Estilos
        header_font = Font(bold=True, color="FFFFFF", size=12)
        header_fill = PatternFill(start_color="2E7D32", end_color="2E7D32", fill_type="solid")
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
            'Clase Contable',
            'Nivel',
            'Naturaleza',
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
        for row_num, cuenta in enumerate(cuentas, 2):
            ws.cell(row=row_num, column=1, value=cuenta.codigo).border = border
            ws.cell(row=row_num, column=2, value=cuenta.denominacion).border = border
            ws.cell(row=row_num, column=3, value=cuenta.clase_contable).border = border
            ws.cell(row=row_num, column=4, value=cuenta.nivel).border = border
            ws.cell(row=row_num, column=5, value=cuenta.naturaleza).border = border
            ws.cell(row=row_num, column=6, value=cuenta.descripcion or '').border = border

        # Ajustar anchos de columna
        column_widths = {
            'A': 20,  # Código
            'B': 60,  # Denominación
            'C': 18,  # Clase Contable
            'D': 10,  # Nivel
            'E': 12,  # Naturaleza
            'F': 40   # Descripción
        }
        
        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width

        # Agregar info al pie
        last_row = len(cuentas) + 3
        ws.cell(row=last_row, column=1, value=f"Exportado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
        ws.cell(row=last_row, column=1).font = Font(italic=True, size=9, color="666666")
        
        ws.cell(row=last_row + 1, column=1, value=f"Total cuentas: {len(cuentas)}")
        ws.cell(row=last_row + 1, column=1).font = Font(bold=True, size=10)
        
        ws.cell(row=last_row + 2, column=1, value=f"Tipo: {tipo.value}")
        ws.cell(row=last_row + 2, column=1).font = Font(size=9, color="666666")

        # Guardar en buffer
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        # Nombre del archivo
        fecha = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"catalogo_contable_{tipo.value.lower()}_{fecha}.xlsx"

        return buffer, filename
