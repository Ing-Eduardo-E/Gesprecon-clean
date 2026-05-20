"""
Use Case: Exportar Reporte de Modificaciones Presupuestales
Sistema de Gestión Presupuestal - GESPRECON

Genera reportes en Excel y PDF con:
- Encabezado con datos de la empresa
- Información del período del reporte
- Tabla con modificaciones presupuestales (M.A., E.M., Total)
"""
from typing import Literal, Tuple, List, Optional
from io import BytesIO
from datetime import date, datetime
from decimal import Decimal
from apps.comun.utils.money import m2

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.drawing.image import Image as OpenpyxlImage
import os
from django.conf import settings

from apps.presupuestal.domain.services.saldo_presupuestal_service import (
    SaldoPresupuestalService,
    ResumenModificacionesRubro
)
from apps.comun.models.empresa import Empresa


# Nombres de meses en español
MESES_ESPAÑOL = [
    '', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
]


class ExportarReporteModificacionesUseCase:
    """
    Caso de uso para exportar reporte de modificaciones presupuestales
    a formato Excel o PDF
    """
    
    def __init__(self, empresa: Empresa):
        """
        Inicializa el caso de uso
        
        Args:
            empresa: Empresa para la cual se genera el reporte
        """
        self.empresa = empresa
    
    def execute(
        self,
        vigencia: int,
        tipo_presupuesto: Literal['INGRESO', 'GASTO'],
        mes_hasta: int = 12,
        formato: Literal['excel', 'pdf'] = 'excel'
    ) -> Tuple[BytesIO, str]:
        """
        Ejecuta la generación del reporte
        
        Args:
            vigencia: Año fiscal
            tipo_presupuesto: 'INGRESO' o 'GASTO'
            mes_hasta: Mes hasta el cual generar el reporte (1-12)
            formato: 'excel' o 'pdf'
            
        Returns:
            Tuple con (buffer del archivo, nombre del archivo)
        """
        # Calcular rangos de fechas para M.A. y E.M.
        fecha_ma_inicio, fecha_ma_fin, fecha_em_inicio, fecha_em_fin = self._calcular_fechas(
            vigencia, mes_hasta
        )
        
        # Obtener datos del reporte
        rubros = SaldoPresupuestalService.obtener_reporte_modificaciones(
            empresa_id=self.empresa.id,
            vigencia=vigencia,
            tipo_presupuesto=tipo_presupuesto,
            fecha_ma_inicio=fecha_ma_inicio,
            fecha_ma_fin=fecha_ma_fin,
            fecha_em_inicio=fecha_em_inicio,
            fecha_em_fin=fecha_em_fin
        )
        
        # Calcular totales jerárquicos
        rubros = SaldoPresupuestalService.calcular_totales_jerarquicos(rubros)
        
        # Ordenar por código
        rubros.sort(key=lambda x: x.codigo_completo)
        
        # Generar reporte según formato
        if formato == 'excel':
            return self._generar_excel(rubros, vigencia, tipo_presupuesto, mes_hasta)
        else:
            return self._generar_pdf(rubros, vigencia, tipo_presupuesto, mes_hasta)
    
    def _calcular_fechas(
        self,
        vigencia: int,
        mes_hasta: int
    ) -> Tuple[Optional[date], Optional[date], date, date]:
        """
        Calcula los rangos de fechas para M.A. y E.M.
        
        Args:
            vigencia: Año fiscal
            mes_hasta: Mes hasta el cual generar el reporte
            
        Returns:
            Tuple con (fecha_ma_inicio, fecha_ma_fin, fecha_em_inicio, fecha_em_fin)
        """
        import calendar
        
        # E.M. es el mes seleccionado
        ultimo_dia_mes = calendar.monthrange(vigencia, mes_hasta)[1]
        fecha_em_inicio = date(vigencia, mes_hasta, 1)
        fecha_em_fin = date(vigencia, mes_hasta, ultimo_dia_mes)
        
        # M.A. es desde enero hasta el mes anterior
        if mes_hasta > 1:
            ultimo_dia_ma = calendar.monthrange(vigencia, mes_hasta - 1)[1]
            fecha_ma_inicio = date(vigencia, 1, 1)
            fecha_ma_fin = date(vigencia, mes_hasta - 1, ultimo_dia_ma)
        else:
            # Si es enero, no hay M.A.
            fecha_ma_inicio = None
            fecha_ma_fin = None
        
        return fecha_ma_inicio, fecha_ma_fin, fecha_em_inicio, fecha_em_fin
    
    def _generar_excel(
        self,
        rubros: List[ResumenModificacionesRubro],
        vigencia: int,
        tipo_presupuesto: str,
        mes_hasta: int
    ) -> Tuple[BytesIO, str]:
        """
        Genera el reporte en formato Excel
        """
        wb = Workbook()
        ws = wb.active
        
        tipo_nombre = "Ingresos" if tipo_presupuesto == "INGRESO" else "Gastos"
        ws.title = f"Modificaciones {tipo_nombre}"
        
        # ===== ESTILOS =====
        # Título principal
        titulo_font = Font(bold=True, size=14, color="000000")
        titulo_alignment = Alignment(horizontal="center", vertical="center")
        
        # Subtítulos
        subtitulo_font = Font(bold=True, size=11, color="333333")
        
        # Info de empresa
        info_font = Font(size=10, color="444444")
        info_bold = Font(bold=True, size=10, color="333333")
        
        # Headers de tabla
        header_font = Font(bold=True, size=9, color="FFFFFF")
        header_fill = PatternFill(start_color="2E5A88", end_color="2E5A88", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
        # Subheaders (M.A., E.M., Total)
        subheader_fill = PatternFill(start_color="4A7EAF", end_color="4A7EAF", fill_type="solid")
        
        # Celdas de datos
        data_font = Font(size=8)
        data_alignment = Alignment(horizontal="right", vertical="center")
        codigo_alignment = Alignment(horizontal="left", vertical="center")
        
        # Filas de totales (niveles superiores)
        total_font = Font(bold=True, size=8)
        total_fill = PatternFill(start_color="E8F4E8", end_color="E8F4E8", fill_type="solid")
        
        # Bordes
        border = Border(
            left=Side(style='thin', color='CCCCCC'),
            right=Side(style='thin', color='CCCCCC'),
            top=Side(style='thin', color='CCCCCC'),
            bottom=Side(style='thin', color='CCCCCC')
        )
        
        # ===== ENCABEZADO DE LA EMPRESA =====
        row = 1
        
        # Logo (si existe)
        if self.empresa.logotipo and os.path.exists(self.empresa.logotipo.path):
            try:
                img = OpenpyxlImage(self.empresa.logotipo.path)
                img.width = 80
                img.height = 80
                ws.add_image(img, 'A1')
                ws.row_dimensions[1].height = 60
            except Exception:
                pass  # Si falla la imagen, continuar sin ella
        
        # Nombre de la empresa (centrado en las columnas del reporte)
        ws.merge_cells('B1:J1')
        cell = ws.cell(row=1, column=2)
        cell.value = self.empresa.razon_social_o_nombre.upper()
        cell.font = titulo_font
        cell.alignment = titulo_alignment
        
        # NIT
        ws.merge_cells('B2:J2')
        cell = ws.cell(row=2, column=2)
        cell.value = f"NIT: {self.empresa.nit}"
        cell.font = info_bold
        cell.alignment = Alignment(horizontal="center")
        
        # Dirección
        ws.merge_cells('B3:J3')
        cell = ws.cell(row=3, column=2)
        cell.value = self.empresa.direccion_completa
        cell.font = info_font
        cell.alignment = Alignment(horizontal="center")
        
        # Línea en blanco
        row = 5
        
        # ===== TÍTULO DEL REPORTE =====
        ws.merge_cells(f'A{row}:J{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = f"REPORTE DE MODIFICACIONES PRESUPUESTALES DE {tipo_nombre.upper()}"
        cell.font = subtitulo_font
        cell.alignment = titulo_alignment
        
        row += 1
        
        # Período del reporte
        mes_nombre = MESES_ESPAÑOL[mes_hasta]
        ws.merge_cells(f'A{row}:J{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = f"Vigencia {vigencia} - Acumulado hasta {mes_nombre}"
        cell.font = info_font
        cell.alignment = titulo_alignment
        
        row += 1
        
        # Fecha de generación
        ws.merge_cells(f'A{row}:J{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')}"
        cell.font = Font(size=9, italic=True, color="666666")
        cell.alignment = titulo_alignment
        
        row += 2
        
        # ===== ENCABEZADOS DE TABLA =====
        headers_row_1 = row
        headers_row_2 = row + 1
        
        # Primera fila de headers
        headers = [
            ('A', 'Artículo', 1),
            ('B', 'Detalle', 1),
            ('C', 'Apropiación\nInicial', 1),
            ('D', 'Adiciones', 3),  # colspan 3
            ('G', 'Reducciones', 3),  # colspan 3
            ('J', 'Apropiación\nDefinitiva', 1),
        ]
        
        # Artículo
        ws.cell(row=headers_row_1, column=1, value='Artículo').font = header_font
        ws.cell(row=headers_row_1, column=1).fill = header_fill
        ws.cell(row=headers_row_1, column=1).alignment = header_alignment
        ws.cell(row=headers_row_1, column=1).border = border
        ws.merge_cells(f'A{headers_row_1}:A{headers_row_2}')
        
        # Detalle
        ws.cell(row=headers_row_1, column=2, value='Detalle').font = header_font
        ws.cell(row=headers_row_1, column=2).fill = header_fill
        ws.cell(row=headers_row_1, column=2).alignment = header_alignment
        ws.cell(row=headers_row_1, column=2).border = border
        ws.merge_cells(f'B{headers_row_1}:B{headers_row_2}')
        
        # Apropiación Inicial
        ws.cell(row=headers_row_1, column=3, value='Apropiación\nInicial').font = header_font
        ws.cell(row=headers_row_1, column=3).fill = header_fill
        ws.cell(row=headers_row_1, column=3).alignment = header_alignment
        ws.cell(row=headers_row_1, column=3).border = border
        ws.merge_cells(f'C{headers_row_1}:C{headers_row_2}')
        
        # Adiciones (colspan 3)
        ws.cell(row=headers_row_1, column=4, value='Adiciones').font = header_font
        ws.cell(row=headers_row_1, column=4).fill = header_fill
        ws.cell(row=headers_row_1, column=4).alignment = header_alignment
        ws.cell(row=headers_row_1, column=4).border = border
        ws.merge_cells(f'D{headers_row_1}:F{headers_row_1}')
        
        # Subheaders Adiciones
        for col, val in [(4, 'M.A.'), (5, 'E.M.'), (6, 'Total')]:
            cell = ws.cell(row=headers_row_2, column=col, value=val)
            cell.font = header_font
            cell.fill = subheader_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Reducciones (colspan 3)
        ws.cell(row=headers_row_1, column=7, value='Reducciones').font = header_font
        ws.cell(row=headers_row_1, column=7).fill = header_fill
        ws.cell(row=headers_row_1, column=7).alignment = header_alignment
        ws.cell(row=headers_row_1, column=7).border = border
        ws.merge_cells(f'G{headers_row_1}:I{headers_row_1}')
        
        # Subheaders Reducciones
        for col, val in [(7, 'M.A.'), (8, 'E.M.'), (9, 'Total')]:
            cell = ws.cell(row=headers_row_2, column=col, value=val)
            cell.font = header_font
            cell.fill = subheader_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Apropiación Definitiva
        ws.cell(row=headers_row_1, column=10, value='Apropiación\nDefinitiva').font = header_font
        ws.cell(row=headers_row_1, column=10).fill = header_fill
        ws.cell(row=headers_row_1, column=10).alignment = header_alignment
        ws.cell(row=headers_row_1, column=10).border = border
        ws.merge_cells(f'J{headers_row_1}:J{headers_row_2}')
        
        # Altura de filas de header
        ws.row_dimensions[headers_row_1].height = 25
        ws.row_dimensions[headers_row_2].height = 20
        
        row = headers_row_2 + 1
        
        # ===== DATOS =====
        for rubro in rubros:
            # Determinar si es una fila de total (nivel <= 2)
            es_total = rubro.nivel <= 2
            
            # Código
            cell = ws.cell(row=row, column=1, value=rubro.codigo_completo)
            cell.font = total_font if es_total else data_font
            cell.alignment = codigo_alignment
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Detalle (indentado según nivel)
            indent = "  " * (rubro.nivel - 1)
            cell = ws.cell(row=row, column=2, value=f"{indent}{rubro.nombre_cuenta}")
            cell.font = total_font if es_total else data_font
            cell.alignment = Alignment(horizontal="left", vertical="center")
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Apropiación Inicial
            cell = ws.cell(row=row, column=3, value=m2(rubro.presupuesto_inicial))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Adiciones M.A.
            cell = ws.cell(row=row, column=4, value=m2(rubro.adiciones_ma))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Adiciones E.M.
            cell = ws.cell(row=row, column=5, value=m2(rubro.adiciones_em))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Adiciones Total
            cell = ws.cell(row=row, column=6, value=m2(rubro.total_adiciones))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Reducciones M.A.
            cell = ws.cell(row=row, column=7, value=m2(rubro.reducciones_ma))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Reducciones E.M.
            cell = ws.cell(row=row, column=8, value=m2(rubro.reducciones_em))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Reducciones Total
            cell = ws.cell(row=row, column=9, value=m2(rubro.total_reducciones))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Apropiación Definitiva
            cell = ws.cell(row=row, column=10, value=m2(rubro.presupuesto_modificado))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            row += 1
        
        # ===== ANCHOS DE COLUMNA =====
        column_widths = {
            'A': 15,   # Artículo
            'B': 50,   # Detalle
            'C': 18,   # Apropiación Inicial
            'D': 14,   # M.A.
            'E': 14,   # E.M.
            'F': 14,   # Total
            'G': 14,   # M.A.
            'H': 14,   # E.M.
            'I': 14,   # Total
            'J': 18,   # Apropiación Definitiva
        }
        
        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width
        
        # ===== PIE DE PÁGINA =====
        row += 2
        ws.cell(row=row, column=1, value=f"Total rubros: {len(rubros)}")
        ws.cell(row=row, column=1).font = Font(bold=True, size=9)
        
        row += 1
        ws.cell(row=row, column=1, value="Sistema GESPRECON - Gestión Presupuestal")
        ws.cell(row=row, column=1).font = Font(italic=True, size=8, color="999999")
        
        # Guardar en buffer
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        # Nombre del archivo
        fecha = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"modificaciones_{tipo_presupuesto.lower()}_{vigencia}_{mes_nombre.lower()}_{fecha}.xlsx"
        
        return buffer, filename
    
    def _generar_pdf(
        self,
        rubros: List[ResumenModificacionesRubro],
        vigencia: int,
        tipo_presupuesto: str,
        mes_hasta: int
    ) -> Tuple[BytesIO, str]:
        """
        Genera el reporte en formato PDF usando ReportLab
        """
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import letter, landscape
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch, cm
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
            from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        except ImportError:
            raise ImportError(
                "ReportLab no está instalado. Instálelo con: pip install reportlab"
            )
        
        buffer = BytesIO()
        tipo_nombre = "Ingresos" if tipo_presupuesto == "INGRESO" else "Gastos"
        mes_nombre = MESES_ESPAÑOL[mes_hasta]
        
        # Crear documento
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(letter),
            rightMargin=0.5*inch,
            leftMargin=0.5*inch,
            topMargin=0.5*inch,
            bottomMargin=0.5*inch
        )
        
        # Estilos
        styles = getSampleStyleSheet()
        
        titulo_style = ParagraphStyle(
            'Titulo',
            parent=styles['Heading1'],
            fontSize=14,
            alignment=TA_CENTER,
            spaceAfter=6
        )
        
        subtitulo_style = ParagraphStyle(
            'Subtitulo',
            parent=styles['Normal'],
            fontSize=10,
            alignment=TA_CENTER,
            spaceAfter=3
        )
        
        info_style = ParagraphStyle(
            'Info',
            parent=styles['Normal'],
            fontSize=9,
            alignment=TA_CENTER,
            textColor=colors.gray
        )
        
        elements = []
        
        # ===== ENCABEZADO =====
        # Logo (si existe)
        if self.empresa.logotipo and os.path.exists(self.empresa.logotipo.path):
            try:
                img = Image(self.empresa.logotipo.path, width=1*inch, height=1*inch)
                elements.append(img)
            except Exception:
                pass
        
        # Nombre de la empresa
        elements.append(Paragraph(self.empresa.razon_social_o_nombre.upper(), titulo_style))
        elements.append(Paragraph(f"NIT: {self.empresa.nit}", subtitulo_style))
        elements.append(Paragraph(self.empresa.direccion_completa, info_style))
        elements.append(Spacer(1, 0.3*inch))
        
        # Título del reporte
        elements.append(Paragraph(
            f"REPORTE DE MODIFICACIONES PRESUPUESTALES DE {tipo_nombre.upper()}",
            titulo_style
        ))
        elements.append(Paragraph(
            f"Vigencia {vigencia} - Acumulado hasta {mes_nombre}",
            subtitulo_style
        ))
        elements.append(Paragraph(
            f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            info_style
        ))
        elements.append(Spacer(1, 0.2*inch))
        
        # ===== TABLA DE DATOS =====
        # Headers
        headers = [
            'Artículo', 'Detalle', 'Aprop.\nInicial',
            'Adic.\nM.A.', 'Adic.\nE.M.', 'Adic.\nTotal',
            'Reduc.\nM.A.', 'Reduc.\nE.M.', 'Reduc.\nTotal',
            'Aprop.\nDefinitiva'
        ]
        
        # Datos
        data = [headers]
        for rubro in rubros:
            indent = "  " * (rubro.nivel - 1)
            row_data = [
                rubro.codigo_completo,
                f"{indent}{rubro.nombre_cuenta[:40]}",  # Truncar nombre
                f"{float(rubro.presupuesto_inicial):,.0f}",
                f"{float(rubro.adiciones_ma):,.0f}",
                f"{float(rubro.adiciones_em):,.0f}",
                f"{float(rubro.total_adiciones):,.0f}",
                f"{float(rubro.reducciones_ma):,.0f}",
                f"{float(rubro.reducciones_em):,.0f}",
                f"{float(rubro.total_reducciones):,.0f}",
                f"{float(rubro.presupuesto_modificado):,.0f}",
            ]
            data.append(row_data)
        
        # Crear tabla
        col_widths = [0.9*inch, 2.5*inch, 0.9*inch, 
                      0.7*inch, 0.7*inch, 0.7*inch,
                      0.7*inch, 0.7*inch, 0.7*inch, 0.9*inch]
        
        table = Table(data, colWidths=col_widths, repeatRows=1)
        
        # Estilos de tabla
        table_style = TableStyle([
            # Headers
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E5A88')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 7),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('VALIGN', (0, 0), (-1, 0), 'MIDDLE'),
            
            # Datos
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 6),
            ('ALIGN', (0, 1), (1, -1), 'LEFT'),
            ('ALIGN', (2, 1), (-1, -1), 'RIGHT'),
            ('VALIGN', (0, 1), (-1, -1), 'MIDDLE'),
            
            # Bordes
            ('GRID', (0, 0), (-1, -1), 0.5, colors.gray),
            
            # Alternar colores de fila
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
        ])
        
        # Resaltar filas de totales (nivel <= 2)
        for i, rubro in enumerate(rubros, start=1):
            if rubro.nivel <= 2:
                table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#E8F4E8'))
                table_style.add('FONTNAME', (0, i), (-1, i), 'Helvetica-Bold')
        
        table.setStyle(table_style)
        elements.append(table)
        
        # Pie de página
        elements.append(Spacer(1, 0.2*inch))
        elements.append(Paragraph(
            f"Total rubros: {len(rubros)} | Sistema GESPRECON",
            info_style
        ))
        
        # Construir PDF
        doc.build(elements)
        buffer.seek(0)
        
        # Nombre del archivo
        fecha = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"modificaciones_{tipo_presupuesto.lower()}_{vigencia}_{mes_nombre.lower()}_{fecha}.pdf"
        
        return buffer, filename
