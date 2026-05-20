"""
Use Case: Generar Resolución de Liquidación del Presupuesto
Sistema de Gestión Presupuestal - GESPRECON

Genera la Resolución oficial de liquidación del presupuesto de ingresos y gastos
para entidades públicas territoriales colombianas (Personerías, Concejos, Alcaldías, EICE).

Base legal:
- Personería: Ley 136/1994, Ley 177/1994, Decreto 568/1996 Art. 34
- Concejo: Decreto 111/1996 Arts. 38 y 95, Ley 617/2000
- Alcaldía: Decreto 111/1996 (EOP), Ley 617/2000
- EICE: Ley 142/1994, Decreto 111/1996
"""
from __future__ import annotations

import os
from io import BytesIO
from datetime import date
from decimal import Decimal
from typing import List

from apps.comun.models.empresa import Empresa


# ── Helpers ─────────────────────────────────────────────────────────────────

_MESES_ES = [
    'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
    'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre',
]

_UNIDADES = [
    '', 'UN', 'DOS', 'TRES', 'CUATRO', 'CINCO', 'SEIS', 'SIETE', 'OCHO', 'NUEVE',
    'DIEZ', 'ONCE', 'DOCE', 'TRECE', 'CATORCE', 'QUINCE',
    'DIECISÉIS', 'DIECISIETE', 'DIECIOCHO', 'DIECINUEVE',
    'VEINTE', 'VEINTIÚN', 'VEINTIDÓS', 'VEINTITRÉS', 'VEINTICUATRO',
    'VEINTICINCO', 'VEINTISÉIS', 'VEINTISIETE', 'VEINTIOCHO', 'VEINTINUEVE',
]
_DECENAS = [
    '', 'DIEZ', 'VEINTE', 'TREINTA', 'CUARENTA', 'CINCUENTA',
    'SESENTA', 'SETENTA', 'OCHENTA', 'NOVENTA',
]
_CENTENAS = [
    '', 'CIENTO', 'DOSCIENTOS', 'TRESCIENTOS', 'CUATROCIENTOS', 'QUINIENTOS',
    'SEISCIENTOS', 'SETECIENTOS', 'OCHOCIENTOS', 'NOVECIENTOS',
]


def _tres_digitos(n: int) -> str:
    if n == 0:
        return ''
    if n == 100:
        return 'CIEN'
    partes: list[str] = []
    c, r = divmod(n, 100)
    if c:
        partes.append(_CENTENAS[c])
    if r < 30:
        if r:
            partes.append(_UNIDADES[r])
    else:
        d, u = divmod(r, 10)
        if u:
            partes.append(f'{_DECENAS[d]} Y {_UNIDADES[u]}')
        else:
            partes.append(_DECENAS[d])
    return ' '.join(partes)


def numero_a_letras(valor) -> str:
    """Convierte valor numérico a texto en español (pesos colombianos, sin centavos)."""
    n = int(Decimal(str(valor)))
    if n == 0:
        return 'CERO PESOS M/CTE'

    partes: list[str] = []
    billones, n        = divmod(n, 1_000_000_000_000)  # 10^12
    miles_millones, n  = divmod(n, 1_000_000_000)       # 10^9
    millones, n        = divmod(n, 1_000_000)            # 10^6
    miles, unidades    = divmod(n, 1_000)                # 10^3

    if billones:
        label = 'BILLÓN' if billones == 1 else 'BILLONES'
        partes.append(f'{_tres_digitos(billones)} {label}')

    if miles_millones:
        if miles_millones == 1:
            partes.append('MIL MILLONES')
        else:
            partes.append(f'{_tres_digitos(miles_millones)} MIL MILLONES')

    if millones:
        if millones == 1:
            partes.append('UN MILLÓN')
        else:
            partes.append(f'{_tres_digitos(millones)} MILLONES')

    if miles:
        if miles == 1:
            partes.append('MIL')
        else:
            partes.append(f'{_tres_digitos(miles)} MIL')

    if unidades:
        partes.append(_tres_digitos(unidades))

    return ' '.join(partes) + ' PESOS M/CTE'


def _fecha_larga(d: date) -> str:
    return f"{d.day} de {_MESES_ES[d.month - 1]} de {d.year}"


def _fmt_cop(valor) -> str:
    if valor is None:
        valor = Decimal('0')
    return f"$ {int(Decimal(str(valor))):,}".replace(',', '.')


