"""
Servicio para generar la Resolución de Liquidación de Prestaciones Sociales.

Transforma el snapshot `desglose_calculo` de una LiquidacionPrestaciones en el
contexto Jinja2 requerido por la plantilla `resoluciones/resolucion_prestaciones.html`
y produce el PDF usando WeasyPrint.
"""
from __future__ import annotations

import logging
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from apps.comun.utils.money import m2

logger = logging.getLogger(__name__)

# ── Constantes de configuración ──────────────────────────────────────────────

_MESES_ES = {
    1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril',
    5: 'mayo', 6: 'junio', 7: 'julio', 8: 'agosto',
    9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre',
}

# Orden de aparición en la resolución
_ORDEN_PRESTACIONES = [
    'prima_vacaciones',
    'bonificacion_servicios',
    'bonificacion_recreacion',
    'vacaciones',
    'prima_servicios',
    'prima_navidad',
    'cesantias',
    'intereses_cesantias',
]

# Nombre legal de cada prestación
_NOMBRE_PRESTACION = {
    'prima_vacaciones':        'Prima de Vacaciones',
    'bonificacion_servicios':  'Bonificación por Servicios Prestados',
    'bonificacion_recreacion': 'Bonificación Especial de Recreación',
    'vacaciones':              'Vacaciones',
    'prima_servicios':         'Prima de Servicios',
    'prima_navidad':           'Prima de Navidad',
    'cesantias':               'Cesantías',
    'intereses_cesantias':     'Intereses sobre Cesantías',
}

# Campo correspondiente en LiquidacionPrestaciones para cada clave desglose
_CAMPO_LIQUIDACION = {
    'prima_vacaciones':        'prima_vacaciones',
    'bonificacion_servicios':  'bonificacion_servicios',
    'bonificacion_recreacion': 'bonificacion_recreacion',
    'vacaciones':              'vacaciones',
    'prima_servicios':         'prima_servicios',
    'prima_navidad':           'prima_navidad',
    'cesantias':               'cesantias',
    'intereses_cesantias':     'intereses_cesantias',
}

# Etiquetas legibles para los componentes del cálculo
_ETIQUETA_COMPONENTE = {
    'salario_base':               'Salario básico mensual',
    'auxilio_transporte':         'Auxilio de transporte',
    'doceava_bonificacion':       'Doceava parte de bonificación por servicios',
    'doceava_prima_servicios':    'Doceava parte de prima de servicios',
    'doceava_prima_vacaciones':   'Doceava parte de prima de vacaciones',
    'doceava_prima_navidad':      'Doceava parte de prima de navidad',
    'otros_factores_salariales':  'Otros factores salariales',
    'otros_factores':             'Otros factores salariales',
    'cesantias_base':             'Cesantías sobre las cuales se calculan intereses',
}


# ── Filtros Jinja2 ────────────────────────────────────────────────────────────

def _filtro_moneda(valor: Any) -> str:
    """Formato colombiano: $ 1.234.567 (punto como separador de miles, sin centavos)."""
    if valor is None:
        return '$ 0'
    if isinstance(valor, (int, float, Decimal)):
        entero = round(float(valor))
        # Formato con coma → reemplazar por punto (estilo colombiano)
        return '$ ' + f'{entero:,}'.replace(',', '.')
    return str(valor)


def _filtro_pesos_letras(valor: Any) -> str:
    """Devuelve el valor en letras al estilo de documentos legales colombianos."""
    from apps.nomina.application.utils.numero_a_letras import pesos_a_letras
    if valor is None:
        return 'CERO PESOS ($ 0) M/CTE'
    try:
        return pesos_a_letras(float(valor))
    except Exception:
        return str(valor)


def _filtro_fecha(valor: Any, formato: str = '%d de %B de %Y') -> str:
    """Formatea una fecha. Acepta date, datetime o string ISO."""
    if isinstance(valor, (date, datetime)):
        d = valor
    elif isinstance(valor, str):
        try:
            d = date.fromisoformat(valor)
        except ValueError:
            return valor
    else:
        return str(valor) if valor else ''

    # Formatear manualmente para salida en español
    return f'{d.day} de {_MESES_ES[d.month]} de {d.year}'


# ── Construcción de contexto ──────────────────────────────────────────────────

