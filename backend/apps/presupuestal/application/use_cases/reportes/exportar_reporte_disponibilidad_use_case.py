"""
Use Case: Exportar Reporte de Disponibilidad Presupuestal
Sistema de Gestión Presupuestal - GESPRECON

Genera reportes en Excel con:
- Encabezado con datos de la empresa
- Información del período del reporte
- Tabla con:
  - Apropiación Inicial
  - Modificaciones (Adiciones M.A./E.M./Total, Reducciones M.A./E.M./Total)
  - Créditos y Contracréditos
  - Apropiación Final (Presupuesto Modificado)
  - CDPs Certificados (M.A., E.M., Total)
  - Saldo Disponible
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
from django.db.models import Sum, Q

from apps.presupuestal.domain.services.saldo_presupuestal_service import (
    SaldoPresupuestalService,
    ResumenModificacionesRubro
)
from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal, CDPDetalle
from apps.comun.models.empresa import Empresa


# Nombres de meses en español
MESES_ESPAÑOL = [
    '', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
]


class ExportarReporteDisponibilidadPresupuestalUseCase:
    """
    Caso de uso para exportar reporte de disponibilidad presupuestal
    a formato Excel
    
    Incluye:
    - Apropiación Inicial
    - Modificaciones (Adiciones/Reducciones con M.A., E.M., Total)
    - Créditos y Contracréditos
    - Apropiación Final
    - CDPs Certificados (M.A., E.M., Total)
    - Saldo Disponible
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
            tipo_presupuesto='GASTO',  # Disponibilidad es solo para gastos
            fecha_ma_inicio=fecha_ma_inicio,
            fecha_ma_fin=fecha_ma_fin,
            fecha_em_inicio=fecha_em_inicio,
            fecha_em_fin=fecha_em_fin
        )
        
        # Calcular totales jerárquicos
        rubros = SaldoPresupuestalService.calcular_totales_jerarquicos(rubros)
        rubros.sort(key=lambda x: x.codigo_completo)
        
        # Obtener CDPs certificados
        cdps_ma, cdps_em = self._obtener_cdps_certificados(
            vigencia, fecha_ma_inicio, fecha_ma_fin, fecha_em_inicio, fecha_em_fin, rubros
        )
        
        # Generar Excel
        return self._generar_excel(
            rubros, cdps_ma, cdps_em, vigencia, mes_hasta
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
    
    def _obtener_cdps_certificados(
        self,
        vigencia: int,
        fecha_ma_inicio: Optional[date],
        fecha_ma_fin: Optional[date],
        fecha_em_inicio: date,
        fecha_em_fin: date,
        rubros: List[ResumenModificacionesRubro]
    ) -> Tuple[dict, dict]:
        """
        Obtiene los CDPs certificados agrupados por rubro
        y acumula jerárquicamente
        
        Returns:
            Tuple con (cdps_ma_acumulado, cdps_em_acumulado)
        """
        # CDPs certificados de Meses Anteriores (M.A.)
        cdps_ma_por_rubro = {}
        if fecha_ma_inicio and fecha_ma_fin:
            filtro_ma = Q(
                cdp__estado='CERTIFICADO',
                cdp__vigencia_fiscal=vigencia,
                cdp__empresa_id=self.empresa.id,
                cdp__fecha_expedicion__gte=fecha_ma_inicio,
                cdp__fecha_expedicion__lte=fecha_ma_fin
            )
            
            cdps_ma = CDPDetalle.objects.filter(filtro_ma).values(
                'rubro_presupuestal_id'
            ).annotate(total=Sum('valor'))
            
            for detalle in cdps_ma:
                rubro_id = detalle['rubro_presupuestal_id']
                if rubro_id:
                    cdps_ma_por_rubro[rubro_id] = detalle['total'] or Decimal('0')
        
        # CDPs certificados de Este Mes/Período (E.M.)
        cdps_em_por_rubro = {}
        filtro_em = Q(
            cdp__estado='CERTIFICADO',
            cdp__vigencia_fiscal=vigencia,
            cdp__empresa_id=self.empresa.id,
            cdp__fecha_expedicion__gte=fecha_em_inicio,
            cdp__fecha_expedicion__lte=fecha_em_fin
        )
        
        cdps_em = CDPDetalle.objects.filter(filtro_em).values(
            'rubro_presupuestal_id'
        ).annotate(total=Sum('valor'))
        
        for detalle in cdps_em:
            rubro_id = detalle['rubro_presupuestal_id']
            if rubro_id:
                cdps_em_por_rubro[rubro_id] = detalle['total'] or Decimal('0')
        
        # Crear diccionarios para acumular CDPs por código de rubro
        cdps_ma_acumulado = {}
        cdps_em_acumulado = {}
        
        # Inicializar con valores de rubros de detalle (tipo 'C')
        for rubro in rubros:
            if rubro.tipo == 'C':
                cdps_ma_acumulado[rubro.codigo_completo] = cdps_ma_por_rubro.get(rubro.rubro_id, Decimal('0'))
                cdps_em_acumulado[rubro.codigo_completo] = cdps_em_por_rubro.get(rubro.rubro_id, Decimal('0'))
            else:
                cdps_ma_acumulado[rubro.codigo_completo] = Decimal('0')
                cdps_em_acumulado[rubro.codigo_completo] = Decimal('0')
        
        # Acumular de abajo hacia arriba (bottom-up)
        nivel_max = max(r.nivel for r in rubros) if rubros else 0
        
        for nivel_actual in range(nivel_max, 0, -1):
            for rubro in rubros:
                if rubro.nivel == nivel_actual:
                    codigo = rubro.codigo_completo
                    partes = codigo.split('.')
                    
                    if len(partes) > 1:
                        codigo_padre = '.'.join(partes[:-1])
                        if codigo_padre in cdps_ma_acumulado:
                            cdps_ma_acumulado[codigo_padre] += cdps_ma_acumulado.get(codigo, Decimal('0'))
                            cdps_em_acumulado[codigo_padre] += cdps_em_acumulado.get(codigo, Decimal('0'))
        
        return cdps_ma_acumulado, cdps_em_acumulado
    
    def _generar_excel(
        self,
        rubros: List[ResumenModificacionesRubro],
        cdps_ma: dict,
        cdps_em: dict,
        vigencia: int,
        mes_hasta: int
    ) -> Tuple[BytesIO, str]:
        """
        Genera el reporte en formato Excel
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Disponibilidad Presupuestal"
        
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
        creditos_fill = PatternFill(start_color="14B8A6", end_color="14B8A6", fill_type="solid")
        contracreditos_fill = PatternFill(start_color="A855F7", end_color="A855F7", fill_type="solid")
        apropiacion_fill = PatternFill(start_color="6366F1", end_color="6366F1", fill_type="solid")
        cdps_fill = PatternFill(start_color="0EA5E9", end_color="0EA5E9", fill_type="solid")
        disponible_fill = PatternFill(start_color="22C55E", end_color="22C55E", fill_type="solid")
        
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
        
        # Nombre de la empresa - columna L para abarcar todas las columnas (ahora son 12)
        ws.merge_cells('B1:L1')
        cell = ws.cell(row=1, column=2)
        cell.value = self.empresa.razon_social_o_nombre.upper()
        cell.font = titulo_font
        cell.alignment = titulo_alignment
        
        # NIT
        ws.merge_cells('B2:L2')
        cell = ws.cell(row=2, column=2)
        cell.value = f"NIT: {self.empresa.nit}"
        cell.font = info_bold
        cell.alignment = Alignment(horizontal="center")
        
        # Dirección
        ws.merge_cells('B3:L3')
        cell = ws.cell(row=3, column=2)
        cell.value = self.empresa.direccion_completa
        cell.font = info_font
        cell.alignment = Alignment(horizontal="center")
        
        row = 5
        
        # ===== TÍTULO DEL REPORTE =====
        ws.merge_cells(f'A{row}:L{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = "REPORTE DE DISPONIBILIDAD PRESUPUESTAL"
        cell.font = subtitulo_font
        cell.alignment = titulo_alignment
        
        row += 1
        mes_nombre = MESES_ESPAÑOL[mes_hasta]
        ws.merge_cells(f'A{row}:L{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = f"Vigencia {vigencia} - Acumulado hasta {mes_nombre}"
        cell.font = info_font
        cell.alignment = titulo_alignment
        
        row += 1
        ws.merge_cells(f'A{row}:L{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')}"
        cell.font = Font(size=9, italic=True, color="666666")
        cell.alignment = titulo_alignment
        
        row += 2
        
        # ===== ENCABEZADOS DE TABLA =====
        # Nueva estructura de columnas (12 columnas total):
        # A: Artículo, B: Detalle, C: Apropiación Inicial
        # D: Adiciones (Total), E: Reducciones (Total)
        # F: Créditos, G: Contracréditos
        # H: Apropiación Final
        # I-K: CDPs Certificados (M.A., E.M., Total)
        # L: Saldo Disponible
        
        headers_row_1 = row
        headers_row_2 = row + 1
        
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
        
        # Apropiación Inicial (C)
        ws.cell(row=headers_row_1, column=3, value='Apropiación\nInicial').font = header_font
        ws.cell(row=headers_row_1, column=3).fill = header_fill
        ws.cell(row=headers_row_1, column=3).alignment = header_alignment
        ws.cell(row=headers_row_1, column=3).border = border
        ws.merge_cells(f'C{headers_row_1}:C{headers_row_2}')
        
        # Adiciones Total (D) - Solo columna Total
        ws.cell(row=headers_row_1, column=4, value='Adiciones').font = header_font
        ws.cell(row=headers_row_1, column=4).fill = adiciones_fill
        ws.cell(row=headers_row_1, column=4).alignment = header_alignment
        ws.cell(row=headers_row_1, column=4).border = border
        ws.merge_cells(f'D{headers_row_1}:D{headers_row_2}')
        
        # Reducciones Total (E) - Solo columna Total
        ws.cell(row=headers_row_1, column=5, value='Reducciones').font = header_font
        ws.cell(row=headers_row_1, column=5).fill = reducciones_fill
        ws.cell(row=headers_row_1, column=5).alignment = header_alignment
        ws.cell(row=headers_row_1, column=5).border = border
        ws.merge_cells(f'E{headers_row_1}:E{headers_row_2}')
        
        # Créditos (F)
        ws.cell(row=headers_row_1, column=6, value='Créditos').font = header_font
        ws.cell(row=headers_row_1, column=6).fill = creditos_fill
        ws.cell(row=headers_row_1, column=6).alignment = header_alignment
        ws.cell(row=headers_row_1, column=6).border = border
        ws.merge_cells(f'F{headers_row_1}:F{headers_row_2}')
        
        # Contracréditos (G)
        ws.cell(row=headers_row_1, column=7, value='Contra\nCréditos').font = header_font
        ws.cell(row=headers_row_1, column=7).fill = contracreditos_fill
        ws.cell(row=headers_row_1, column=7).alignment = header_alignment
        ws.cell(row=headers_row_1, column=7).border = border
        ws.merge_cells(f'G{headers_row_1}:G{headers_row_2}')
        
        # Apropiación Final (H)
        ws.cell(row=headers_row_1, column=8, value='Apropiación\nFinal').font = header_font
        ws.cell(row=headers_row_1, column=8).fill = apropiacion_fill
        ws.cell(row=headers_row_1, column=8).alignment = header_alignment
        ws.cell(row=headers_row_1, column=8).border = border
        ws.merge_cells(f'H{headers_row_1}:H{headers_row_2}')
        
        # CDPs Certificados (I, J, K)
        ws.cell(row=headers_row_1, column=9, value='CDPs Certificados').font = header_font
        ws.cell(row=headers_row_1, column=9).fill = cdps_fill
        ws.cell(row=headers_row_1, column=9).alignment = header_alignment
        ws.cell(row=headers_row_1, column=9).border = border
        ws.merge_cells(f'I{headers_row_1}:K{headers_row_1}')
        
        for col, val in [(9, 'M.A.'), (10, 'E.M.'), (11, 'Total')]:
            cell = ws.cell(row=headers_row_2, column=col, value=val)
            cell.font = header_font
            cell.fill = cdps_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Saldo Disponible (L)
        ws.cell(row=headers_row_1, column=12, value='Saldo\nDisponible').font = header_font
        ws.cell(row=headers_row_1, column=12).fill = disponible_fill
        ws.cell(row=headers_row_1, column=12).alignment = header_alignment
        ws.cell(row=headers_row_1, column=12).border = border
        ws.merge_cells(f'L{headers_row_1}:L{headers_row_2}')
        
        ws.row_dimensions[headers_row_1].height = 25
        ws.row_dimensions[headers_row_2].height = 20
        
        row = headers_row_2 + 1
        
        # ===== DATOS =====
        totales = {
            'presupuesto_inicial': Decimal('0'),
            'adiciones_total': Decimal('0'),
            'reducciones_total': Decimal('0'),
            'creditos': Decimal('0'),
            'contracreditos': Decimal('0'),
            'apropiacion_final': Decimal('0'),
            'cdps_ma': Decimal('0'),
            'cdps_em': Decimal('0'),
            'cdps_total': Decimal('0'),
            'saldo_disponible': Decimal('0')
        }
        
        for rubro in rubros:
            es_total = rubro.nivel <= 2
            
            # Obtener CDPs certificados
            cdp_ma = cdps_ma.get(rubro.codigo_completo, Decimal('0'))
            cdp_em = cdps_em.get(rubro.codigo_completo, Decimal('0'))
            cdp_total = cdp_ma + cdp_em
            
            saldo_disponible = rubro.presupuesto_modificado - cdp_total
            
            # Acumular totales (solo nivel 1)
            if rubro.nivel == 1:
                totales['presupuesto_inicial'] += rubro.presupuesto_inicial
                totales['adiciones_total'] += rubro.total_adiciones
                totales['reducciones_total'] += rubro.total_reducciones
                totales['creditos'] += rubro.creditos
                totales['contracreditos'] += rubro.contracreditos
                totales['apropiacion_final'] += rubro.presupuesto_modificado
                totales['cdps_ma'] += cdp_ma
                totales['cdps_em'] += cdp_em
                totales['cdps_total'] += cdp_total
                totales['saldo_disponible'] += saldo_disponible
            
            # Código (A)
            cell = ws.cell(row=row, column=1, value=rubro.codigo_completo)
            cell.font = total_font if es_total else data_font
            cell.alignment = codigo_alignment
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Detalle (B)
            indent = "  " * (rubro.nivel - 1)
            cell = ws.cell(row=row, column=2, value=f"{indent}{rubro.nombre_cuenta}")
            cell.font = total_font if es_total else data_font
            cell.alignment = Alignment(horizontal="left", vertical="center")
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Apropiación Inicial (C)
            cell = ws.cell(row=row, column=3, value=m2(rubro.presupuesto_inicial))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Adiciones Total (D) - Solo Total
            cell = ws.cell(row=row, column=4, value=m2(rubro.total_adiciones))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Reducciones Total (E) - Solo Total
            cell = ws.cell(row=row, column=5, value=m2(rubro.total_reducciones))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Créditos (F)
            cell = ws.cell(row=row, column=6, value=m2(rubro.creditos))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Contracréditos (G)
            cell = ws.cell(row=row, column=7, value=m2(rubro.contracreditos))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Apropiación Final (H)
            cell = ws.cell(row=row, column=8, value=m2(rubro.presupuesto_modificado))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # CDPs Certificados (I, J, K) - M.A., E.M., Total
            for col, val in [(9, cdp_ma), (10, cdp_em), (11, cdp_total)]:
                cell = ws.cell(row=row, column=col, value=m2(val))
                cell.font = total_font if es_total else data_font
                cell.alignment = data_alignment
                cell.number_format = '#,##0.00'
                cell.border = border
                if es_total:
                    cell.fill = total_fill
            
            # Saldo Disponible (L)
            cell = ws.cell(row=row, column=12, value=m2(saldo_disponible))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            # Colorear según valor positivo/negativo
            if saldo_disponible < 0:
                cell.font = Font(bold=es_total, size=8, color="DC2626")
            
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
            (4, 'adiciones_total'),
            (5, 'reducciones_total'),
            (6, 'creditos'),
            (7, 'contracreditos'),
            (8, 'apropiacion_final'),
            (9, 'cdps_ma'),
            (10, 'cdps_em'),
            (11, 'cdps_total'),
            (12, 'saldo_disponible')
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
            'B': 40,   # Detalle
            'C': 16,   # Apropiación Inicial
            'D': 15,   # Adiciones Total
            'E': 15,   # Reducciones Total
            'F': 14,   # Créditos
            'G': 14,   # Contracréditos
            'H': 16,   # Apropiación Final
            'I': 14,   # CDPs M.A.
            'J': 14,   # CDPs E.M.
            'K': 14,   # CDPs Total
            'L': 16,   # Saldo Disponible
        }
        
        for col, width in column_widths.items():
            ws.column_dimensions[col].width = width
        
        # ===== PIE DE PÁGINA =====
        row += 2
        ws.cell(row=row, column=1, value=f"Total rubros: {len(rubros)}")
        ws.cell(row=row, column=1).font = Font(bold=True, size=9)
        
        row += 1
        ws.cell(row=row, column=1, value="M.A. = Meses Anteriores (acumulado) | E.M. = Este Mes/Período")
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
        filename = f"disponibilidad_presupuestal_{vigencia}_{mes_nombre.lower()}_{fecha}.xlsx"
        
        return buffer, filename