# ── Textos por tipo de entidad ───────────────────────────────────────────────

def _textos_entidad(empresa: Empresa, acuerdo_referencia: str, vigencia: int):
    """Retorna los textos jurídicos específicos según el subtipo de entidad."""
    subtipo = (empresa.subtipo_entidad or '').upper()
    nombre_entidad = empresa.razon_social_o_nombre.upper()
    municipio = empresa.ciudad.upper() if empresa.ciudad else 'EL MUNICIPIO'

    if subtipo == 'PERSONERIA':
        cargo_firmante_default = 'Personero(a) Municipal'
        autoridad = f'EL(LA) PERSONERO(A) MUNICIPAL DE {municipio}'
        tipo_acto = 'RESOLUCIÓN'
        base_legal = (
            'sus atribuciones Legales, en especial las conferidas por la Ley 136 de 1994, '
            'Ley 177 de 1994, Artículo 34 del Decreto No. 568 de 1996, Ley 617 del 2000 y '
            'demás normas concordantes'
        )
        titulo_doc = (
            f'POR LA CUAL SE LIQUIDA EL PRESUPUESTO DE INGRESOS Y GASTOS DE LA '
            f'PERSONERÍA MUNICIPAL DE {municipio} PARA LA VIGENCIA FISCAL {vigencia}'
        )
        considerando = (
            f'Que el {acuerdo_referencia or "Concejo Municipal aprobó el presupuesto"} '
            f'aprobó el presupuesto de ingresos y gastos de la Personería Municipal de {municipio.title()} '
            f'para la vigencia fiscal {vigencia}; '
            f'Que de conformidad con el Artículo 34 del Decreto 568 de 1996 corresponde al Personero '
            f'Municipal desagregar el presupuesto aprobado; '
            f'Que se hace necesario liquidar el presupuesto de ingresos y gastos de la Personería '
            f'Municipal para la vigencia {vigencia}.'
        )
        sancione = 'NOTIFÍQUESE, PUBLÍQUESE Y CÚMPLASE'

    elif subtipo == 'CONCEJO':
        cargo_firmante_default = 'Presidente del Concejo Municipal'
        autoridad = f'EL CONCEJO MUNICIPAL DE {municipio}'
        tipo_acto = 'ACUERDO'
        base_legal = (
            'sus atribuciones Legales, en especial las conferidas por los Artículos 313 y 315 '
            'de la Constitución Política, Artículos 38 y 95 del Decreto No. 111 de 1996 '
            '(Estatuto Orgánico del Presupuesto), Ley 617 del 2000 y demás normas concordantes'
        )
        titulo_doc = (
            f'POR EL CUAL SE LIQUIDA EL PRESUPUESTO DE INGRESOS Y GASTOS DEL '
            f'CONCEJO MUNICIPAL DE {municipio} PARA LA VIGENCIA FISCAL {vigencia}'
        )
        considerando = (
            f'Que el {acuerdo_referencia or "Concejo Municipal adoptó el presupuesto"} '
            f'adoptó el presupuesto de ingresos y gastos del Concejo Municipal de {municipio.title()} '
            f'para la vigencia fiscal {vigencia}; '
            f'Que de conformidad con las normas orgánicas del presupuesto corresponde al Concejo '
            f'Municipal expedir el acto de liquidación; '
            f'Que se hace necesario liquidar el presupuesto para la vigencia {vigencia}.'
        )
        sancione = 'PUBLÍQUESE Y CÚMPLASE'

    elif subtipo == 'ALCALDIA':
        cargo_firmante_default = 'Alcalde Municipal'
        autoridad = f'EL ALCALDE MUNICIPAL DE {municipio}'
        tipo_acto = 'DECRETO'
        base_legal = (
            'sus atribuciones Legales, en especial las conferidas por el Artículo 315 de la '
            'Constitución Política, Artículo 67 del Decreto No. 111 de 1996 (Estatuto Orgánico '
            'del Presupuesto), Ley 617 del 2000 y demás normas concordantes'
        )
        titulo_doc = (
            f'POR EL CUAL SE LIQUIDA EL PRESUPUESTO DE RENTAS E INGRESOS Y DE GASTOS E '
            f'INVERSIONES DEL MUNICIPIO DE {municipio} PARA LA VIGENCIA FISCAL {vigencia}'
        )
        considerando = (
            f'Que el {acuerdo_referencia or "Concejo Municipal aprobó el Acuerdo de Presupuesto"} '
            f'aprobó el presupuesto de rentas e ingresos y de gastos e inversiones del Municipio de {municipio.title()} '
            f'para la vigencia fiscal {vigencia}; '
            f'Que de conformidad con el Artículo 67 del Decreto 111 de 1996 corresponde al Alcalde '
            f'expedir el Decreto de Liquidación del Presupuesto; '
            f'Que se hace necesario liquidar el presupuesto municipal para la vigencia {vigencia}.'
        )
        sancione = 'PUBLÍQUESE Y CÚMPLASE'

    else:
        # EICE y demás entidades
        cargo_firmante_default = 'Representante Legal'
        autoridad = f'LA JUNTA DIRECTIVA DE {nombre_entidad}'
        tipo_acto = 'RESOLUCIÓN'
        base_legal = (
            'sus atribuciones Legales, en especial las conferidas por la Ley 142 de 1994, '
            'Decreto No. 111 de 1996, Ley 617 del 2000 y los Estatutos de la entidad'
        )
        titulo_doc = (
            f'POR LA CUAL SE LIQUIDA EL PRESUPUESTO DE INGRESOS Y GASTOS DE '
            f'{nombre_entidad} PARA LA VIGENCIA FISCAL {vigencia}'
        )
        considerando = (
            f'Que el {acuerdo_referencia or "órgano competente aprobó el presupuesto"} '
            f'aprobó el presupuesto de ingresos y gastos de {nombre_entidad} '
            f'para la vigencia fiscal {vigencia}; '
            f'Que se hace necesario expedir la liquidación del presupuesto para la vigencia {vigencia}.'
        )
        sancione = 'NOTIFÍQUESE, PUBLÍQUESE Y CÚMPLASE'

    return {
        'cargo_firmante_default': cargo_firmante_default,
        'autoridad': autoridad,
        'tipo_acto': tipo_acto,
        'base_legal': base_legal,
        'titulo_doc': titulo_doc,
        'considerando': considerando,
        'sancione': sancione,
    }


