"""
Service para renderizar plantillas Jinja2
"""
import os
from pathlib import Path
from typing import Dict, Any
from jinja2 import Environment, FileSystemLoader, select_autoescape
from decimal import Decimal
from datetime import date, datetime


class TemplateRendererService:
    """
    Servicio para renderizar plantillas Jinja2 con contexto de documentos contractuales
    """

    def __init__(self):
        """Inicializa el entorno Jinja2"""
        # Directorio de plantillas
        template_dir = Path(__file__).parent.parent / 'templates'

        # Crear entorno Jinja2
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=select_autoescape(['html', 'xml']),
            trim_blocks=True,
            lstrip_blocks=True,
        )

        # Registrar filtros custom
        self._register_filters()

    def _register_filters(self):
        """Registra filtros personalizados para Jinja2"""

        def filtro_moneda(valor):
            """Formatea un valor como moneda"""
            if isinstance(valor, (int, float, Decimal)):
                return f"${valor:,.2f}"
            return valor

        def filtro_fecha(fecha, formato="%d/%m/%Y"):
            """Formatea una fecha"""
            if isinstance(fecha, (date, datetime)):
                return fecha.strftime(formato)
            return fecha

        def filtro_fecha_larga(fecha):
            """Formatea fecha en formato largo español"""
            if not isinstance(fecha, (date, datetime)):
                return fecha

            meses = {
                1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril',
                5: 'mayo', 6: 'junio', 7: 'julio', 8: 'agosto',
                9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre'
            }

            return f"{fecha.day} de {meses[fecha.month]} de {fecha.year}"

        def filtro_capitalize(texto):
            """Capitaliza solo la primera letra"""
            if not texto:
                return texto
            return texto[0].upper() + texto[1:]

        self.env.filters['moneda'] = filtro_moneda
        self.env.filters['fecha'] = filtro_fecha
        self.env.filters['fecha_larga'] = filtro_fecha_larga
        self.env.filters['capitalize_first'] = filtro_capitalize

    def render_template(self, template_name: str, context: Dict[str, Any]) -> str:
        """
        Renderiza una plantilla con el contexto proporcionado

        Args:
            template_name: Nombre del archivo de plantilla (ej: 'contratos/contrato_prestacion_servicios.html')
            context: Diccionario con los datos para la plantilla

        Returns:
            str: HTML renderizado

        Raises:
            FileNotFoundError: Si la plantilla no existe
            jinja2.TemplateError: Si hay error al renderizar
        """
        try:
            template = self.env.get_template(template_name)
            html = template.render(**context)
            return html

        except Exception as e:
            raise RuntimeError(f"Error al renderizar plantilla {template_name}: {str(e)}")

    def get_template_path(self, tipo_documento: str, tipo_contratacion: str = None) -> str:
        """
        Determina el path de la plantilla según el tipo de documento

        Args:
            tipo_documento: Tipo de documento (TipoDocumentoSIA)
            tipo_contratacion: Tipo de contratación (opcional, para contratos/estudios)

        Returns:
            str: Path relativo de la plantilla
        """
        # Mapeo de tipos de documento a plantillas
        template_map = {
            # Estudios Previos
            'ESTUDIO_PREVIO': self._get_estudio_previo_template(tipo_contratacion),

            # Contratos
            'CONTRATO_FIRMADO': self._get_contrato_template(tipo_contratacion),
            'MINUTA_CONTRATO': self._get_contrato_template(tipo_contratacion),

            # Actas
            'ACTA_INICIO': 'actas/acta_inicio.html',
            'ACTA_SUSPENSION': 'actas/acta_suspension.html',
            'ACTA_REINICIO': 'actas/acta_reinicio.html',
            'ACTA_LIQUIDACION': 'actas/acta_liquidacion.html',
            'ACTA_RECEPCION': 'actas/acta_recepcion.html',

            # Documentos administrativos
            'RESOLUCION_ADJUDICACION': 'administrativos/resolucion_adjudicacion.html',
            'ACTA_ADJUDICACION': 'administrativos/acta_adjudicacion.html',

            # Modificaciones
            'ADICION_CONTRATO': 'modificaciones/adicion_contrato.html',
            'PRORROGA_CONTRATO': 'modificaciones/prorroga_contrato.html',
        }

        return template_map.get(tipo_documento, 'base/documento_generico.html')

    def _get_estudio_previo_template(self, tipo_contratacion: str = None) -> str:
        """Retorna la plantilla de estudio previo según tipo de contratación"""
        if tipo_contratacion == 'OBRA_PUBLICA':
            return 'estudios_previos/estudio_previo_obra_publica.html'
        elif tipo_contratacion == 'CONSULTORIA':
            return 'estudios_previos/estudio_previo_consultoria.html'
        elif tipo_contratacion == 'SUMINISTRO':
            return 'estudios_previos/estudio_previo_suministro.html'
        else:
            # Prestación de servicios (default)
            return 'estudios_previos/estudio_previo_prestacion_servicios.html'

    def _get_contrato_template(self, tipo_contratacion: str = None) -> str:
        """Retorna la plantilla de contrato según tipo de contratación"""
        if tipo_contratacion == 'OBRA_PUBLICA':
            return 'contratos/contrato_obra_publica.html'
        elif tipo_contratacion == 'CONSULTORIA':
            return 'contratos/contrato_consultoria.html'
        elif tipo_contratacion == 'SUMINISTRO':
            return 'contratos/contrato_suministro.html'
        else:
            # Prestación de servicios (default)
            return 'contratos/contrato_prestacion_servicios.html'

    def list_available_templates(self) -> list:
        """Lista todas las plantillas disponibles"""
        templates = []
        template_dir = Path(__file__).parent.parent / 'templates'

        if template_dir.exists():
            for file_path in template_dir.rglob('*.html'):
                relative_path = file_path.relative_to(template_dir)
                templates.append(str(relative_path))

        return sorted(templates)