def _construir_prestacion(
    clave: str,
    datos_desglose: dict,
    valor_liquidacion: float,
    letra: str,
) -> dict:
    """
    Transforma una entrada del desglose JSON en el dict que espera la plantilla.

    Estructura del dict resultado:
    {
        nombre, letra, componentes: [{etiqueta, valor}],
        base_liquidacion, formula_descripcion, valor, rubro
    }
    """
    nombre = _NOMBRE_PRESTACION.get(clave, clave.replace('_', ' ').title())
    componentes = []

    # ── Casos especiales ──────────────────────────────────────────────────────
    if clave == 'vacaciones':
        tipo = datos_desglose.get('tipo_liquidacion', '')
        dias_anio = datos_desglose.get('dias_por_anio', '')
        dias_trab = datos_desglose.get('dias_trabajados', '')
        dias_prop = datos_desglose.get('dias_proporcionales', '')
        sal_base  = datos_desglose.get('salario_base', 0)
        if tipo:
            componentes.append({'etiqueta': 'Modalidad', 'valor': tipo})
        if dias_anio:
            componentes.append({'etiqueta': 'Días por año (factor)', 'valor': f'{dias_anio} días/año'})
        if dias_trab:
            componentes.append({'etiqueta': 'Días trabajados en el período', 'valor': f'{dias_trab} días'})
        if dias_prop:
            componentes.append({'etiqueta': 'Días proporcionales a reconocer', 'valor': f'{round(float(dias_prop), 2)} días'})
        componentes.append({'etiqueta': 'Salario básico mensual', 'valor': sal_base})
        base_liquidacion = None  # vacaciones no tiene "base" separada

    elif clave == 'intereses_cesantias':
        ces_base  = datos_desglose.get('cesantias_base', 0)
        tasa      = datos_desglose.get('tasa_anual', '12%')
        dias_int  = datos_desglose.get('dias', datos_desglose.get('dias_intereses', ''))
        componentes.append({'etiqueta': 'Cesantías sobre las cuales se calculan intereses', 'valor': ces_base})
        componentes.append({'etiqueta': 'Tasa anual de interés', 'valor': tasa})
        if dias_int:
            componentes.append({'etiqueta': 'Días del período', 'valor': f'{dias_int} días'})
        base_liquidacion = None

    else:
        # Prestaciones con estructura genérica: componentes + base_calculo + dias
        raw_comp = datos_desglose.get('componentes', {})
        for campo, val in raw_comp.items():
            if val and float(val) != 0:
                etiqueta = _ETIQUETA_COMPONENTE.get(campo, campo.replace('_', ' ').title())
                componentes.append({'etiqueta': etiqueta, 'valor': val})
        # Datos especiales de bonificación_servicios
        if clave == 'bonificacion_servicios':
            porcentaje = datos_desglose.get('porcentaje')
            if porcentaje:
                componentes.append({'etiqueta': 'Porcentaje de bonificación aplicado', 'valor': f'{porcentaje}%'})
        dias = datos_desglose.get('dias', '')
        if dias:
            componentes.append({'etiqueta': 'Días del período liquidado', 'valor': f'{dias} días'})
        base_liquidacion = datos_desglose.get('base_calculo')

    formula = datos_desglose.get('formula', '')

    return {
        'nombre':             nombre,
        'letra':              letra,
        'componentes':        componentes,
        'base_liquidacion':   base_liquidacion,
        'formula_descripcion': formula,
        'valor':              valor_liquidacion,
        'rubro':              None,  # Se puede parametrizar en versiones futuras
    }


