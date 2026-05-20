"""
Use Case: Exportar Reporte de Ejecución Presupuestal de Ingresos
Sistema de Gestión Presupuestal - GESPRECON

Genera reportes en Excel con:
- Encabezado con datos de la empresa
- Información del período del reporte
- Tabla con modificaciones presupuestales (M.A., E.M., Total)
- Ejecución (Recaudos) (M.A., E.M., Total)
- Presupuesto por Ejecutar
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
from django.db.models import Sum
from django.conf import settings

from apps.presupuestal.domain.services.saldo_presupuestal_service import (
    SaldoPresupuestalService,
    ResumenModificacionesRubro
)
from apps.presupuestal.infrastructure.models import IngresoRecaudado
from apps.comun.models.empresa import Empresa


# Nombres de meses en español
MESES_ESPAÑOL = [
    '', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
]


class ExportarReporteEjecucionIngresosUseCase:
    """
    Caso de uso para exportar reporte de ejecución presupuestal de ingresos
    a formato Excel
    
    Incluye:
    - Saldo Inicial
    - Modificaciones (Adiciones y Reducciones con M.A., E.M., Total)
    - Saldo Final (Apropiación Definitiva)
    - Ejecución/Recaudos (M.A., E.M., Total)
    - Presupuesto por Ejecutar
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
        mes_hasta: int = 12,
        formato: Literal['excel', 'pdf'] = 'excel'
    ) -> Tuple[BytesIO, str]:
        """
        Ejecuta la generación del reporte
        
        Args:
            vigencia: Año fiscal
            mes_hasta: Mes hasta el cual generar el reporte (1-12)
            formato: 'excel' o 'pdf'
            
        Returns:
            Tuple con (buffer del archivo, nombre del archivo)
        """
        # Calcular rangos de fechas para M.A. y E.M.
        fecha_ma_inicio, fecha_ma_fin, fecha_em_inicio, fecha_em_fin = self._calcular_fechas(
            vigencia, mes_hasta
        )
        
        # Obtener datos de modificaciones
        rubros = SaldoPresupuestalService.obtener_reporte_modificaciones(
            empresa_id=self.empresa.id,
            vigencia=vigencia,
            tipo_presupuesto='INGRESO',
            fecha_ma_inicio=fecha_ma_inicio,
            fecha_ma_fin=fecha_ma_fin,
            fecha_em_inicio=fecha_em_inicio,
            fecha_em_fin=fecha_em_fin
        )
        
        # Calcular totales jerárquicos
        rubros = SaldoPresupuestalService.calcular_totales_jerarquicos(rubros)
        rubros.sort(key=lambda x: x.codigo_completo)
        
        # Obtener recaudos (ejecución)
        ejecucion_ma, ejecucion_em = self._obtener_recaudos(
            vigencia, fecha_ma_inicio, fecha_ma_fin, fecha_em_inicio, fecha_em_fin
        )
        
        # Generar Excel
        return self._generar_excel(
            rubros, ejecucion_ma, ejecucion_em, vigencia, mes_hasta
        )
    
    def _calcular_fechas(
        self,
        vigencia: int,
        mes_hasta: int
    ) -> Tuple[Optional[date], Optional[date], date, date]:
        """
        Calcula los rangos de fechas para M.A. y E.M.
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
    
    def _obtener_recaudos(
        self,
        vigencia: int,
        fecha_ma_inicio: Optional[date],
        fecha_ma_fin: Optional[date],
        fecha_em_inicio: date,
        fecha_em_fin: date
    ) -> Tuple[dict, dict]:
        """
        Obtiene los recaudos (ejecución) agrupados por rubro
        
        Returns:
            Tuple con (ejecucion_ma_por_rubro, ejecucion_em_por_rubro)
        """
        recaudos_base = IngresoRecaudado.objects.filter(
            empresa_id=self.empresa.id,
            vigencia__anio=vigencia,
            estado=IngresoRecaudado.EstadoRecaudo.RECAUDADO
        )
        
        # Ejecución M.A. (Meses Anteriores)
        ejecucion_ma = {}
        if fecha_ma_inicio and fecha_ma_fin:
            recaudos_ma = recaudos_base.filter(
                fecha_recaudo__gte=fecha_ma_inicio,
                fecha_recaudo__lte=fecha_ma_fin
            ).values('rubro_ingreso_id').annotate(
                total=Sum('valor_recaudado')
            )
            for r in recaudos_ma:
                ejecucion_ma[r['rubro_ingreso_id']] = r['total'] or Decimal('0')
        
        # Ejecución E.M. (Este Mes/Período)
        ejecucion_em = {}
        recaudos_em = recaudos_base.filter(
            fecha_recaudo__gte=fecha_em_inicio,
            fecha_recaudo__lte=fecha_em_fin
        ).values('rubro_ingreso_id').annotate(
            total=Sum('valor_recaudado')
        )
        for r in recaudos_em:
            ejecucion_em[r['rubro_ingreso_id']] = r['total'] or Decimal('0')
        
        return ejecucion_ma, ejecucion_em
    
    def _acumular_ejecucion_hijos(
        self,
        codigo: str,
        rubros: List[ResumenModificacionesRubro],
        ejecucion_dict: dict
    ) -> Decimal:
        """Suma la ejecución del rubro + todos sus descendientes"""
        total = Decimal('0')
        for rubro in rubros:
            if rubro.codigo_completo == codigo or rubro.codigo_completo.startswith(codigo + '.'):
                total += ejecucion_dict.get(rubro.rubro_id, Decimal('0'))
        return total
    
    def _generar_excel(
        self,
        rubros: List[ResumenModificacionesRubro],
        ejecucion_ma: dict,
        ejecucion_em: dict,
        vigencia: int,
        mes_hasta: int
    ) -> Tuple[BytesIO, str]:
        """
        Genera el reporte en formato Excel
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Ejecución Ingresos"
        
        # ===== ESTILOS =====
        titulo_font = Font(bold=True, size=14, color="000000")
        titulo_alignment = Alignment(horizontal="center", vertical="center")
        subtitulo_font = Font(bold=True, size=11, color="333333")
        info_font = Font(size=10, color="444444")
        info_bold = Font(bold=True, size=10, color="333333")
        
        # Headers de tabla
        header_font = Font(bold=True, size=9, color="FFFFFF")
        header_fill = PatternFill(start_color="334155", end_color="334155", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
        # Subheaders por sección
        adiciones_fill = PatternFill(start_color="3B82F6", end_color="3B82F6", fill_type="solid")
        reducciones_fill = PatternFill(start_color="F97316", end_color="F97316", fill_type="solid")
        ejecucion_fill = PatternFill(start_color="10B981", end_color="10B981", fill_type="solid")
        saldo_final_fill = PatternFill(start_color="22C55E", end_color="22C55E", fill_type="solid")
        por_ejecutar_fill = PatternFill(start_color="F59E0B", end_color="F59E0B", fill_type="solid")
        
        # Celdas de datos
        data_font = Font(size=8)
        data_alignment = Alignment(horizontal="right", vertical="center")
        codigo_alignment = Alignment(horizontal="left", vertical="center")
        
        # Filas de totales
        total_font = Font(bold=True, size=8)
        total_fill = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
        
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
                pass
        
        # Nombre de la empresa
        ws.merge_cells('B1:N1')
        cell = ws.cell(row=1, column=2)
        cell.value = self.empresa.razon_social_o_nombre.upper()
        cell.font = titulo_font
        cell.alignment = titulo_alignment
        
        # NIT
        ws.merge_cells('B2:N2')
        cell = ws.cell(row=2, column=2)
        cell.value = f"NIT: {self.empresa.nit}"
        cell.font = info_bold
        cell.alignment = Alignment(horizontal="center")
        
        # Dirección
        ws.merge_cells('B3:N3')
        cell = ws.cell(row=3, column=2)
        cell.value = self.empresa.direccion_completa
        cell.font = info_font
        cell.alignment = Alignment(horizontal="center")
        
        row = 5
        
        # ===== TÍTULO DEL REPORTE =====
        ws.merge_cells(f'A{row}:N{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = "REPORTE DE EJECUCIÓN PRESUPUESTAL DE INGRESOS"
        cell.font = subtitulo_font
        cell.alignment = titulo_alignment
        
        row += 1
        mes_nombre = MESES_ESPAÑOL[mes_hasta]
        ws.merge_cells(f'A{row}:N{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = f"Vigencia {vigencia} - Acumulado hasta {mes_nombre}"
        cell.font = info_font
        cell.alignment = titulo_alignment
        
        row += 1
        ws.merge_cells(f'A{row}:N{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')}"
        cell.font = Font(size=9, italic=True, color="666666")
        cell.alignment = titulo_alignment
        
        row += 2
        
        # ===== ENCABEZADOS DE TABLA =====
        headers_row_1 = row
        headers_row_2 = row + 1
        
        # Fila 1: Grupos principales
        # Artículo (A)
        ws.cell(row=headers_row_1, column=1, value='Artículo').font = header_font
        ws.cell(row=headers_row_1, column=1).fill = header_fill
        ws.cell(row=headers_row_1, column=1).alignment = header_alignment
        ws.cell(row=headers_row_1, column=1).border = border
        ws.merge_cells(f'A{headers_row_1}:A{headers_row_2}')
        
        # Detalle (B)
        ws.cell(row=headers_row_1, column=2, value='Detalle').font = header_font
        ws.cell(row=headers_row_1, column=2).fill = header_fill
        ws.cell(row=headers_row_1, column=2).alignment = header_alignment
        ws.cell(row=headers_row_1, column=2).border = border
        ws.merge_cells(f'B{headers_row_1}:B{headers_row_2}')
        
        # Saldo Inicial (C)
        ws.cell(row=headers_row_1, column=3, value='Saldo\nInicial').font = header_font
        ws.cell(row=headers_row_1, column=3).fill = header_fill
        ws.cell(row=headers_row_1, column=3).alignment = header_alignment
        ws.cell(row=headers_row_1, column=3).border = border
        ws.merge_cells(f'C{headers_row_1}:C{headers_row_2}')
        
        # Adiciones (D, E, F)
        ws.cell(row=headers_row_1, column=4, value='Adiciones').font = header_font
        ws.cell(row=headers_row_1, column=4).fill = adiciones_fill
        ws.cell(row=headers_row_1, column=4).alignment = header_alignment
        ws.cell(row=headers_row_1, column=4).border = border
        ws.merge_cells(f'D{headers_row_1}:F{headers_row_1}')
        
        for col, val in [(4, 'M.A.'), (5, 'E.M.'), (6, 'Total')]:
            cell = ws.cell(row=headers_row_2, column=col, value=val)
            cell.font = header_font
            cell.fill = adiciones_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Reducciones (G, H, I)
        ws.cell(row=headers_row_1, column=7, value='Reducciones').font = header_font
        ws.cell(row=headers_row_1, column=7).fill = reducciones_fill
        ws.cell(row=headers_row_1, column=7).alignment = header_alignment
        ws.cell(row=headers_row_1, column=7).border = border
        ws.merge_cells(f'G{headers_row_1}:I{headers_row_1}')
        
        for col, val in [(7, 'M.A.'), (8, 'E.M.'), (9, 'Total')]:
            cell = ws.cell(row=headers_row_2, column=col, value=val)
            cell.font = header_font
            cell.fill = reducciones_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Saldo Final (J)
        ws.cell(row=headers_row_1, column=10, value='Saldo\nFinal').font = header_font
        ws.cell(row=headers_row_1, column=10).fill = saldo_final_fill
        ws.cell(row=headers_row_1, column=10).alignment = header_alignment
        ws.cell(row=headers_row_1, column=10).border = border
        ws.merge_cells(f'J{headers_row_1}:J{headers_row_2}')
        
        # Ejecución/Recaudos (K, L, M)
        ws.cell(row=headers_row_1, column=11, value='Ejecución (Recaudos)').font = header_font
        ws.cell(row=headers_row_1, column=11).fill = ejecucion_fill
        ws.cell(row=headers_row_1, column=11).alignment = header_alignment
        ws.cell(row=headers_row_1, column=11).border = border
        ws.merge_cells(f'K{headers_row_1}:M{headers_row_1}')
        
        for col, val in [(11, 'M.A.'), (12, 'E.M.'), (13, 'Total')]:
            cell = ws.cell(row=headers_row_2, column=col, value=val)
            cell.font = header_font
            cell.fill = ejecucion_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Presupuesto por Ejecutar (N)
        ws.cell(row=headers_row_1, column=14, value='Presupuesto\npor Ejecutar').font = header_font
        ws.cell(row=headers_row_1, column=14).fill = por_ejecutar_fill
        ws.cell(row=headers_row_1, column=14).alignment = header_alignment
        ws.cell(row=headers_row_1, column=14).border = border
        ws.merge_cells(f'N{headers_row_1}:N{headers_row_2}')
        
        ws.row_dimensions[headers_row_1].height = 25
        ws.row_dimensions[headers_row_2].height = 20
        
        row = headers_row_2 + 1
        
        # ===== DATOS =====
        totales = {
            'presupuesto_inicial': Decimal('0'),
            'adiciones_ma': Decimal('0'),
            'adiciones_em': Decimal('0'),
            'adiciones_total': Decimal('0'),
            'reducciones_ma': Decimal('0'),
            'reducciones_em': Decimal('0'),
            'reducciones_total': Decimal('0'),
            'saldo_final': Decimal('0'),
            'ejecucion_ma': Decimal('0'),
            'ejecucion_em': Decimal('0'),
            'ejecucion_total': Decimal('0'),
            'por_ejecutar': Decimal('0')
        }
        
        for rubro in rubros:
            es_total = rubro.nivel <= 2
            
            # Calcular ejecución
            if rubro.tipo == 'A':
                ejec_ma = self._acumular_ejecucion_hijos(rubro.codigo_completo, rubros, ejecucion_ma)
                ejec_em = self._acumular_ejecucion_hijos(rubro.codigo_completo, rubros, ejecucion_em)
            else:
                ejec_ma = ejecucion_ma.get(rubro.rubro_id, Decimal('0'))
                ejec_em = ejecucion_em.get(rubro.rubro_id, Decimal('0'))
            
            ejec_total = ejec_ma + ejec_em
            saldo_final = rubro.presupuesto_modificado
            por_ejecutar = saldo_final - ejec_total
            
            # Acumular totales (solo nivel 1)
            if rubro.nivel == 1:
                totales['presupuesto_inicial'] += rubro.presupuesto_inicial
                totales['adiciones_ma'] += rubro.adiciones_ma
                totales['adiciones_em'] += rubro.adiciones_em
                totales['adiciones_total'] += rubro.total_adiciones
                totales['reducciones_ma'] += rubro.reducciones_ma
                totales['reducciones_em'] += rubro.reducciones_em
                totales['reducciones_total'] += rubro.total_reducciones
                totales['saldo_final'] += saldo_final
                totales['ejecucion_ma'] += ejec_ma
                totales['ejecucion_em'] += ejec_em
                totales['ejecucion_total'] += ejec_total
                totales['por_ejecutar'] += por_ejecutar
            
            # Código
            cell = ws.cell(row=row, column=1, value=rubro.codigo_completo)
            cell.font = total_font if es_total else data_font
            cell.alignment = codigo_alignment
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Detalle
            indent = "  " * (rubro.nivel - 1)
            cell = ws.cell(row=row, column=2, value=f"{indent}{rubro.nombre_cuenta}")
            cell.font = total_font if es_total else data_font
            cell.alignment = Alignment(horizontal="left", vertical="center")
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Saldo Inicial
            cell = ws.cell(row=row, column=3, value=m2(rubro.presupuesto_inicial))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Adiciones
            for col, val in [(4, rubro.adiciones_ma), (5, rubro.adiciones_em), (6, rubro.total_adiciones)]:
                cell = ws.cell(row=row, column=col, value=m2(val))
                cell.font = total_font if es_total else data_font
                cell.alignment = data_alignment
                cell.number_format = '#,##0.00'
                cell.border = border
                if es_total:
                    cell.fill = total_fill
            
            # Reducciones
            for col, val in [(7, rubro.reducciones_ma), (8, rubro.reducciones_em), (9, rubro.total_reducciones)]:
                cell = ws.cell(row=row, column=col, value=m2(val))
                cell.font = total_font if es_total else data_font
                cell.alignment = data_alignment
                cell.number_format = '#,##0.00'
                cell.border = border
                if es_total:
                    cell.fill = total_fill
            
            # Saldo Final
            cell = ws.cell(row=row, column=10, value=m2(saldo_final))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Ejecución
            for col, val in [(11, ejec_ma), (12, ejec_em), (13, ejec_total)]:
                cell = ws.cell(row=row, column=col, value=m2(val))
                cell.font = total_font if es_total else data_font
                cell.alignment = data_alignment
                cell.number_format = '#,##0.00'
                cell.border = border
                if es_total:
                    cell.fill = total_fill
            
            # Presupuesto por Ejecutar
            cell = ws.cell(row=row, column=14, value=m2(por_ejecutar))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            row += 1
        
        # ===== FILA DE TOTALES =====
        row += 1
        totales_fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
        totales_font = Font(bold=True, size=9, color="FFFFFF")
        
        ws.cell(row=row, column=1, value='TOTALES').font = totales_font
        ws.cell(row=row, column=1).fill = totales_fill
        ws.cell(row=row, column=1).border = border
        ws.merge_cells(f'A{row}:B{row}')
        ws.cell(row=row, column=2).fill = totales_fill
        ws.cell(row=row, column=2).border = border
        
        for col, key in [
            (3, 'presupuesto_inicial'),
            (4, 'adiciones_ma'),
            (5, 'adiciones_em'),
            (6, 'adiciones_total'),
            (7, 'reducciones_ma'),
            (8, 'reducciones_em'),
            (9, 'reducciones_total'),
            (10, 'saldo_final'),
            (11, 'ejecucion_ma'),
            (12, 'ejecucion_em'),
            (13, 'ejecucion_total'),
            (14, 'por_ejecutar')
        ]:
            cell = ws.cell(row=row, column=col, value=m2(totales[key]))
            cell.font = totales_font
            cell.fill = totales_fill
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
        
        # ===== ANCHOS DE COLUMNA =====
        column_widths = {
            'A': 15,   # Artículo
            'B': 45,   # Detalle
            'C': 16,   # Saldo Inicial
            'D': 14,   # Adiciones M.A.
            'E': 14,   # Adiciones E.M.
            'F': 14,   # Adiciones Total
            'G': 14,   # Reducciones M.A.
            'H': 14,   # Reducciones E.M.
            'I': 14,   # Reducciones Total
            'J': 16,   # Saldo Final
            'K': 14,   # Ejecución M.A.
            'L': 14,   # Ejecución E.M.
            'M': 14,   # Ejecución Total
            'N': 16,   # Por Ejecutar
        }
        
        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width
        
        # ===== PIE DE PÁGINA =====
        row += 2
        ws.cell(row=row, column=1, value=f"Total rubros: {len(rubros)}")
        ws.cell(row=row, column=1).font = Font(bold=True, size=9)
        
        row += 1
        ws.cell(row=row, column=1, value="M.A. = Meses Anteriores (acumulado) | E.M. = Este Mes")
        ws.cell(row=row, column=1).font = Font(italic=True, size=8, color="666666")
        
        row += 1
        ws.cell(row=row, column=1, value="Sistema GESPRECON - Gestión Presupuestal")
        ws.cell(row=row, column=1).font = Font(italic=True, size=8, color="999999")
        
        # Guardar en buffer
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        
        # Nombre del archivo
        fecha = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"ejecucion_ingresos_{vigencia}_{mes_nombre.lower()}_{fecha}.xlsx"
        
        return buffer, filename
