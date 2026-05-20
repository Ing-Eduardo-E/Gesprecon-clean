"""
Use Case: Exportar Reporte de Ejecución Presupuestal de Gastos
Sistema de Gestión Presupuestal - GESPRECON

Genera reportes en Excel con:
- Encabezado con datos de la empresa
- Información del período del reporte
- Tabla con 20 columnas (coincide exactamente con la tabla del frontend):
  - Artículo (código del rubro)
  - Descripción (nombre del rubro)
  - Apropiación Inicial
  - Adiciones (M.A., E.M., Total)
  - Reducciones (M.A., E.M., Total)
  - Créditos
  - Contracréditos
  - Apropiación Final (Presupuesto Modificado)
  - Compromisos/RPs (M.A., E.M., Total)
  - Pagos/PPs (M.A., E.M., Total)
  - Saldo Apropiación (Apropiación Final - Compromisos Total)
  - Saldo Por Pagar (Compromisos Total - Pagos Total)
"""
from typing import Literal, Tuple, List, Optional
from io import BytesIO
from datetime import date, datetime
from decimal import Decimal
from apps.comun.utils.money import m2
import calendar
import os

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.drawing.image import Image as OpenpyxlImage
from django.db.models import Sum, Q

from apps.presupuestal.domain.services.saldo_presupuestal_service import (
    SaldoPresupuestalService,
    ResumenModificacionesRubro
)
from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal, RPDetalleRubro
from apps.presupuestal.infrastructure.models.pagos import PagoPresupuestal, PPDetalleRubro, EstadoPP
from apps.comun.models.empresa import Empresa


# Nombres de meses en español
MESES_ESPAÑOL = [
    '', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
]