def construir_contexto(
    liquidacion,
    numero_resolucion: str | None = None,
    fecha_resolucion: date | None = None,
) -> dict:
    """
    Construye el contexto completo para la plantilla de resolución.

    Args:
        liquidacion: instancia de LiquidacionPrestaciones
        numero_resolucion: número textual de la resolución (ej: "025-2025")
        fecha_resolucion: fecha del acto administrativo (default: hoy)
    """
    empresa = liquidacion.empresa
    empleado = liquidacion.empleado

    fecha_res = fecha_resolucion or date.today()
    num_res = numero_resolucion or f'{liquidacion.pk:04d}-{fecha_res.year}'

    # ── Título de la resolución ────────────────────────────────────────────────
    tipo_display = liquidacion.get_tipo_display().upper()
    titulo = f'POR MEDIO DE LA CUAL SE RECONOCE Y ORDENA EL PAGO DE {tipo_display} DE PRESTACIONES SOCIALES'

    # ── Autoridad (quien firma) ────────────────────────────────────────────────
    firmante_nombre = empresa.representante_legal or 'EL REPRESENTANTE LEGAL'
    firmante_cargo  = empresa.cargo_representante or 'REPRESENTANTE LEGAL'
    autoridad_label = f'{firmante_cargo.upper()} DE {(empresa.razon_social or empresa.nombre).upper()}'

    # ── Lista de prestaciones (solo las que tienen valor > 0) ─────────────────
    desglose = liquidacion.desglose_calculo or {}
    prestaciones = []
    letras = 'abcdefghijklmnopqrstuvwxyz'
    idx = 0

    for clave in _ORDEN_PRESTACIONES:
        if clave not in desglose:
            continue
        campo = _CAMPO_LIQUIDACION[clave]
        valor_liq = float(getattr(liquidacion, campo, 0) or 0)
        if valor_liq <= 0:
            continue
        letra = letras[idx] if idx < len(letras) else str(idx + 1)
        prestaciones.append(
            _construir_prestacion(clave, desglose[clave], valor_liq, letra)
        )
        idx += 1

    # ── Datos del empleado ────────────────────────────────────────────────────
    empleado_ctx = {
        'nombre_completo': empleado.nombre_completo,
        'tipo_identificacion': empleado.tipo_identificacion,
        'numero_identificacion': empleado.numero_identificacion,
        'ciudad': getattr(empleado.beneficiario, 'ciudad', '') or '',
        'cargo': empleado.cargo,
    }

    # ── Datos de la liquidación ────────────────────────────────────────────────
    liquidacion_ctx = {
        'fecha_inicio': liquidacion.fecha_inicio,
        'fecha_fin':    liquidacion.fecha_fin,
        'total_neto':   m2(liquidacion.total_neto),
    }

    # ── Empresa ───────────────────────────────────────────────────────────────
    empresa_ctx = {
        'razon_social': empresa.razon_social or empresa.nombre,
        'municipio':    empresa.ciudad,
    }

    return {
        'numero_resolucion':     num_res,
        'fecha_resolucion_larga': _filtro_fecha(fecha_res),
        'fecha_resolucion_dia':   str(fecha_res.day),
        'fecha_resolucion_mes':   _MESES_ES[fecha_res.month],
        'fecha_resolucion_anio':  str(fecha_res.year),
        'titulo_resolucion':      titulo,
        'autoridad':              autoridad_label,
        'empresa':                empresa_ctx,
        'empleado':               empleado_ctx,
        'liquidacion':            liquidacion_ctx,
        'prestaciones':           prestaciones,
        'firmante': {
            'nombre': firmante_nombre,
            'cargo':  firmante_cargo,
        },
        'op_numero': None,
    }


# ── Renderizado ───────────────────────────────────────────────────────────────

def _crear_entorno_jinja2():
    """Crea y configura el entorno Jinja2 para plantillas de nómina."""
    from jinja2 import Environment, FileSystemLoader, select_autoescape

    template_dir = Path(__file__).parent.parent / 'templates'
    env = Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(['html', 'xml']),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters['moneda'] = _filtro_moneda
    env.filters['pesos_letras'] = _filtro_pesos_letras
    env.filters['fecha'] = _filtro_fecha
    return env


def renderizar_html(
    liquidacion,
    numero_resolucion: str | None = None,
    fecha_resolucion: date | None = None,
) -> str:
    """Renderiza la plantilla HTML de la resolución."""
    if not liquidacion.desglose_calculo:
        raise ValueError(
            'Esta liquidación no tiene desglose de cálculo guardado. '
            'Solo las liquidaciones creadas en la versión actual soportan resolución.'
        )
    ctx = construir_contexto(liquidacion, numero_resolucion, fecha_resolucion)
    env = _crear_entorno_jinja2()
    tmpl = env.get_template('resoluciones/resolucion_prestaciones.html')
    return tmpl.render(**ctx)


def generar_pdf(
    liquidacion,
    numero_resolucion: str | None = None,
    fecha_resolucion: date | None = None,
) -> bytes:
    """Genera el PDF de la resolución de prestaciones y retorna los bytes."""
    html = renderizar_html(liquidacion, numero_resolucion, fecha_resolucion)

    try:
        from weasyprint import HTML as WP_HTML
        pdf_bytes = WP_HTML(string=html).write_pdf()
        return pdf_bytes
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            f'WeasyPrint no disponible: {exc}. '
            'Instale las dependencias nativas para generación de PDF.'
        ) from exc
