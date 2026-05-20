"""
Servicio para generar el Comprobante de Pago de Prestaciones Sociales.

Genera un documento HTML (con fallback desde PDF vía WeasyPrint) que certifica
el pago de una o varias prestaciones de una LiquidacionPrestaciones.
"""
from __future__ import annotations

import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Any

logger = logging.getLogger(__name__)

_MESES_ES = {
    1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril',
    5: 'mayo', 6: 'junio', 7: 'julio', 8: 'agosto',
    9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre',
}


def _fmt_moneda(valor: Any) -> str:
    if valor is None:
        return '$ 0'
    try:
        entero = round(float(valor))
        return '$ ' + f'{entero:,}'.replace(',', '.')
    except Exception:
        return str(valor)


def _fmt_fecha(valor: Any) -> str:
    if isinstance(valor, (date, datetime)):
        d = valor
    elif isinstance(valor, str):
        try:
            d = date.fromisoformat(valor)
        except ValueError:
            return valor
    else:
        return str(valor) if valor else ''
    return f'{d.day} de {_MESES_ES[d.month]} de {d.year}'


def _construir_contexto(liquidacion) -> dict:
    """
    Construye el contexto para la plantilla a partir de la liquidacion
    y sus PPs (PagoPresupuestal) confirmados.
    """
    from apps.presupuestal.infrastructure.models import (
        EstadoPP,
        ObligacionPresupuestal,
        PPDetalleRubro,
    )

    empresa = liquidacion.empresa
    empleado = liquidacion.empleado
    beneficiario = getattr(empleado, 'beneficiario', None)

    # Obtener la OP de esta liquidación
    op = ObligacionPresupuestal.objects.filter(
        documento_tipo='NOMINA',
        documento_numero=f'LIQ-{liquidacion.pk}',
        empresa=empresa,
    ).first()

    # Obtener PPs pagados vinculados a la OP
    pagos: list[dict] = []
    total_pagado = Decimal('0')

    if op:
        pp_detalles = PPDetalleRubro.objects.filter(
            op_detalle_rubro__op=op,
            pp__estado=EstadoPP.PAGADO,
        ).select_related('pp', 'rubro_presupuestal').order_by('pp__numero_pp')

        seen_pps: set[int] = set()
        for det in pp_detalles:
            pp = det.pp
            if pp.pk in seen_pps:
                continue
            seen_pps.add(pp.pk)

            pagos.append({
                'numero_pp': pp.numero_pp,
                'concepto': det.rubro_presupuestal.nombre_cuenta,
                'valor': det.valor,
                'valor_fmt': _fmt_moneda(det.valor),
                'fecha_pago': _fmt_fecha(pp.fecha_expedicion),
                'medio_pago': pp.get_medio_pago_display() if hasattr(pp, 'get_medio_pago_display') else pp.medio_pago,
                'numero_comprobante': pp.numero_comprobante_pago or '',
                'observaciones': pp.observaciones or '',
            })
            total_pagado += det.valor

    # Nombre del cargo del empleado
    cargo = ''
    try:
        cargo = empleado.cargo.nombre if hasattr(empleado, 'cargo') and empleado.cargo else ''
    except Exception:
        pass

    # Tipo de liquidacion
    tipo_display = liquidacion.get_tipo_display() if hasattr(liquidacion, 'get_tipo_display') else liquidacion.tipo

    return {
        'empresa': {
            'razon_social': empresa.razon_social,
            'nit': getattr(empresa, 'nit', ''),
            'municipio': getattr(empresa, 'municipio', ''),
            'departamento': getattr(empresa, 'departamento', ''),
            'direccion': getattr(empresa, 'direccion', ''),
            'telefono': getattr(empresa, 'telefono', ''),
        },
        'empleado': {
            'nombre_completo': str(empleado),
            'identificacion': f'{getattr(beneficiario, "tipo_identificacion", "")} {getattr(beneficiario, "numero_identificacion", "")}' if beneficiario else '',
            'cargo': cargo,
        },
        'liquidacion': {
            'id': liquidacion.pk,
            'tipo': tipo_display,
            'fecha_inicio': _fmt_fecha(liquidacion.fecha_inicio_periodo),
            'fecha_fin': _fmt_fecha(liquidacion.fecha_fin_periodo),
            'estado': liquidacion.get_estado_display() if hasattr(liquidacion, 'get_estado_display') else liquidacion.estado,
        },
        'pagos': pagos,
        'total_pagado': total_pagado,
        'total_pagado_fmt': _fmt_moneda(total_pagado),
        'fecha_emision': _fmt_fecha(date.today()),
    }


def renderizar_html(liquidacion) -> str:
    """Renderiza la plantilla Jinja2 con el contexto del comprobante."""
    from pathlib import Path

    from jinja2 import Environment, FileSystemLoader, select_autoescape

    templates_dir = Path(__file__).parent.parent / 'templates' / 'resoluciones'
    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(['html']),
    )
    ctx = _construir_contexto(liquidacion)
    template = env.get_template('comprobante_pago_prestaciones.html')
    return template.render(**ctx)


def generar_pdf(liquidacion) -> bytes:
    """Genera el PDF del comprobante. Lanza RuntimeError si WeasyPrint no está disponible."""
    try:
        import weasyprint
    except (ImportError, OSError) as exc:
        raise RuntimeError(f'WeasyPrint no disponible: {exc}') from exc

    html = renderizar_html(liquidacion)
    return weasyprint.HTML(string=html).write_pdf()