# ── Use Case ─────────────────────────────────────────────────────────────────

class GenerarResolucionPresupuestalUseCase:
    """
    Genera la Resolución (o Decreto/Acuerdo) de Liquidación del Presupuesto en PDF.

    Parámetros:
        empresa             — tenant actual
        vigencia            — año fiscal (int)
        numero_resolucion   — número del acto ("001", "025", etc.)
        fecha               — fecha de expedición (date)
        acuerdo_referencia  — texto referencia al acuerdo del Concejo
        firmante_nombre     — nombre completo del firmante
        firmante_cargo      — cargo del firmante (si se omite, se usa el default)
    """

    def __init__(self, empresa: Empresa):
        self.empresa = empresa

    def ejecutar(
        self,
        vigencia: int,
        numero_resolucion: str,
        fecha: date,
        acuerdo_referencia: str,
        firmante_nombre: str,
        firmante_cargo: str | None = None,
    ) -> tuple[BytesIO, str]:
        from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal

        rubros_ingreso = list(
            RubroPresupuestal.objects.filter(
                empresa=self.empresa,
                vigencia=vigencia,
                tipo_presupuesto='INGRESO',
            ).order_by('codigo_completo')
        )
        rubros_gasto = list(
            RubroPresupuestal.objects.filter(
                empresa=self.empresa,
                vigencia=vigencia,
                tipo_presupuesto='GASTO',
            ).order_by('codigo_completo')
        )

        total_ingresos = sum(
            (r.presupuesto_inicial or Decimal('0'))
            for r in rubros_ingreso if r.tipo == 'C'
        )
        total_gastos = sum(
            (r.presupuesto_inicial or Decimal('0'))
            for r in rubros_gasto if r.tipo == 'C'
        )

        textos = _textos_entidad(self.empresa, acuerdo_referencia, vigencia)
        if not firmante_cargo:
            firmante_cargo = textos['cargo_firmante_default']

        buf = self._build_pdf(
            rubros_ingreso=rubros_ingreso,
            rubros_gasto=rubros_gasto,
            total_ingresos=total_ingresos,
            total_gastos=total_gastos,
            textos=textos,
            vigencia=vigencia,
            numero_resolucion=numero_resolucion,
            fecha=fecha,
            firmante_nombre=firmante_nombre,
            firmante_cargo=firmante_cargo,
        )
        tipo_acto = textos['tipo_acto']
        filename = f'{tipo_acto}_{numero_resolucion}_{vigencia}_presupuesto.pdf'
        return buf, filename

    # ── PDF construction ─────────────────────────────────────────────────────

    def _build_pdf(
        self,
        rubros_ingreso,
        rubros_gasto,
        total_ingresos,
        total_gastos,
        textos,
        vigencia,
        numero_resolucion,
        fecha,
        firmante_nombre,
        firmante_cargo,
    ) -> BytesIO:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch, cm
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle,
            Paragraph, Spacer, HRFlowable, KeepTogether,
        )
        from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY

        # ── Styles ──────────────────────────────────────────────────────────
        base = getSampleStyleSheet()

        def S(name, **kw):
            kw.setdefault('parent', base['Normal'])
            return ParagraphStyle(name, **kw)

        ent_nombre = S('EntNombre', fontSize=11, alignment=TA_CENTER, fontName='Helvetica-Bold', spaceAfter=1)
        ent_info   = S('EntInfo',   fontSize=8,  alignment=TA_CENTER, textColor=colors.HexColor('#444444'), spaceAfter=1)
        titulo     = S('Titulo',    fontSize=12, alignment=TA_CENTER, fontName='Helvetica-Bold', spaceBefore=6, spaceAfter=2)
        subtitulo  = S('Subtitulo', fontSize=9,  alignment=TA_CENTER, fontName='Helvetica-BoldOblique', spaceAfter=6)
        body       = S('Body',      fontSize=8,  alignment=TA_JUSTIFY, leading=12, spaceAfter=4)
        art_titulo = S('ArtTit',    fontSize=8,  fontName='Helvetica-Bold', spaceBefore=6, spaceAfter=2)
        art_body   = S('ArtBody',   fontSize=8,  alignment=TA_JUSTIFY, leading=12, spaceAfter=4, leftIndent=10)
        firma_st   = S('Firma',     fontSize=8,  alignment=TA_CENTER, spaceBefore=30)
        tabla_hdr  = S('TbHdr',     fontSize=7,  fontName='Helvetica-Bold', alignment=TA_CENTER)
        tabla_cel  = S('TbCel',     fontSize=7,  leading=9)
        tabla_bold = S('TbBold',    fontSize=7,  fontName='Helvetica-Bold', leading=9)
        tabla_num  = S('TbNum',     fontSize=7,  alignment=4, leading=9)   # TA_RIGHT = 4
        tabla_num_b= S('TbNumB',    fontSize=7,  fontName='Helvetica-Bold', alignment=4, leading=9)

        COLOR_HDR  = colors.HexColor('#1B3A5C')
        COLOR_ALT  = colors.HexColor('#F2F6FC')

        elements = []
        W = letter[0] - 1.4 * inch  # usable width

        # ── Header institucional ─────────────────────────────────────────────
        if self.empresa.logotipo and hasattr(self.empresa.logotipo, 'path'):
            try:
                if os.path.exists(self.empresa.logotipo.path):
                    from reportlab.platypus import Image
                    img = Image(self.empresa.logotipo.path, width=0.8*inch, height=0.8*inch)
                    elements.append(img)
            except Exception:
                pass

        elements.append(Paragraph(self.empresa.razon_social_o_nombre.upper(), ent_nombre))
        if self.empresa.nit:
            elements.append(Paragraph(f'NIT: {self.empresa.nit}', ent_info))
        if self.empresa.direccion_completa:
            elements.append(Paragraph(self.empresa.direccion_completa, ent_info))
        if self.empresa.telefono:
            elements.append(Paragraph(f'Tel: {self.empresa.telefono}', ent_info))
        if self.empresa.email:
            elements.append(Paragraph(self.empresa.email, ent_info))

        elements.append(HRFlowable(width='100%', thickness=1.5, color=COLOR_HDR, spaceAfter=6))

        # ── Encabezado del acto ──────────────────────────────────────────────
        tipo_acto = textos['tipo_acto']
        titulo_acto = f'{tipo_acto} No. {numero_resolucion}'
        fecha_str = f'({_fecha_larga(fecha).upper()})'
        elements.append(Paragraph(titulo_acto, titulo))
        elements.append(Paragraph(fecha_str, ent_info))
        elements.append(Spacer(1, 4))
        elements.append(Paragraph(textos['titulo_doc'], subtitulo))
        elements.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#AAAAAA'), spaceAfter=6))

        # ── Autoridad ────────────────────────────────────────────────────────
        elements.append(Paragraph(textos['autoridad'], art_titulo))
        elements.append(Paragraph(
            f'En uso de {textos["base_legal"]},',
            body,
        ))

        # ── CONSIDERANDO ────────────────────────────────────────────────────
        elements.append(Paragraph('<b>CONSIDERANDO:</b>', art_titulo))
        for frase in textos['considerando'].split(';'):
            frase = frase.strip()
            if frase:
                elements.append(Paragraph(f'Que {frase};' if not frase.startswith('Que') else f'{frase};', body))

        # ── RESUELVE ─────────────────────────────────────────────────────────
        elements.append(Paragraph('<b>RESUELVE:</b>', art_titulo))

        # Art 1° — Ingresos
        elements.append(Paragraph(
            f'<b>Artículo 1°.</b> Fíjase el presupuesto de ingresos de '
            f'{self.empresa.razon_social_o_nombre} para la vigencia fiscal {vigencia} '
            f'en la suma de <b>{_fmt_cop(total_ingresos)}</b> '
            f'({numero_a_letras(total_ingresos)}), desagregado así:',
            art_body,
        ))
        elements.append(self._tabla_rubros(rubros_ingreso, total_ingresos, W,
                                            'ARTÍCULO', 'DETALLE',
                                            COLOR_HDR, COLOR_ALT,
                                            tabla_hdr, tabla_cel, tabla_bold, tabla_num, tabla_num_b))
        elements.append(Spacer(1, 8))

        # Art 2° — Gastos
        elements.append(Paragraph(
            f'<b>Artículo 2°.</b> Fíjase el presupuesto de gastos e inversiones de '
            f'{self.empresa.razon_social_o_nombre} para la vigencia fiscal {vigencia} '
            f'en la suma de <b>{_fmt_cop(total_gastos)}</b> '
            f'({numero_a_letras(total_gastos)}), desagregado así:',
            art_body,
        ))
        elements.append(self._tabla_rubros(rubros_gasto, total_gastos, W,
                                            'ARTÍCULO', 'DESCRIPCIÓN',
                                            COLOR_HDR, COLOR_ALT,
                                            tabla_hdr, tabla_cel, tabla_bold, tabla_num, tabla_num_b))
        elements.append(Spacer(1, 8))

        # Art 3° — Definiciones
        definiciones = self._recopilar_definiciones(rubros_ingreso + rubros_gasto)
        elements.append(Paragraph(
            f'<b>Artículo 3°.</b> Para los efectos de interpretación y ejecución del '
            f'presente presupuesto, las definiciones de los rubros son las siguientes:',
            art_body,
        ))
        if definiciones:
            for codigo, nombre, definicion in definiciones:
                elements.append(Paragraph(
                    f'<b>{codigo} — {nombre}:</b> {definicion}',
                    art_body,
                ))
        else:
            elements.append(Paragraph(
                'Las definiciones se ajustarán a las establecidas en el Catálogo de '
                'Clasificación Presupuestal para Entidades Territoriales (CCPET).',
                art_body,
            ))

        # Art 4° — Traslados
        elements.append(Paragraph(
            f'<b>Artículo 4°.</b> Los traslados, adiciones y reducciones al presupuesto '
            f'de la presente vigencia fiscal {vigencia} se efectuarán de conformidad con '
            f'lo establecido en el Decreto No. 111 de 1996 y demás normas concordantes.',
            art_body,
        ))

        # Art 5° — Responsabilidad
        elements.append(Paragraph(
            f'<b>Artículo 5°.</b> Los funcionarios que autoricen gastos o compromisos sin '
            f'el lleno de los requisitos legales, en especial sin el respectivo Certificado '
            f'de Disponibilidad Presupuestal, responderán civil y penalmente por tal acto, '
            f'sin perjuicio de la sanción disciplinaria correspondiente.',
            art_body,
        ))

        # Art 6° — Vigencia
        elements.append(Paragraph(
            f'<b>Artículo 6°.</b> La presente {tipo_acto.lower()} rige a partir del '
            f'1° de enero de {vigencia} y deroga las disposiciones que le sean contrarias.',
            art_body,
        ))

        # ── Sanciónese ───────────────────────────────────────────────────────
        elements.append(Spacer(1, 8))
        elements.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#AAAAAA'), spaceAfter=4))
        elements.append(Paragraph(textos['sancione'], S('Sanc', fontSize=9, alignment=TA_CENTER, fontName='Helvetica-Bold')))
        elements.append(Paragraph(
            f'Dado en {self.empresa.ciudad}, a los {_fecha_larga(fecha)}.',
            S('Dado', fontSize=8, alignment=TA_CENTER, spaceAfter=2),
        ))

        # ── Firma ────────────────────────────────────────────────────────────
        elements.append(Spacer(1, 30))
        firma_table_data = [[
            Paragraph(
                f'____________________________________<br/>'
                f'<b>{firmante_nombre.upper()}</b><br/>'
                f'{firmante_cargo}',
                firma_st,
            )
        ]]
        firma_table = Table(firma_table_data, colWidths=[W])
        firma_table.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
        elements.append(firma_table)

        # ── Pie de página ────────────────────────────────────────────────────
        elements.append(Spacer(1, 10))
        elements.append(Paragraph(
            f'Documento generado el {_fecha_larga(fecha)} — GESPRECON',
            S('Pie', fontSize=6, alignment=TA_CENTER, textColor=colors.HexColor('#888888')),
        ))

        # ── Build ────────────────────────────────────────────────────────────
        buf = BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=letter,
            rightMargin=0.7 * inch,
            leftMargin=0.7 * inch,
            topMargin=0.6 * inch,
            bottomMargin=0.6 * inch,
        )
        doc.build(elements)
        buf.seek(0)
        return buf

    def _tabla_rubros(self, rubros, total, W, col_art, col_detalle,
                       color_hdr, color_alt,
                       st_hdr, st_cel, st_bold, st_num, st_num_b):
        """Construye tabla jerárquica de rubros para Art. 1 o Art. 2."""
        from reportlab.platypus import Table, TableStyle
        from reportlab.lib import colors

        COL_ART_W  = W * 0.22
        COL_DET_W  = W * 0.55
        COL_VAL_W  = W * 0.23

        data = [[
            self._p(col_art, st_hdr),
            self._p(col_detalle, st_hdr),
            self._p('APROPIACIÓN INICIAL', st_hdr),
        ]]
        styles_extra = []
        row_idx = 1

        for r in rubros:
            is_padre = (r.tipo == 'A')
            codigo = r.codigo_completo or ''
            nombre = r.nombre_cuenta or ''
            valor = r.presupuesto_inicial or Decimal('0')

            celda_codigo = self._p(codigo, st_bold if is_padre else st_cel)
            celda_nombre = self._p(nombre.upper() if is_padre else nombre, st_bold if is_padre else st_cel)

            if is_padre:
                celda_valor = self._p('', st_num)
            else:
                celda_valor = self._p(_fmt_cop(valor), st_num)

            data.append([celda_codigo, celda_nombre, celda_valor])

            if is_padre:
                styles_extra.append(('BACKGROUND', (0, row_idx), (-1, row_idx), colors.HexColor('#DCE8F5')))

            row_idx += 1

        # Total row
        data.append([
            self._p('', st_num_b),
            self._p('TOTAL PRESUPUESTO', st_bold),
            self._p(_fmt_cop(total), st_num_b),
        ])
        styles_extra.append(('BACKGROUND', (0, row_idx), (-1, row_idx), colors.HexColor('#1B3A5C')))
        styles_extra.append(('TEXTCOLOR', (0, row_idx), (-1, row_idx), colors.white))

        t = Table(data, colWidths=[COL_ART_W, COL_DET_W, COL_VAL_W], repeatRows=1)
        base_style = [
            ('BACKGROUND', (0, 0), (-1, 0), color_hdr),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTSIZE', (0, 0), (-1, 0), 7),
            ('ALIGN', (2, 0), (2, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 0.3, colors.HexColor('#CCCCCC')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('ROWBACKGROUNDS', (0, 1), (-1, row_idx - 1), [colors.white, color_alt]),
        ]
        t.setStyle(TableStyle(base_style + styles_extra))
        return t

    def _p(self, text, style):
        from reportlab.platypus import Paragraph
        return Paragraph(str(text), style)

    def _recopilar_definiciones(self, rubros) -> List[tuple]:
        """Retorna [(codigo, nombre, definicion)] para rubros con definición."""
        result = []
        seen = set()
        for r in rubros:
            if r.definicion and r.id not in seen:
                seen.add(r.id)
                result.append((r.codigo_completo, r.nombre_cuenta, r.definicion))
        return result
