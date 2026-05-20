"""
CASOS DE USO: Generación de Reportes
Réplica de: temp_nomina_repo/server/routers.ts -> generarDesprendible, generarPILA, etc.

Generación de desprendibles, archivos PILA, archivos bancarios, reportes Excel.
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO

from apps.comun.utils.money import m2
from apps.nomina.domain.services.calculos_nomina_service import (
    redondear_a_pila,
)
from apps.nomina.infrastructure.models.configuracion import ConfiguracionEmpresa
from apps.nomina.infrastructure.models.nomina import NominaEmpleado, PeriodoNomina
from django.core.exceptions import ValidationError


@dataclass
class DesprendibleData:
    """Datos para generar un desprendible de pago"""
    empresa_nombre: str
    empresa_nit: str
    empleado_nombre: str
    empleado_documento: str
    empleado_cargo: str
    periodo_codigo: str
    periodo_fecha_inicio: date
    periodo_fecha_fin: date
    dias_trabajados: int
    devengados: dict[str, Decimal]
    deducciones: dict[str, Decimal]
    total_devengados: Decimal
    total_deducciones: Decimal
    neto_pagar: Decimal
    banco: str | None
    numero_cuenta: str | None


class GenerarDesprendibleUseCase:
    """
    Generar desprendible de pago individual en PDF.
    Replica: nomina.generarDesprendible del repositorio original.
    """

    def __init__(self, empresa_id: int, nomina_id: int):
        self.empresa_id = empresa_id
        self.nomina_id = nomina_id

    def _obtener_datos(self) -> DesprendibleData:
        """Obtiene los datos de la nómina para el desprendible"""
        try:
            nomina = NominaEmpleado.objects.select_related(
                'periodo', 'empleado', 'empleado__beneficiario',
                'empleado__banco', 'periodo__empresa'
            ).get(pk=self.nomina_id, periodo__empresa_id=self.empresa_id)
        except NominaEmpleado.DoesNotExist:
            raise ValidationError("Nómina del empleado no encontrada")

        empresa = nomina.periodo.empresa
        empleado = nomina.empleado
        periodo = nomina.periodo

        # Leer datos de empresa desde ConfiguracionEmpresa (misma fuente que PILA/ASOPAGOS)
        try:
            config = ConfiguracionEmpresa.objects.get(empresa=empresa)
        except ConfiguracionEmpresa.DoesNotExist:
            raise ValidationError(
                "Configuración de empresa no encontrada. "
                "Configure los datos de la empresa en el módulo de Nómina."
            )

        devengados = {
            'Sueldo básico': nomina.sueldo,
            'Auxilio de transporte': nomina.auxilio_transporte,
            'Auxilio de alimentación': nomina.auxilio_alimentacion,
            'Horas extras diurnas': nomina.horas_extras_diurnas,
            'Horas extras nocturnas': nomina.horas_extras_nocturnas,
            'Horas extras dom. diurnas': nomina.horas_extras_diurnas_festivas,
            'Horas extras dom. nocturnas': nomina.horas_extras_nocturnas_festivas,
            'Recargo nocturno': nomina.recargo_nocturno,
            'Recargo nocturno festivo': nomina.recargo_nocturno_festivo,
            'Recargo dom./festivo': nomina.recargo_dominical_festivo,
            'Bonificaciones': nomina.bonificaciones,
            'Comisiones': nomina.comisiones,
            'Viáticos': nomina.viaticos,
            'Incapacidades': nomina.incapacidades,
            'Licencias remuneradas': nomina.licencias_remuneradas,
            'Vacaciones': nomina.vacaciones,
            'Prima de servicios': nomina.prima_servicios,
            'Prima de Navidad': nomina.prima_navidad,
            'Prima técnica': nomina.prima_tecnica,
            'Prima de vacaciones': nomina.prima_vacaciones,
            'Otros devengados': nomina.otros_devengados,
        }
        devengados = {k: v for k, v in devengados.items() if v > 0}

        deducciones = {
            'Salud (4%)': nomina.deduccion_salud,
            'Pensión (4%)': nomina.deduccion_pension,
            'FSP Solidaridad': nomina.deduccion_fsp_solidaridad,
            'FSP Subsistencia': nomina.deduccion_fsp_subsistencia,
            'Retención en la fuente': nomina.retencion_fuente,
            'Aporte vol. pensión': nomina.aporte_voluntario_pension,
            'Aporte AFC': nomina.aporte_afc,
            'Libranzas': nomina.libranzas,
            'Préstamos': nomina.prestamos,
            'Anticipos': nomina.anticipos,
            'Embargos': nomina.embargos,
            'Sindicato': nomina.sindicato,
            'Cooperativa': nomina.cooperativa,
            'Fondo de empleados': nomina.fondo_empleados,
            'Otros descuentos': nomina.otros_descuentos,
        }
        deducciones = {k: v for k, v in deducciones.items() if v > 0}

        return DesprendibleData(
            empresa_nombre=config.razon_social,
            empresa_nit=f"{config.nit}-{config.dv}" if config.dv else config.nit,
            empleado_nombre=empleado.nombre_completo,
            empleado_documento=empleado.numero_identificacion,
            empleado_cargo=empleado.cargo,
            periodo_codigo=periodo.codigo,
            periodo_fecha_inicio=periodo.fecha_inicio,
            periodo_fecha_fin=periodo.fecha_fin,
            dias_trabajados=nomina.dias_trabajados,
            devengados=devengados,
            deducciones=deducciones,
            total_devengados=nomina.total_devengados,
            total_deducciones=nomina.total_deducciones,
            neto_pagar=nomina.neto_pagar,
            banco=empleado.banco.nombre if empleado.banco else None,
            numero_cuenta=empleado.numero_cuenta if hasattr(empleado, 'numero_cuenta') else None,
        )

    def ejecutar(self) -> bytes:
        """Genera el PDF del desprendible y retorna los bytes"""
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_CENTER, TA_RIGHT
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        data = self._obtener_datos()
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=letter,
            topMargin=20*mm, bottomMargin=15*mm,
            leftMargin=15*mm, rightMargin=15*mm,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('Title2', parent=styles['Title'], fontSize=14, spaceAfter=2*mm)
        subtitle_style = ParagraphStyle('Sub', parent=styles['Normal'], fontSize=9, textColor=colors.grey, spaceAfter=4*mm, alignment=TA_CENTER)
        section_style = ParagraphStyle('Section', parent=styles['Heading3'], fontSize=10, spaceBefore=4*mm, spaceAfter=2*mm, textColor=colors.HexColor('#1e3a5f'))
        normal = styles['Normal']
        fmt = lambda v: f"$ {v:,.0f}"

        elements = []

        # --- Encabezado empresa ---
        header_data = [
            [Paragraph(f"<b>{data.empresa_nombre}</b>", ParagraphStyle('H', parent=normal, fontSize=12, alignment=TA_CENTER)),
             '', ''],
            [Paragraph(f"NIT: {data.empresa_nit}", ParagraphStyle('H2', parent=normal, fontSize=8, alignment=TA_CENTER, textColor=colors.grey)),
             '', ''],
        ]
        ht = Table(header_data, colWidths=[doc.width])
        ht.setStyle(TableStyle([
            ('SPAN', (0, 0), (-1, 0)),
            ('SPAN', (0, 1), (-1, 1)),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
        ]))
        elements.append(ht)
        elements.append(Spacer(1, 2*mm))

        # --- Título ---
        elements.append(Paragraph("DESPRENDIBLE DE PAGO", title_style))
        elements.append(Paragraph(
            f"Período: {data.periodo_codigo}  |  {data.periodo_fecha_inicio.strftime('%d/%m/%Y')} — {data.periodo_fecha_fin.strftime('%d/%m/%Y')}",
            subtitle_style
        ))

        # --- Info empleado ---
        info_data = [
            ['Empleado:', data.empleado_nombre, 'Cargo:', data.empleado_cargo],
            ['Documento:', data.empleado_documento, 'Días trabajados:', str(data.dias_trabajados)],
        ]
        if data.banco:
            info_data.append(['Banco:', data.banco, 'Cuenta:', data.numero_cuenta or 'N/A'])

        col_w = [doc.width * 0.15, doc.width * 0.38, doc.width * 0.18, doc.width * 0.29]
        info_table = Table(info_data, colWidths=col_w)
        info_table.setStyle(TableStyle([
            ('FONT', (0, 0), (0, -1), 'Helvetica-Bold', 8),
            ('FONT', (2, 0), (2, -1), 'Helvetica-Bold', 8),
            ('FONT', (1, 0), (1, -1), 'Helvetica', 8),
            ('FONT', (3, 0), (3, -1), 'Helvetica', 8),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.grey),
            ('TEXTCOLOR', (2, 0), (2, -1), colors.grey),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8f9fa')),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
            ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#dee2e6')),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 4*mm))

        # --- Tabla principal: Devengados y Deducciones lado a lado ---
        right_style = ParagraphStyle('R', parent=normal, fontSize=8, alignment=TA_RIGHT)
        left_style = ParagraphStyle('L', parent=normal, fontSize=8)
        bold_left = ParagraphStyle('BL', parent=normal, fontSize=8, fontName='Helvetica-Bold')
        bold_right = ParagraphStyle('BR', parent=normal, fontSize=8, fontName='Helvetica-Bold', alignment=TA_RIGHT)

        max_rows = max(len(data.devengados), len(data.deducciones))
        dev_items = list(data.devengados.items())
        ded_items = list(data.deducciones.items())

        table_data = [
            [
                Paragraph('<b>DEVENGADOS</b>', ParagraphStyle('TH', parent=normal, fontSize=9, fontName='Helvetica-Bold', textColor=colors.white)),
                Paragraph('<b>VALOR</b>', ParagraphStyle('TH', parent=normal, fontSize=9, fontName='Helvetica-Bold', textColor=colors.white, alignment=TA_RIGHT)),
                Paragraph('<b>DEDUCCIONES</b>', ParagraphStyle('TH', parent=normal, fontSize=9, fontName='Helvetica-Bold', textColor=colors.white)),
                Paragraph('<b>VALOR</b>', ParagraphStyle('TH', parent=normal, fontSize=9, fontName='Helvetica-Bold', textColor=colors.white, alignment=TA_RIGHT)),
            ]
        ]

        for i in range(max_rows):
            row = []
            if i < len(dev_items):
                row += [Paragraph(dev_items[i][0], left_style), Paragraph(fmt(dev_items[i][1]), right_style)]
            else:
                row += ['', '']
            if i < len(ded_items):
                row += [Paragraph(ded_items[i][0], left_style), Paragraph(fmt(ded_items[i][1]), right_style)]
            else:
                row += ['', '']
            table_data.append(row)

        # Fila de totales
        table_data.append([
            Paragraph('TOTAL DEVENGADOS', bold_left),
            Paragraph(fmt(data.total_devengados), bold_right),
            Paragraph('TOTAL DEDUCCIONES', bold_left),
            Paragraph(fmt(data.total_deducciones), bold_right),
        ])

        half = doc.width / 2
        main_table = Table(table_data, colWidths=[half*0.6, half*0.4, half*0.6, half*0.4])
        main_table.setStyle(TableStyle([
            # Header
            ('BACKGROUND', (0, 0), (1, 0), colors.HexColor('#1e3a5f')),
            ('BACKGROUND', (2, 0), (3, 0), colors.HexColor('#8b0000')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('TOPPADDING', (0, 0), (-1, 0), 4),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 4),
            # Body
            ('TOPPADDING', (0, 1), (-1, -2), 2),
            ('BOTTOMPADDING', (0, 1), (-1, -2), 2),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#f8f9fa')]),
            # Totals row
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e9ecef')),
            ('TOPPADDING', (0, -1), (-1, -1), 4),
            ('BOTTOMPADDING', (0, -1), (-1, -1), 4),
            ('LINEABOVE', (0, -1), (-1, -1), 1, colors.HexColor('#1e3a5f')),
            # Grid
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
            ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#dee2e6')),
            ('LINEAFTER', (1, 0), (1, -1), 1.5, colors.HexColor('#adb5bd')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        elements.append(main_table)
        elements.append(Spacer(1, 6*mm))

        # --- Neto a pagar ---
        neto_data = [
            [
                Paragraph('<b>NETO A PAGAR</b>', ParagraphStyle('N', parent=normal, fontSize=12, fontName='Helvetica-Bold', textColor=colors.white)),
                Paragraph(f'<b>{fmt(data.neto_pagar)}</b>', ParagraphStyle('NR', parent=normal, fontSize=14, fontName='Helvetica-Bold', textColor=colors.white, alignment=TA_RIGHT)),
            ]
        ]
        neto_table = Table(neto_data, colWidths=[doc.width*0.5, doc.width*0.5])
        neto_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#0d6efd')),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (0, -1), 10),
            ('RIGHTPADDING', (-1, 0), (-1, -1), 10),
            ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#0b5ed7')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        elements.append(neto_table)
        elements.append(Spacer(1, 6*mm))

        # --- Pie ---
        footer_style = ParagraphStyle('Footer', parent=normal, fontSize=7, textColor=colors.grey, alignment=TA_CENTER)
        elements.append(Paragraph(
            f"Documento generado por GESPRECON — {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            footer_style,
        ))
        elements.append(Spacer(1, 2*mm))
        elements.append(Paragraph(
            "Este comprobante no requiere firma. Conserve este documento para sus registros.",
            footer_style,
        ))

        doc.build(elements)
        return buffer.getvalue()


class GenerarArchivoPILAUseCase:
    """
    Generar archivo plano PILA para seguridad social.
    Replica: nomina.generarPILA del repositorio original.
    
    Formato según especificaciones PILA Colombia.
    """
    
    def __init__(self, empresa_id: int, periodo_id: int):
        self.empresa_id = empresa_id
        self.periodo_id = periodo_id
    
    def _formatear_valor(self, valor: Decimal, longitud: int) -> str:
        """Formatea un valor numérico para PILA"""
        valor_int = redondear_a_pila(int(valor))
        return str(valor_int).zfill(longitud)
    
    def _formatear_texto(self, texto: str, longitud: int) -> str:
        """Formatea un texto para PILA"""
        return (texto or '').ljust(longitud)[:longitud].upper()
    
    def ejecutar(self) -> str:
        """Genera el contenido del archivo PILA"""
        try:
            periodo = PeriodoNomina.objects.select_related('empresa').get(
                pk=self.periodo_id, empresa_id=self.empresa_id
            )
        except PeriodoNomina.DoesNotExist:
            raise ValidationError("Período no encontrado")
        
        try:
            config = ConfiguracionEmpresa.objects.get(empresa=periodo.empresa)
        except ConfiguracionEmpresa.DoesNotExist:
            raise ValidationError("Configuración de empresa no encontrada")
        
        nominas = NominaEmpleado.objects.filter(
            periodo=periodo
        ).select_related(
            'empleado', 'empleado__beneficiario',
            'empleado__eps', 'empleado__fondo_pension'
        )
        
        if not nominas.exists():
            raise ValidationError("No hay nóminas calculadas para este período")
        
        lineas = []
        
        # Registro tipo 01 - Encabezado
        linea_encabezado = (
            "01" +                                           # Tipo registro
            "E" +                                            # Modalidad
            "0001" +                                         # Secuencia
            self._formatear_texto(config.razon_social, 200) +
            self._formatear_texto(config.nit, 16) +
            self._formatear_texto(config.dv, 1) +
            str(periodo.anio) +
            str(periodo.mes).zfill(2)
        )
        lineas.append(linea_encabezado)
        
        # Registro tipo 02 - Detalle por empleado
        for nomina in nominas:
            emp = nomina.empleado
            beneficiario = emp.beneficiario
            
            # Calcular IBC
            ibc = int(nomina.total_devengados - nomina.auxilio_transporte)
            ibc_pila = redondear_a_pila(ibc)
            
            # Aportes
            salud_empleador = int(ibc_pila * Decimal('0.085'))
            pension_empleador = int(ibc_pila * Decimal('0.12'))
            
            linea_detalle = (
                "02" +                                                              # Tipo registro
                self._formatear_texto(beneficiario.tipo_identificacion, 2) +        # Tipo doc
                self._formatear_texto(beneficiario.numero_identificacion, 16) +     # Número doc
                self._formatear_texto(beneficiario.primer_apellido or '', 20) +     # Primer apellido
                self._formatear_texto(beneficiario.segundo_apellido or '', 30) +    # Segundo apellido
                self._formatear_texto(beneficiario.primer_nombre or '', 20) +       # Primer nombre
                self._formatear_texto(beneficiario.segundo_nombre or '', 30) +      # Segundo nombre
                "ING" +                                                             # Tipo cotizante
                self._formatear_texto(emp.eps.codigo if emp.eps else '', 6) +       # Código EPS
                self._formatear_texto(emp.fondo_pension.codigo if emp.fondo_pension else '', 6) +  # Código AFP
                self._formatear_valor(Decimal(str(ibc_pila)), 9) +                  # IBC
                str(nomina.dias_trabajados).zfill(2) +                              # Días cotizados
                self._formatear_valor(Decimal(str(int(nomina.deduccion_salud))), 9) +   # Aporte salud empleado
                self._formatear_valor(Decimal(str(salud_empleador)), 9) +           # Aporte salud empleador
                self._formatear_valor(Decimal(str(int(nomina.deduccion_pension))), 9) + # Aporte pensión empleado
                self._formatear_valor(Decimal(str(pension_empleador)), 9) +         # Aporte pensión empleador
                self._formatear_valor(nomina.deduccion_fsp_solidaridad + nomina.deduccion_fsp_subsistencia, 9)  # FSP
            )
            lineas.append(linea_detalle)
        
        return '\n'.join(lineas)


class GenerarArchivoBancarioUseCase:
    """
    Generar archivo plano para dispersión bancaria.
    Replica: nomina.generarArchivoBancario del repositorio original.
    """
    
    def __init__(self, empresa_id: int, periodo_id: int, formato: str = 'csv'):
        self.empresa_id = empresa_id
        self.periodo_id = periodo_id
        self.formato = formato  # 'csv' o 'plano'
    
    def ejecutar(self) -> str:
        """Genera el contenido del archivo bancario"""
        try:
            periodo = PeriodoNomina.objects.select_related('empresa').get(
                pk=self.periodo_id, empresa_id=self.empresa_id
            )
        except PeriodoNomina.DoesNotExist:
            raise ValidationError("Período no encontrado")
        
        nominas = NominaEmpleado.objects.filter(
            periodo=periodo
        ).select_related(
            'empleado', 'empleado__beneficiario', 'empleado__banco'
        )
        
        if not nominas.exists():
            raise ValidationError("No hay nóminas calculadas para este período")
        
        lineas = []
        
        if self.formato == 'csv':
            # Encabezado CSV
            lineas.append("TIPO_DOC,NUM_DOC,NOMBRE,BANCO,TIPO_CUENTA,NUM_CUENTA,VALOR")
            
            for nomina in nominas:
                emp = nomina.empleado
                ben = emp.beneficiario
                
                # Solo incluir empleados con cuenta bancaria
                if not emp.banco or not emp.numero_cuenta:
                    continue
                
                neto = int(nomina.total_devengados - (
                    nomina.deduccion_salud + 
                    nomina.deduccion_pension + 
                    nomina.deduccion_fsp_solidaridad + 
                    nomina.deduccion_fsp_subsistencia + 
                    nomina.retencion_fuente
                ))
                
                linea = (
                    f"{ben.tipo_identificacion},"
                    f"{ben.numero_identificacion},"
                    f"\"{emp.nombre_completo}\","
                    f"{emp.banco.codigo if emp.banco else ''},"
                    f"{emp.tipo_cuenta or 'AHORROS'},"
                    f"{emp.numero_cuenta},"
                    f"{neto}"
                )
                lineas.append(linea)
        else:
            # Formato plano
            for nomina in nominas:
                emp = nomina.empleado
                ben = emp.beneficiario
                
                if not emp.banco or not emp.numero_cuenta:
                    continue
                
                neto = int(nomina.total_devengados - (
                    nomina.deduccion_salud + 
                    nomina.deduccion_pension + 
                    nomina.deduccion_fsp_solidaridad + 
                    nomina.deduccion_fsp_subsistencia + 
                    nomina.retencion_fuente
                ))
                
                linea = (
                    ben.tipo_identificacion.ljust(2) +
                    ben.numero_identificacion.ljust(15) +
                    emp.nombre_completo.ljust(50)[:50] +
                    (emp.banco.codigo if emp.banco else '').ljust(4) +
                    (emp.tipo_cuenta or 'AH').ljust(2) +
                    emp.numero_cuenta.ljust(20) +
                    str(neto).zfill(15)
                )
                lineas.append(linea)
        
        return '\n'.join(lineas)


class GenerarArchivoAsopagosUseCase:
    """
    Generar archivo ASOPAGOS para dispersión en entidades públicas.
    Replica: nomina.generarArchivoAsopagos del repositorio original.
    
    Formato específico para entidades públicas colombianas.
    """
    
    def __init__(self, empresa_id: int, periodo_id: int, formato: str = 'plano'):
        self.empresa_id = empresa_id
        self.periodo_id = periodo_id
        self.formato = formato
    
    def ejecutar(self) -> str:
        """Genera el contenido del archivo ASOPAGOS"""
        try:
            periodo = PeriodoNomina.objects.select_related('empresa').get(
                pk=self.periodo_id, empresa_id=self.empresa_id
            )
        except PeriodoNomina.DoesNotExist:
            raise ValidationError("Período no encontrado")
        
        try:
            config = ConfiguracionEmpresa.objects.get(empresa=periodo.empresa)
        except ConfiguracionEmpresa.DoesNotExist:
            raise ValidationError("Configuración de empresa no encontrada")
        
        nominas = NominaEmpleado.objects.filter(
            periodo=periodo
        ).select_related(
            'empleado', 'empleado__beneficiario', 'empleado__banco'
        )
        
        if not nominas.exists():
            raise ValidationError("No hay nóminas calculadas para este período")
        
        lineas = []
        from django.utils import timezone as tz
        fecha_proceso = tz.now().strftime('%Y%m%d')
        secuencia = 1
        total_registros = 0
        total_valor = 0
        
        # Registro de control (encabezado)
        linea_control = (
            "01" +                                           # Tipo registro
            config.nit.zfill(15) +                          # NIT empresa
            fecha_proceso +                                  # Fecha proceso
            "001" +                                          # Consecutivo archivo
            "NOMINA".ljust(20)                               # Tipo pago
        )
        lineas.append(linea_control)
        
        # Registros de detalle
        for nomina in nominas:
            emp = nomina.empleado
            ben = emp.beneficiario
            
            if not emp.banco or not emp.numero_cuenta:
                continue
            
            neto = int(nomina.total_devengados - (
                nomina.deduccion_salud + 
                nomina.deduccion_pension + 
                nomina.deduccion_fsp_solidaridad + 
                nomina.deduccion_fsp_subsistencia + 
                nomina.retencion_fuente
            ))
            
            linea_detalle = (
                "02" +                                                  # Tipo registro
                str(secuencia).zfill(6) +                               # Secuencia
                (ben.tipo_identificacion or 'CC').ljust(2) +            # Tipo documento
                ben.numero_identificacion.zfill(15) +                   # Número documento
                emp.nombre_completo.ljust(60)[:60].upper() +            # Nombre
                (emp.banco.codigo if emp.banco else '').zfill(4) +      # Código banco
                ('01' if emp.tipo_cuenta == 'ahorros' else '02') +      # Tipo cuenta
                emp.numero_cuenta.zfill(20) +                           # Número cuenta
                str(neto).zfill(15) +                                   # Valor
                periodo.codigo.ljust(20)                                # Referencia
            )
            lineas.append(linea_detalle)
            
            secuencia += 1
            total_registros += 1
            total_valor += neto
        
        # Registro de totales
        linea_totales = (
            "03" +                                           # Tipo registro
            str(total_registros).zfill(6) +                 # Total registros
            str(total_valor).zfill(18)                      # Total valor
        )
        lineas.append(linea_totales)
        
        return '\n'.join(lineas)


class GenerarReporteResumenUseCase:
    """
    Generar reporte resumen de nómina.
    Replica: nomina.generarReporteResumen del repositorio original.
    """
    
    def __init__(self, empresa_id: int, periodo_id: int):
        self.empresa_id = empresa_id
        self.periodo_id = periodo_id
    
    def ejecutar(self) -> dict:
        """Genera el resumen del período"""
        try:
            periodo = PeriodoNomina.objects.select_related('empresa').get(
                pk=self.periodo_id, empresa_id=self.empresa_id
            )
        except PeriodoNomina.DoesNotExist:
            raise ValidationError("Período no encontrado")
        
        nominas = NominaEmpleado.objects.filter(periodo=periodo)
        
        # Totales generales
        resumen = {
            'periodo': {
                'id': periodo.id,
                'codigo': periodo.codigo,
                'anio': periodo.anio,
                'mes': periodo.mes,
                'tipo': periodo.tipo_periodo,
                'estado': periodo.estado,
                'fecha_inicio': periodo.fecha_inicio.isoformat(),
                'fecha_fin': periodo.fecha_fin.isoformat(),
            },
            'totales': {
                'empleados': nominas.count(),
                'total_devengados': m2(sum(n.total_devengados for n in nominas)),
                'total_salud': m2(sum(n.deduccion_salud for n in nominas)),
                'total_pension': m2(sum(n.deduccion_pension for n in nominas)),
                'total_fsp': m2(sum(n.deduccion_fsp_solidaridad + n.deduccion_fsp_subsistencia for n in nominas)),
                'total_retencion': m2(sum(n.retencion_fuente for n in nominas)),
                'total_deducciones': 0,
                'total_neto': 0,
            },
            'aportes_patronales': {
                'total_salud_empleador': 0,
                'total_pension_empleador': 0,
                'total_arl': 0,
                'total_caja': 0,
                'total_icbf': 0,
                'total_sena': 0,
                'total_esap': 0,
                'total_men': 0,
            },
            'provisiones': {
                'total_cesantias': 0,
                'total_intereses_cesantias': 0,
                'total_prima': 0,
                'total_vacaciones': 0,
            },
        }
        
        # Calcular totales
        total_deducciones = (
            resumen['totales']['total_salud'] +
            resumen['totales']['total_pension'] +
            resumen['totales']['total_fsp'] +
            resumen['totales']['total_retencion']
        )
        resumen['totales']['total_deducciones'] = total_deducciones
        resumen['totales']['total_neto'] = resumen['totales']['total_devengados'] - total_deducciones
        
        # Calcular aportes y provisiones (aproximados)
        for nomina in nominas:
            ibc = int(nomina.total_devengados - nomina.auxilio_transporte)
            salario_base = int(nomina.salario_base)
            
            # Aportes patronales
            resumen['aportes_patronales']['total_salud_empleador'] += int(ibc * Decimal('0.085'))
            resumen['aportes_patronales']['total_pension_empleador'] += int(ibc * Decimal('0.12'))
            resumen['aportes_patronales']['total_arl'] += int(ibc * Decimal('0.00522'))  # Clase I
            resumen['aportes_patronales']['total_caja'] += int(ibc * Decimal('0.04'))
            resumen['aportes_patronales']['total_icbf'] += int(ibc * Decimal('0.03'))
            resumen['aportes_patronales']['total_sena'] += int(ibc * Decimal('0.005'))
            resumen['aportes_patronales']['total_esap'] += int(ibc * Decimal('0.005'))
            resumen['aportes_patronales']['total_men'] += int(ibc * Decimal('0.01'))
            
            # Provisiones (usar Decimal para evitar errores de coma flotante)
            base_prest = salario_base + int(nomina.auxilio_transporte)
            base_prest_d = Decimal(str(base_prest))
            salario_base_d = Decimal(str(salario_base))
            resumen['provisiones']['total_cesantias'] += int(base_prest_d / 12)
            resumen['provisiones']['total_intereses_cesantias'] += int(
                (base_prest_d / 12) * Decimal('0.12') / 12
            )
            resumen['provisiones']['total_prima'] += int(base_prest_d / 12)
            resumen['provisiones']['total_vacaciones'] += int(salario_base_d / 24)
        
        return resumen


class GenerarReporteEmpleadosExcelUseCase:
    """
    Generar reporte de nómina detallado en formato Excel/CSV.
    Replica: nomina.generarReporteNominaExcel del repositorio original.
    """
    
    def __init__(self, empresa_id: int, periodo_id: int):
        self.empresa_id = empresa_id
        self.periodo_id = periodo_id
    
    def ejecutar(self) -> list[dict]:
        """Genera los datos para el reporte Excel"""
        try:
            periodo = PeriodoNomina.objects.get(
                pk=self.periodo_id, empresa_id=self.empresa_id
            )
        except PeriodoNomina.DoesNotExist:
            raise ValidationError("Período no encontrado")
        
        nominas = NominaEmpleado.objects.filter(
            periodo=periodo
        ).select_related(
            'empleado', 'empleado__beneficiario'
        ).order_by('empleado__codigo')
        
        reporte = []
        
        for nomina in nominas:
            emp = nomina.empleado
            
            total_deducciones = (
                nomina.deduccion_salud +
                nomina.deduccion_pension +
                nomina.deduccion_fsp_solidaridad +
                nomina.deduccion_fsp_subsistencia +
                nomina.retencion_fuente
            )
            neto = nomina.total_devengados - total_deducciones
            
            reporte.append({
                'codigo': emp.codigo,
                'documento': emp.numero_identificacion,
                'nombre': emp.nombre_completo,
                'cargo': emp.cargo,
                'centro_costo': emp.centro_costo or '',
                'dias_trabajados': nomina.dias_trabajados,
                'salario_base': m2(nomina.salario_base),
                'sueldo': m2(nomina.sueldo),
                'auxilio_transporte': m2(nomina.auxilio_transporte),
                'horas_extras_diurnas': m2(nomina.horas_extras_diurnas),
                'horas_extras_nocturnas': m2(nomina.horas_extras_nocturnas),
                'horas_extras_dom_diurnas': m2(nomina.horas_extras_diurnas_festivas),
                'horas_extras_dom_nocturnas': m2(nomina.horas_extras_nocturnas_festivas),
                'recargo_nocturno': m2(nomina.recargo_nocturno),
                'recargo_dominical': m2(nomina.recargo_dominical_festivo),
                'bonificaciones': m2(nomina.bonificaciones),
                'comisiones': m2(nomina.comisiones),
                'total_devengados': m2(nomina.total_devengados),
                'salud_empleado': m2(nomina.deduccion_salud),
                'pension_empleado': m2(nomina.deduccion_pension),
                'fsp': m2(nomina.deduccion_fsp_solidaridad + nomina.deduccion_fsp_subsistencia),
                'retencion_fuente': m2(nomina.retencion_fuente),
                'total_deducciones': m2(total_deducciones),
                'neto_pagar': m2(neto),
            })
        
        return reporte