class ExportarReporteEjecucionGastosUseCase:
    """
    Caso de uso para exportar reporte de ejecución presupuestal de gastos
    a formato Excel
    
    Incluye:
    - Apropiación Inicial
    - Modificaciones (Adiciones/Reducciones Total)
    - Créditos y Contracréditos
    - Apropiación Final
    - Compromisos/RPs (M.A., E.M., Total)
    - Pagos/PPs (M.A., E.M., Total)
    - Saldo Apropiación
    - Saldo Por Pagar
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
            tipo_presupuesto='GASTO',
            fecha_ma_inicio=fecha_ma_inicio,
            fecha_ma_fin=fecha_ma_fin,
            fecha_em_inicio=fecha_em_inicio,
            fecha_em_fin=fecha_em_fin
        )
        
        # Calcular totales jerárquicos
        rubros = SaldoPresupuestalService.calcular_totales_jerarquicos(rubros)
        rubros.sort(key=lambda x: x.codigo_completo)
        
        # Obtener Compromisos (RPs) y Pagos (OPs/PPs)
        compromisos_ma, compromisos_em = self._obtener_compromisos(
            vigencia, fecha_ma_inicio, fecha_ma_fin, fecha_em_inicio, fecha_em_fin, rubros
        )
        pagos_ma, pagos_em = self._obtener_pagos(
            vigencia, fecha_ma_inicio, fecha_ma_fin, fecha_em_inicio, fecha_em_fin, rubros
        )
        
        # Generar Excel
        return self._generar_excel(
            rubros, compromisos_ma, compromisos_em, pagos_ma, pagos_em, vigencia, mes_hasta
        )
    
    def _calcular_fechas(
        self,
        vigencia: int,
        mes_hasta: int
    ) -> Tuple[Optional[date], Optional[date], date, date]:
        """
        Calcula los rangos de fechas para M.A. y E.M.
        """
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
    
    def _obtener_compromisos(
        self,
        vigencia: int,
        fecha_ma_inicio: Optional[date],
        fecha_ma_fin: Optional[date],
        fecha_em_inicio: date,
        fecha_em_fin: date,
        rubros: List[ResumenModificacionesRubro]
    ) -> Tuple[dict, dict]:
        """
        Obtiene los Compromisos (RPs expedidos) agrupados por rubro
        y acumula jerárquicamente
        
        Returns:
            Tuple con (compromisos_ma_acumulado, compromisos_em_acumulado)
        """
        # RPs de Meses Anteriores (M.A.)
        compromisos_ma_por_rubro = {}
        if fecha_ma_inicio and fecha_ma_fin:
            filtro_ma = Q(
                rp__estado__in=['EXPEDIDO', 'PARCIALMENTE_EJECUTADO', 'EJECUTADO'],
                rp__vigencia_fiscal=vigencia,
                rp__empresa_id=self.empresa.id,
                rp__fecha_expedicion__gte=fecha_ma_inicio,
                rp__fecha_expedicion__lte=fecha_ma_fin
            )
            
            rps_ma = RPDetalleRubro.objects.filter(filtro_ma).values(
                'rubro_presupuestal_id'
            ).annotate(total=Sum('valor'))
            
            for detalle in rps_ma:
                rubro_id = detalle['rubro_presupuestal_id']
                if rubro_id:
                    compromisos_ma_por_rubro[rubro_id] = detalle['total'] or Decimal('0')
        
        # RPs de Este Mes/Período (E.M.)
        compromisos_em_por_rubro = {}
        filtro_em = Q(
            rp__estado__in=['EXPEDIDO', 'PARCIALMENTE_EJECUTADO', 'EJECUTADO'],
            rp__vigencia_fiscal=vigencia,
            rp__empresa_id=self.empresa.id,
            rp__fecha_expedicion__gte=fecha_em_inicio,
            rp__fecha_expedicion__lte=fecha_em_fin
        )
        
        rps_em = RPDetalleRubro.objects.filter(filtro_em).values(
            'rubro_presupuestal_id'
        ).annotate(total=Sum('valor'))
        
        for detalle in rps_em:
            rubro_id = detalle['rubro_presupuestal_id']
            if rubro_id:
                compromisos_em_por_rubro[rubro_id] = detalle['total'] or Decimal('0')
        
        # Crear diccionarios para acumular por código de rubro
        compromisos_ma_acumulado = {}
        compromisos_em_acumulado = {}
        
        # Inicializar con valores de rubros de detalle (tipo 'C')
        for rubro in rubros:
            if rubro.tipo == 'C':
                compromisos_ma_acumulado[rubro.codigo_completo] = compromisos_ma_por_rubro.get(rubro.rubro_id, Decimal('0'))
                compromisos_em_acumulado[rubro.codigo_completo] = compromisos_em_por_rubro.get(rubro.rubro_id, Decimal('0'))
            else:
                compromisos_ma_acumulado[rubro.codigo_completo] = Decimal('0')
                compromisos_em_acumulado[rubro.codigo_completo] = Decimal('0')
        
        # Acumular de abajo hacia arriba (bottom-up)
        nivel_max = max(r.nivel for r in rubros) if rubros else 0
        
        for nivel_actual in range(nivel_max, 0, -1):
            for rubro in rubros:
                if rubro.nivel == nivel_actual:
                    codigo = rubro.codigo_completo
                    partes = codigo.split('.')
                    
                    if len(partes) > 1:
                        codigo_padre = '.'.join(partes[:-1])
                        if codigo_padre in compromisos_ma_acumulado:
                            compromisos_ma_acumulado[codigo_padre] += compromisos_ma_acumulado.get(codigo, Decimal('0'))
                            compromisos_em_acumulado[codigo_padre] += compromisos_em_acumulado.get(codigo, Decimal('0'))
        
        return compromisos_ma_acumulado, compromisos_em_acumulado
    
    def _obtener_pagos(
        self,
        vigencia: int,
        fecha_ma_inicio: Optional[date],
        fecha_ma_fin: Optional[date],
        fecha_em_inicio: date,
        fecha_em_fin: date,
        rubros: List[ResumenModificacionesRubro]
    ) -> Tuple[dict, dict]:
        """
        Obtiene los Pagos (PPs pagados) agrupados por rubro
        y acumula jerárquicamente
        
        Returns:
            Tuple con (pagos_ma_acumulado, pagos_em_acumulado)
        """
        # PPs de Meses Anteriores (M.A.)
        pagos_ma_por_rubro = {}
        if fecha_ma_inicio and fecha_ma_fin:
            filtro_ma = Q(
                pp__estado=EstadoPP.PAGADO,
                pp__vigencia_fiscal=vigencia,
                pp__empresa_id=self.empresa.id,
                pp__fecha_expedicion__gte=fecha_ma_inicio,
                pp__fecha_expedicion__lte=fecha_ma_fin
            )
            
            pps_ma = PPDetalleRubro.objects.filter(filtro_ma).values(
                'rubro_presupuestal_id'
            ).annotate(total=Sum('valor'))
            
            for detalle in pps_ma:
                rubro_id = detalle['rubro_presupuestal_id']
                if rubro_id:
                    pagos_ma_por_rubro[rubro_id] = detalle['total'] or Decimal('0')
        
        # PPs de Este Mes/Período (E.M.)
        pagos_em_por_rubro = {}
        filtro_em = Q(
            pp__estado=EstadoPP.PAGADO,
            pp__vigencia_fiscal=vigencia,
            pp__empresa_id=self.empresa.id,
            pp__fecha_expedicion__gte=fecha_em_inicio,
            pp__fecha_expedicion__lte=fecha_em_fin
        )
        
        pps_em = PPDetalleRubro.objects.filter(filtro_em).values(
            'rubro_presupuestal_id'
        ).annotate(total=Sum('valor'))
        
        for detalle in pps_em:
            rubro_id = detalle['rubro_presupuestal_id']
            if rubro_id:
                pagos_em_por_rubro[rubro_id] = detalle['total'] or Decimal('0')
        
        # Crear diccionarios para acumular por código de rubro
        pagos_ma_acumulado = {}
        pagos_em_acumulado = {}
        
        # Inicializar con valores de rubros de detalle (tipo 'C')
        for rubro in rubros:
            if rubro.tipo == 'C':
                pagos_ma_acumulado[rubro.codigo_completo] = pagos_ma_por_rubro.get(rubro.rubro_id, Decimal('0'))
                pagos_em_acumulado[rubro.codigo_completo] = pagos_em_por_rubro.get(rubro.rubro_id, Decimal('0'))
            else:
                pagos_ma_acumulado[rubro.codigo_completo] = Decimal('0')
                pagos_em_acumulado[rubro.codigo_completo] = Decimal('0')
        
        # Acumular de abajo hacia arriba (bottom-up)
        nivel_max = max(r.nivel for r in rubros) if rubros else 0
        
        for nivel_actual in range(nivel_max, 0, -1):
            for rubro in rubros:
                if rubro.nivel == nivel_actual:
                    codigo = rubro.codigo_completo
                    partes = codigo.split('.')
                    
                    if len(partes) > 1:
                        codigo_padre = '.'.join(partes[:-1])
                        if codigo_padre in pagos_ma_acumulado:
                            pagos_ma_acumulado[codigo_padre] += pagos_ma_acumulado.get(codigo, Decimal('0'))
                            pagos_em_acumulado[codigo_padre] += pagos_em_acumulado.get(codigo, Decimal('0'))
        
        return pagos_ma_acumulado, pagos_em_acumulado
    
    def _generar_excel(
        self,
        rubros: List[ResumenModificacionesRubro],
        compromisos_ma: dict,
        compromisos_em: dict,
        pagos_ma: dict,
        pagos_em: dict,
        vigencia: int,
        mes_hasta: int
    ) -> Tuple[BytesIO, str]:
        """
        Genera el reporte en formato Excel
        
        Columnas (24 columnas total, igual que la tabla del frontend):
        A: Artículo
        B: Descripción
        C: Apropiación Inicial
        D-F: Adiciones (M.A., E.M., Total)
        G-I: Reducciones (M.A., E.M., Total)
        J-L: Créditos (M.A., E.M., Total)
        M-O: Contracréditos (M.A., E.M., Total)
        P: Apropiación Final
        Q-S: Compromisos (M.A., E.M., Total)
        T-V: Pagos (M.A., E.M., Total)
        W: Saldo Apropiación
        X: Saldo Por Pagar
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Ejecución Gastos"
        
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
        contracreditos_fill = PatternFill(start_color="F43F5E", end_color="F43F5E", fill_type="solid")
        apropiacion_fill = PatternFill(start_color="6366F1", end_color="6366F1", fill_type="solid")
        compromisos_fill = PatternFill(start_color="CA8A04", end_color="CA8A04", fill_type="solid")
        pagos_fill = PatternFill(start_color="16A34A", end_color="16A34A", fill_type="solid")
        saldo_aprop_fill = PatternFill(start_color="0891B2", end_color="0891B2", fill_type="solid")
        saldo_pagar_fill = PatternFill(start_color="9333EA", end_color="9333EA", fill_type="solid")
        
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
        ws.merge_cells('B1:X1')
        cell = ws.cell(row=1, column=2)
        cell.value = self.empresa.razon_social_o_nombre.upper()
        cell.font = titulo_font
        cell.alignment = titulo_alignment
        
        # NIT
        ws.merge_cells('B2:X2')
        cell = ws.cell(row=2, column=2)
        cell.value = f"NIT: {self.empresa.nit}"
        cell.font = info_bold
        cell.alignment = Alignment(horizontal="center")
        
        # Dirección
        ws.merge_cells('B3:X3')
        cell = ws.cell(row=3, column=2)
        cell.value = self.empresa.direccion_completa
        cell.font = info_font
        cell.alignment = Alignment(horizontal="center")
        
        row = 5
        
        # ===== TÍTULO DEL REPORTE =====
        ws.merge_cells(f'A{row}:X{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = "INFORME DE EJECUCIÓN PRESUPUESTAL DE GASTOS"
        cell.font = subtitulo_font
        cell.alignment = titulo_alignment
        
        row += 1
        mes_nombre = MESES_ESPAÑOL[mes_hasta]
        ws.merge_cells(f'A{row}:X{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = f"Vigencia {vigencia} - Acumulado hasta {mes_nombre}"
        cell.font = info_font
        cell.alignment = titulo_alignment
        
        row += 1
        ws.merge_cells(f'A{row}:X{row}')
        cell = ws.cell(row=row, column=1)
        cell.value = f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')}"
        cell.font = Font(size=9, italic=True, color="666666")
        cell.alignment = titulo_alignment
        
        row += 2
        
        # ===== ENCABEZADOS DE TABLA =====
        headers_row_1 = row
        headers_row_2 = row + 1
        
        # Artículo (A)
        ws.cell(row=headers_row_1, column=1, value='Artículo').font = header_font
        ws.cell(row=headers_row_1, column=1).fill = header_fill
        ws.cell(row=headers_row_1, column=1).alignment = header_alignment
        ws.cell(row=headers_row_1, column=1).border = border
        ws.merge_cells(f'A{headers_row_1}:A{headers_row_2}')
        
        # Descripción (B)
        ws.cell(row=headers_row_1, column=2, value='Descripción').font = header_font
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
        
        # Créditos (J, K, L)
        ws.cell(row=headers_row_1, column=10, value='Créditos').font = header_font
        ws.cell(row=headers_row_1, column=10).fill = creditos_fill
        ws.cell(row=headers_row_1, column=10).alignment = header_alignment
        ws.cell(row=headers_row_1, column=10).border = border
        ws.merge_cells(f'J{headers_row_1}:L{headers_row_1}')
        
        for col, val in [(10, 'M.A.'), (11, 'E.M.'), (12, 'Total')]:
            cell = ws.cell(row=headers_row_2, column=col, value=val)
            cell.font = header_font
            cell.fill = creditos_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Contracréditos (M, N, O)
        ws.cell(row=headers_row_1, column=13, value='Contra\nCréditos').font = header_font
        ws.cell(row=headers_row_1, column=13).fill = contracreditos_fill
        ws.cell(row=headers_row_1, column=13).alignment = header_alignment
        ws.cell(row=headers_row_1, column=13).border = border
        ws.merge_cells(f'M{headers_row_1}:O{headers_row_1}')
        
        for col, val in [(13, 'M.A.'), (14, 'E.M.'), (15, 'Total')]:
            cell = ws.cell(row=headers_row_2, column=col, value=val)
            cell.font = header_font
            cell.fill = contracreditos_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Apropiación Final (P)
        ws.cell(row=headers_row_1, column=16, value='Apropiación\nFinal').font = header_font
        ws.cell(row=headers_row_1, column=16).fill = apropiacion_fill
        ws.cell(row=headers_row_1, column=16).alignment = header_alignment
        ws.cell(row=headers_row_1, column=16).border = border
        ws.merge_cells(f'P{headers_row_1}:P{headers_row_2}')
        
        # Compromisos (Q, R, S)
        ws.cell(row=headers_row_1, column=17, value='Compromisos (RPs)').font = header_font
        ws.cell(row=headers_row_1, column=17).fill = compromisos_fill
        ws.cell(row=headers_row_1, column=17).alignment = header_alignment
        ws.cell(row=headers_row_1, column=17).border = border
        ws.merge_cells(f'Q{headers_row_1}:S{headers_row_1}')
        
        for col, val in [(17, 'M.A.'), (18, 'E.M.'), (19, 'Total')]:
            cell = ws.cell(row=headers_row_2, column=col, value=val)
            cell.font = header_font
            cell.fill = compromisos_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Pagos (T, U, V)
        ws.cell(row=headers_row_1, column=20, value='Pagos (PPs)').font = header_font
        ws.cell(row=headers_row_1, column=20).fill = pagos_fill
        ws.cell(row=headers_row_1, column=20).alignment = header_alignment
        ws.cell(row=headers_row_1, column=20).border = border
        ws.merge_cells(f'T{headers_row_1}:V{headers_row_1}')
        
        for col, val in [(20, 'M.A.'), (21, 'E.M.'), (22, 'Total')]:
            cell = ws.cell(row=headers_row_2, column=col, value=val)
            cell.font = header_font
            cell.fill = pagos_fill
            cell.alignment = header_alignment
            cell.border = border
        
        # Saldo Apropiación (W)
        ws.cell(row=headers_row_1, column=23, value='Saldo\nApropiación').font = header_font
        ws.cell(row=headers_row_1, column=23).fill = saldo_aprop_fill
        ws.cell(row=headers_row_1, column=23).alignment = header_alignment
        ws.cell(row=headers_row_1, column=23).border = border
        ws.merge_cells(f'W{headers_row_1}:W{headers_row_2}')
        
        # Saldo Por Pagar (X)
        ws.cell(row=headers_row_1, column=24, value='Saldo Por\nPagar').font = header_font
        ws.cell(row=headers_row_1, column=24).fill = saldo_pagar_fill
        ws.cell(row=headers_row_1, column=24).alignment = header_alignment
        ws.cell(row=headers_row_1, column=24).border = border
        ws.merge_cells(f'X{headers_row_1}:X{headers_row_2}')
        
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
            'creditos_ma': Decimal('0'),
            'creditos_em': Decimal('0'),
            'creditos_total': Decimal('0'),
            'contracreditos_ma': Decimal('0'),
            'contracreditos_em': Decimal('0'),
            'contracreditos_total': Decimal('0'),
            'apropiacion_final': Decimal('0'),
            'compromisos_ma': Decimal('0'),
            'compromisos_em': Decimal('0'),
            'compromisos_total': Decimal('0'),
            'pagos_ma': Decimal('0'),
            'pagos_em': Decimal('0'),
            'pagos_total': Decimal('0'),
            'saldo_apropiacion': Decimal('0'),
            'saldo_por_pagar': Decimal('0')
        }
        
        for rubro in rubros:
            es_total = rubro.nivel <= 2
            
            # Obtener compromisos y pagos
            comp_ma = compromisos_ma.get(rubro.codigo_completo, Decimal('0'))
            comp_em = compromisos_em.get(rubro.codigo_completo, Decimal('0'))
            comp_total = comp_ma + comp_em
            
            pago_ma = pagos_ma.get(rubro.codigo_completo, Decimal('0'))
            pago_em = pagos_em.get(rubro.codigo_completo, Decimal('0'))
            pago_total = pago_ma + pago_em
            
            saldo_apropiacion = rubro.presupuesto_modificado - comp_total
            saldo_por_pagar = comp_total - pago_total
            
            # Acumular totales (solo nivel 1)
            if rubro.nivel == 1:
                totales['presupuesto_inicial'] += rubro.presupuesto_inicial
                totales['adiciones_ma'] += rubro.adiciones_ma
                totales['adiciones_em'] += rubro.adiciones_em
                totales['adiciones_total'] += rubro.total_adiciones
                totales['reducciones_ma'] += rubro.reducciones_ma
                totales['reducciones_em'] += rubro.reducciones_em
                totales['reducciones_total'] += rubro.total_reducciones
                totales['creditos_ma'] += rubro.creditos_ma
                totales['creditos_em'] += rubro.creditos_em
                totales['creditos_total'] += rubro.creditos
                totales['contracreditos_ma'] += rubro.contracreditos_ma
                totales['contracreditos_em'] += rubro.contracreditos_em
                totales['contracreditos_total'] += rubro.contracreditos
                totales['apropiacion_final'] += rubro.presupuesto_modificado
                totales['compromisos_ma'] += comp_ma
                totales['compromisos_em'] += comp_em
                totales['compromisos_total'] += comp_total
                totales['pagos_ma'] += pago_ma
                totales['pagos_em'] += pago_em
                totales['pagos_total'] += pago_total
                totales['saldo_apropiacion'] += saldo_apropiacion
                totales['saldo_por_pagar'] += saldo_por_pagar
            
            # Código (A)
            cell = ws.cell(row=row, column=1, value=rubro.codigo_completo)
            cell.font = total_font if es_total else data_font
            cell.alignment = codigo_alignment
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Descripción (B)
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
            
            # Adiciones M.A. (D)
            cell = ws.cell(row=row, column=4, value=m2(rubro.adiciones_ma))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Adiciones E.M. (E)
            cell = ws.cell(row=row, column=5, value=m2(rubro.adiciones_em))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Adiciones Total (F)
            cell = ws.cell(row=row, column=6, value=m2(rubro.total_adiciones))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Reducciones M.A. (G)
            cell = ws.cell(row=row, column=7, value=m2(rubro.reducciones_ma))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Reducciones E.M. (H)
            cell = ws.cell(row=row, column=8, value=m2(rubro.reducciones_em))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Reducciones Total (I)
            cell = ws.cell(row=row, column=9, value=m2(rubro.total_reducciones))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Créditos M.A. (J)
            cell = ws.cell(row=row, column=10, value=m2(rubro.creditos_ma))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Créditos E.M. (K)
            cell = ws.cell(row=row, column=11, value=m2(rubro.creditos_em))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Créditos Total (L)
            cell = ws.cell(row=row, column=12, value=m2(rubro.creditos))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Contracréditos M.A. (M)
            cell = ws.cell(row=row, column=13, value=m2(rubro.contracreditos_ma))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Contracréditos E.M. (N)
            cell = ws.cell(row=row, column=14, value=m2(rubro.contracreditos_em))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Contracréditos Total (O)
            cell = ws.cell(row=row, column=15, value=m2(rubro.contracreditos))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Apropiación Final (P)
            cell = ws.cell(row=row, column=16, value=m2(rubro.presupuesto_modificado))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Compromisos M.A. (Q)
            cell = ws.cell(row=row, column=17, value=m2(comp_ma))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Compromisos E.M. (R)
            cell = ws.cell(row=row, column=18, value=m2(comp_em))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Compromisos Total (S)
            cell = ws.cell(row=row, column=19, value=m2(comp_total))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Pagos M.A. (T)
            cell = ws.cell(row=row, column=20, value=m2(pago_ma))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Pagos E.M. (U)
            cell = ws.cell(row=row, column=21, value=m2(pago_em))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Pagos Total (V)
            cell = ws.cell(row=row, column=22, value=m2(pago_total))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            # Saldo Apropiación (W)
            cell = ws.cell(row=row, column=23, value=m2(saldo_apropiacion))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            if saldo_apropiacion < 0:
                cell.font = Font(bold=es_total, size=8, color="DC2626")
            
            # Saldo Por Pagar (X)
            cell = ws.cell(row=row, column=24, value=m2(saldo_por_pagar))
            cell.font = total_font if es_total else data_font
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
            if es_total:
                cell.fill = total_fill
            
            row += 1
        
        # ===== FILA DE TOTALES =====
        row += 1
        totales_fill_dark = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
        totales_font_white = Font(bold=True, size=9, color="FFFFFF")
        
        ws.cell(row=row, column=1, value='TOTALES').font = totales_font_white
        ws.cell(row=row, column=1).fill = totales_fill_dark
        ws.cell(row=row, column=1).border = border
        ws.merge_cells(f'A{row}:B{row}')
        ws.cell(row=row, column=2).fill = totales_fill_dark
        ws.cell(row=row, column=2).border = border
        
        for col, key in [
            (3, 'presupuesto_inicial'),
            (4, 'adiciones_ma'),
            (5, 'adiciones_em'),
            (6, 'adiciones_total'),
            (7, 'reducciones_ma'),
            (8, 'reducciones_em'),
            (9, 'reducciones_total'),
            (10, 'creditos_ma'),
            (11, 'creditos_em'),
            (12, 'creditos_total'),
            (13, 'contracreditos_ma'),
            (14, 'contracreditos_em'),
            (15, 'contracreditos_total'),
            (16, 'apropiacion_final'),
            (17, 'compromisos_ma'),
            (18, 'compromisos_em'),
            (19, 'compromisos_total'),
            (20, 'pagos_ma'),
            (21, 'pagos_em'),
            (22, 'pagos_total'),
            (23, 'saldo_apropiacion'),
            (24, 'saldo_por_pagar')
        ]:
            cell = ws.cell(row=row, column=col, value=m2(totales[key]))
            cell.font = totales_font_white
            cell.fill = totales_fill_dark
            cell.alignment = data_alignment
            cell.number_format = '#,##0.00'
            cell.border = border
        
        # ===== ANCHOS DE COLUMNA =====
        column_widths = {
            'A': 15,   # Artículo
            'B': 40,   # Descripción
            'C': 16,   # Apropiación Inicial
            'D': 12,   # Adiciones M.A.
            'E': 12,   # Adiciones E.M.
            'F': 14,   # Adiciones Total
            'G': 12,   # Reducciones M.A.
            'H': 12,   # Reducciones E.M.
            'I': 14,   # Reducciones Total
            'J': 12,   # Créditos M.A.
            'K': 12,   # Créditos E.M.
            'L': 14,   # Créditos Total
            'M': 12,   # Contracréditos M.A.
            'N': 12,   # Contracréditos E.M.
            'O': 14,   # Contracréditos Total
            'P': 16,   # Apropiación Final
            'Q': 12,   # Compromisos M.A.
            'R': 12,   # Compromisos E.M.
            'S': 14,   # Compromisos Total
            'T': 12,   # Pagos M.A.
            'U': 12,   # Pagos E.M.
            'V': 14,   # Pagos Total
            'W': 16,   # Saldo Apropiación
            'X': 16,   # Saldo Por Pagar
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
        ws.cell(row=row, column=1, value="Compromisos = RPs expedidos | Pagos = Pagos Presupuestales confirmados")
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
        filename = f"ejecucion_gastos_{vigencia}_{mes_nombre.lower()}_{fecha}.xlsx"
        
        return buffer, filename
