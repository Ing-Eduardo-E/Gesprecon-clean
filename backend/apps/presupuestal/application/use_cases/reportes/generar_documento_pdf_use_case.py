"""
Use Case: Generar Documentos PDF Individuales (CDP, RP, OP, PP)
Sistema de Gestión Presupuestal - GESPRECON

Genera documentos oficiales individuales en formato PDF siguiendo
la normativa colombiana de presupuesto público.
"""
import os
from io import BytesIO
from datetime import datetime
from decimal import Decimal
from typing import Tuple

from django.conf import settings

from apps.comun.models.empresa import Empresa


# Formato de moneda colombiana
def _fmt_money(val):
    """Formatea valor como moneda colombiana"""
    if val is None:
        val = Decimal('0.00')
    return f"${float(val):,.2f}"


def _fmt_date(d):
    """Formatea fecha dd/mm/yyyy"""
    if d is None:
        return ''
    return d.strftime('%d/%m/%Y')


class GenerarDocumentoPDFUseCase:
    """Genera PDFs oficiales de documentos presupuestales."""

    def __init__(self, empresa: Empresa):
        self.empresa = empresa

    # ------------------------------------------------------------------
    # Helpers comunes
    # ------------------------------------------------------------------
    def _imports(self):
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch, cm
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle,
            Paragraph, Spacer, Image,
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
        return {
            'colors': colors, 'letter': letter,
            'getSampleStyleSheet': getSampleStyleSheet,
            'ParagraphStyle': ParagraphStyle,
            'inch': inch, 'cm': cm,
            'SimpleDocTemplate': SimpleDocTemplate,
            'Table': Table, 'TableStyle': TableStyle,
            'Paragraph': Paragraph, 'Spacer': Spacer,
            'Image': Image,
            'TA_CENTER': TA_CENTER, 'TA_LEFT': TA_LEFT, 'TA_RIGHT': TA_RIGHT,
        }

    def _make_styles(self, rl):
        styles = rl['getSampleStyleSheet']()
        titulo = rl['ParagraphStyle'](
            'DocTitulo', parent=styles['Heading1'],
            fontSize=14, alignment=rl['TA_CENTER'], spaceAfter=6,
        )
        subtitulo = rl['ParagraphStyle'](
            'DocSubtitulo', parent=styles['Normal'],
            fontSize=10, alignment=rl['TA_CENTER'], spaceAfter=3,
        )
        info = rl['ParagraphStyle'](
            'DocInfo', parent=styles['Normal'],
            fontSize=9, alignment=rl['TA_CENTER'],
            textColor=rl['colors'].gray,
        )
        label = rl['ParagraphStyle'](
            'DocLabel', parent=styles['Normal'],
            fontSize=9, fontName='Helvetica-Bold',
        )
        normal = rl['ParagraphStyle'](
            'DocNormal', parent=styles['Normal'], fontSize=9,
        )
        firma = rl['ParagraphStyle'](
            'DocFirma', parent=styles['Normal'],
            fontSize=9, alignment=rl['TA_CENTER'], spaceBefore=40,
        )
        return {
            'titulo': titulo, 'subtitulo': subtitulo, 'info': info,
            'label': label, 'normal': normal, 'firma': firma,
        }

    def _build_header(self, elements, rl, st, titulo_text):
        """Encabezado institucional común."""
        inch = rl['inch']
        Paragraph = rl['Paragraph']
        Spacer = rl['Spacer']
        Image = rl['Image']

        if self.empresa.logotipo and hasattr(self.empresa.logotipo, 'path'):
            try:
                if os.path.exists(self.empresa.logotipo.path):
                    img = Image(self.empresa.logotipo.path, width=1*inch, height=1*inch)
                    elements.append(img)
            except Exception:
                pass

        elements.append(Paragraph(self.empresa.razon_social_o_nombre.upper(), st['titulo']))
        elements.append(Paragraph(f"NIT: {self.empresa.nit}", st['subtitulo']))
        if self.empresa.direccion_completa:
            elements.append(Paragraph(self.empresa.direccion_completa, st['info']))
        elements.append(Spacer(1, 0.2 * inch))
        elements.append(Paragraph(titulo_text, st['titulo']))
        elements.append(Spacer(1, 0.15 * inch))

    def _build_field_table(self, fields, rl, st):
        """Tabla de campos clave:valor."""
        Table = rl['Table']
        TableStyle = rl['TableStyle']
        Paragraph = rl['Paragraph']
        colors = rl['colors']
        inch = rl['inch']

        data = []
        for label, value in fields:
            data.append([
                Paragraph(f"<b>{label}:</b>", st['label']),
                Paragraph(str(value or ''), st['normal']),
            ])
        t = Table(data, colWidths=[2.2 * inch, 4.5 * inch])
        t.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LINEBELOW', (0, -1), (-1, -1), 0.5, colors.grey),
        ]))
        return t

    def _build_signatures(self, names, rl, st):
        """Bloque de firmas."""
        Table = rl['Table']
        TableStyle = rl['TableStyle']
        Paragraph = rl['Paragraph']
        colors = rl['colors']
        Spacer = rl['Spacer']
        inch = rl['inch']

        cells = []
        for name, cargo in names:
            cells.append(Paragraph(
                f"____________________________<br/><b>{name}</b><br/>{cargo}",
                st['firma'],
            ))
        t = Table([cells], colWidths=[3.2 * inch] * len(cells))
        t.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        return t

    def _build_doc(self, elements, rl, landscape=False):
        """Construye el PDF y retorna BytesIO."""
        buffer = BytesIO()
        pagesize = rl['letter']
        doc = rl['SimpleDocTemplate'](
            buffer, pagesize=pagesize,
            rightMargin=0.75 * rl['inch'], leftMargin=0.75 * rl['inch'],
            topMargin=0.5 * rl['inch'], bottomMargin=0.5 * rl['inch'],
        )
        doc.build(elements)
        buffer.seek(0)
        return buffer

    def _detail_table(self, headers, rows, col_widths, rl, st):
        """Tabla de detalle con estilo oficial."""
        Table = rl['Table']
        TableStyle = rl['TableStyle']
        Paragraph = rl['Paragraph']
        colors = rl['colors']

        data = [[Paragraph(f"<b>{h}</b>", st['label']) for h in headers]]
        for row in rows:
            data.append([Paragraph(str(c), st['normal']) for c in row])

        t = Table(data, colWidths=col_widths, repeatRows=1)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E5A88')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F5F5F5')]),
        ]))
        return t

    # ------------------------------------------------------------------
    # CDP PDF
    # ------------------------------------------------------------------
    def generar_cdp_pdf(self, cdp_id: int) -> Tuple[BytesIO, str]:
        from apps.presupuestal.infrastructure.models.cdp.cdp_model import (
            CertificadoDisponibilidadPresupuestal,
        )
        cdp = CertificadoDisponibilidadPresupuestal.objects.select_related(
            'empresa', 'responsable_presupuesto', 'elaborado_por',
        ).prefetch_related('detalles__rubro_presupuestal').get(
            pk=cdp_id, empresa=self.empresa,
        )

        rl = self._imports()
        st = self._make_styles(rl)
        inch = rl['inch']
        Spacer = rl['Spacer']
        Paragraph = rl['Paragraph']
        elements = []

        self._build_header(elements, rl, st,
                           f"CERTIFICADO DE DISPONIBILIDAD PRESUPUESTAL No. {cdp.numero_cdp}")

        fields = [
            ('Fecha de Expedición', _fmt_date(cdp.fecha_expedicion)),
            ('Vigencia Fiscal', cdp.vigencia_fiscal),
            ('Estado', cdp.get_estado_display()),
            ('Dependencia Solicitante', cdp.dependencia_solicitante),
            ('Tipo de Operación', cdp.get_tipo_operacion_display()),
        ]
        elements.append(self._build_field_table(fields, rl, st))
        elements.append(Spacer(1, 0.2 * inch))

        # Objeto del gasto
        elements.append(Paragraph("<b>Objeto del Gasto:</b>", st['label']))
        elements.append(Paragraph(cdp.objeto_gasto, st['normal']))
        elements.append(Spacer(1, 0.15 * inch))

        # Tabla de rubros
        headers = ['Rubro', 'Descripción', 'Fuente Financiación', 'Valor']
        rows = []
        for d in cdp.detalles.all():
            rows.append([
                d.rubro_presupuestal.codigo_completo if hasattr(d.rubro_presupuestal, 'codigo_completo') else str(d.rubro_presupuestal),
                d.descripcion or d.rubro_presupuestal.nombre_cuenta if hasattr(d.rubro_presupuestal, 'nombre_cuenta') else '',
                d.get_fuente_financiacion_display(),
                _fmt_money(d.valor),
            ])
        rows.append(['', '', 'TOTAL', _fmt_money(cdp.valor_total)])
        col_widths = [1.3 * inch, 2.5 * inch, 1.5 * inch, 1.2 * inch]
        elements.append(self._detail_table(headers, rows, col_widths, rl, st))
        elements.append(Spacer(1, 0.3 * inch))

        # Firmas
        resp_name = str(cdp.responsable_presupuesto) if cdp.responsable_presupuesto else '_______________'
        elab_name = str(cdp.elaborado_por) if cdp.elaborado_por else '_______________'
        elements.append(self._build_signatures([
            (resp_name, 'Responsable de Presupuesto'),
            (elab_name, 'Elaboró'),
        ], rl, st))

        # Pie
        elements.append(Spacer(1, 0.2 * inch))
        elements.append(Paragraph(
            f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} - GESPRECON",
            st['info'],
        ))

        buf = self._build_doc(elements, rl)
        return buf, f"CDP_{cdp.numero_cdp}_{cdp.vigencia_fiscal}.pdf"

    # ------------------------------------------------------------------
    # RP PDF
    # ------------------------------------------------------------------
    def generar_rp_pdf(self, rp_id: int) -> Tuple[BytesIO, str]:
        from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal
        rp = RegistroPresupuestal.objects.select_related(
            'empresa', 'beneficiario',
        ).prefetch_related(
            'detalles_rubro__rubro_presupuestal', 'detalles_cdp__cdp',
        ).get(pk=rp_id, empresa=self.empresa)

        rl = self._imports()
        st = self._make_styles(rl)
        inch = rl['inch']
        Spacer = rl['Spacer']
        Paragraph = rl['Paragraph']
        elements = []

        self._build_header(elements, rl, st,
                           f"REGISTRO PRESUPUESTAL No. {rp.numero_rp}")

        beneficiario_str = str(rp.beneficiario) if rp.beneficiario else 'N/A'
        cdps_str = ', '.join(
            d.cdp.numero_cdp for d in rp.detalles_cdp.select_related('cdp').all()
        ) or 'N/A'

        fields = [
            ('Fecha de Expedición', _fmt_date(rp.fecha_expedicion)),
            ('Vigencia Fiscal', rp.vigencia_fiscal),
            ('Estado', rp.get_estado_display()),
            ('CDPs Amparados', cdps_str),
            ('Beneficiario', beneficiario_str),
            ('Tipo de Compromiso', rp.get_tipo_compromiso_display()),
            ('Número Contrato', rp.numero_contrato or 'N/A'),
            ('Plazo', f"{_fmt_date(rp.fecha_inicio_contrato)} - {_fmt_date(rp.fecha_fin_contrato)}"),
        ]
        elements.append(self._build_field_table(fields, rl, st))
        elements.append(Spacer(1, 0.15 * inch))

        if rp.objeto_contrato:
            elements.append(Paragraph("<b>Objeto:</b>", st['label']))
            elements.append(Paragraph(rp.objeto_contrato, st['normal']))
            elements.append(Spacer(1, 0.1 * inch))

        # Tabla de rubros
        headers = ['Rubro', 'Descripción', 'Valor']
        rows = []
        for d in rp.detalles_rubro.all():
            rows.append([
                d.rubro_presupuestal.codigo_completo if hasattr(d.rubro_presupuestal, 'codigo_completo') else str(d.rubro_presupuestal),
                d.rubro_presupuestal.nombre_cuenta if hasattr(d.rubro_presupuestal, 'nombre_cuenta') else '',
                _fmt_money(d.valor),
            ])
        valor_total = rp.valor_contrato or rp.valor_cdp_total
        rows.append(['', 'TOTAL', _fmt_money(valor_total)])
        col_widths = [1.5 * inch, 3.2 * inch, 1.5 * inch]
        elements.append(self._detail_table(headers, rows, col_widths, rl, st))
        elements.append(Spacer(1, 0.3 * inch))

        elements.append(self._build_signatures([
            ('_______________', 'Responsable de Presupuesto'),
            ('_______________', 'Elaboró'),
            ('_______________', 'Aprobó'),
        ], rl, st))

        elements.append(Spacer(1, 0.2 * inch))
        elements.append(Paragraph(
            f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} - GESPRECON",
            st['info'],
        ))

        buf = self._build_doc(elements, rl)
        return buf, f"RP_{rp.numero_rp}_{rp.vigencia_fiscal}.pdf"

    # ------------------------------------------------------------------
    # OP PDF
    # ------------------------------------------------------------------
    def generar_op_pdf(self, op_id: int) -> Tuple[BytesIO, str]:
        from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal
        op = ObligacionPresupuestal.objects.select_related(
            'empresa', 'rp__beneficiario',
        ).prefetch_related('detalles_rubro__rubro_presupuestal').get(
            pk=op_id, empresa=self.empresa,
        )

        rl = self._imports()
        st = self._make_styles(rl)
        inch = rl['inch']
        Spacer = rl['Spacer']
        Paragraph = rl['Paragraph']
        elements = []

        self._build_header(elements, rl, st,
                           f"OBLIGACIÓN PRESUPUESTAL No. {op.numero_op}")

        beneficiario_str = str(op.rp.beneficiario) if op.rp and op.rp.beneficiario else 'N/A'
        fields = [
            ('Fecha de Expedición', _fmt_date(op.fecha_expedicion if hasattr(op, 'fecha_expedicion') else None)),
            ('Vigencia Fiscal', op.vigencia_fiscal),
            ('Estado', op.get_estado_display()),
            ('RP Asociado', op.rp.numero_rp if op.rp else 'N/A'),
            ('Beneficiario', beneficiario_str),
            ('Documento Soporte', f"{op.get_documento_tipo_display() if op.documento_tipo else ''} {op.documento_numero or ''}".strip() or 'N/A'),
        ]
        elements.append(self._build_field_table(fields, rl, st))
        elements.append(Spacer(1, 0.15 * inch))

        elements.append(Paragraph("<b>Objeto de la Obligación:</b>", st['label']))
        elements.append(Paragraph(op.objeto_obligacion, st['normal']))
        elements.append(Spacer(1, 0.1 * inch))

        # Tabla de rubros
        headers = ['Rubro', 'Descripción', 'Valor']
        rows = []
        for d in op.detalles_rubro.all():
            rows.append([
                d.rubro_presupuestal.codigo_completo if hasattr(d.rubro_presupuestal, 'codigo_completo') else str(d.rubro_presupuestal),
                d.rubro_presupuestal.nombre_cuenta if hasattr(d.rubro_presupuestal, 'nombre_cuenta') else '',
                _fmt_money(d.valor),
            ])
        rows.append(['', 'TOTAL', _fmt_money(op.valor_total)])
        col_widths = [1.5 * inch, 3.2 * inch, 1.5 * inch]
        elements.append(self._detail_table(headers, rows, col_widths, rl, st))
        elements.append(Spacer(1, 0.3 * inch))

        elements.append(self._build_signatures([
            ('_______________', 'Responsable de Presupuesto'),
            ('_______________', 'Ordenador del Gasto'),
        ], rl, st))

        elements.append(Spacer(1, 0.2 * inch))
        elements.append(Paragraph(
            f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} - GESPRECON",
            st['info'],
        ))

        buf = self._build_doc(elements, rl)
        return buf, f"OP_{op.numero_op}_{op.vigencia_fiscal}.pdf"

    # ------------------------------------------------------------------
    # PP PDF
    # ------------------------------------------------------------------
    def generar_pp_pdf(self, pp_id: int) -> Tuple[BytesIO, str]:
        from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal
        pp = PagoPresupuestal.objects.select_related(
            'empresa', 'op__rp__beneficiario',
        ).get(pk=pp_id, empresa=self.empresa)

        rl = self._imports()
        st = self._make_styles(rl)
        inch = rl['inch']
        Spacer = rl['Spacer']
        Paragraph = rl['Paragraph']
        elements = []

        self._build_header(elements, rl, st,
                           f"COMPROBANTE DE PAGO No. {pp.numero_pp}")

        beneficiario = pp.op.rp.beneficiario if pp.op and pp.op.rp and pp.op.rp.beneficiario else None
        beneficiario_str = str(beneficiario) if beneficiario else 'N/A'

        fields = [
            ('Fecha de Pago', _fmt_date(pp.fecha_pago)),
            ('Vigencia Fiscal', pp.vigencia_fiscal),
            ('Estado', pp.get_estado_display()),
            ('OP Asociada', pp.op.numero_op if pp.op else 'N/A'),
            ('RP Asociado', pp.op.rp.numero_rp if pp.op and pp.op.rp else 'N/A'),
            ('Beneficiario', beneficiario_str),
            ('Medio de Pago', pp.get_medio_pago_display()),
            ('Banco', pp.banco or 'N/A'),
            ('Cuenta', f"{pp.get_tipo_cuenta_display() if pp.tipo_cuenta else ''} {pp.numero_cuenta or ''}".strip() or 'N/A'),
        ]
        elements.append(self._build_field_table(fields, rl, st))
        elements.append(Spacer(1, 0.15 * inch))

        elements.append(Paragraph("<b>Concepto:</b>", st['label']))
        elements.append(Paragraph(pp.concepto_pago, st['normal']))
        elements.append(Spacer(1, 0.1 * inch))

        # Tabla resumen
        headers = ['Concepto', 'Valor']
        rows = [
            ['Valor Bruto', _fmt_money(pp.valor_pago)],
            ['Neto Pagado', _fmt_money(pp.valor_pago)],
        ]
        col_widths = [3.5 * inch, 2 * inch]
        elements.append(self._detail_table(headers, rows, col_widths, rl, st))
        elements.append(Spacer(1, 0.3 * inch))

        elements.append(self._build_signatures([
            ('_______________', 'Tesorero(a)'),
            ('_______________', 'Ordenador del Gasto'),
        ], rl, st))

        elements.append(Spacer(1, 0.2 * inch))
        elements.append(Paragraph(
            f"Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')} - GESPRECON",
            st['info'],
        ))

        buf = self._build_doc(elements, rl)
        return buf, f"PP_{pp.numero_pp}_{pp.vigencia_fiscal}.pdf"
