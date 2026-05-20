"""
Servicio para generación de documentos PDF usando WeasyPrint
"""
import os
from pathlib import Path
from typing import Optional
from io import BytesIO
from django.conf import settings

# Importación lazy de WeasyPrint para evitar errores en desarrollo
# si las dependencias nativas (GTK, Pango) no están instaladas
_weasyprint_available = None
_HTML = None
_CSS = None
_FontConfiguration = None


def _check_weasyprint():
    """Verifica si WeasyPrint está disponible y carga los módulos"""
    global _weasyprint_available, _HTML, _CSS, _FontConfiguration

    if _weasyprint_available is None:
        try:
            from weasyprint import HTML, CSS
            from weasyprint.text.fonts import FontConfiguration
            _HTML = HTML
            _CSS = CSS
            _FontConfiguration = FontConfiguration
            _weasyprint_available = True
        except (ImportError, OSError) as e:
            _weasyprint_available = False
            # Log warning pero no fallar
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(
                f"WeasyPrint no disponible: {str(e)}. "
                "La exportación a PDF estará deshabilitada. "
                "Para producción, instale GTK+ y dependencias: "
                "https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#windows"
            )

    return _weasyprint_available


class PDFGeneratorService:
    """
    Servicio para convertir HTML a PDF usando WeasyPrint

    Responsabilidades:
    - Convertir contenido HTML a PDF
    - Aplicar estilos CSS corporativos
    - Generar encabezados y pies de página
    - Agregar foliación automática
    - Soportar marca de agua opcional
    """

    def __init__(self):
        """Inicializa configuración de fuentes y estilos"""
        if not _check_weasyprint():
            raise RuntimeError(
                "WeasyPrint no está disponible. "
                "Instale las dependencias nativas de GTK+ para Windows. "
                "Ver: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#windows"
            )
        self.font_config = _FontConfiguration()

        # CSS adicional para PDFs (mejora de impresión)
        self.pdf_css = """
        @page {
            size: letter;
            margin: 2.5cm 3cm 2.5cm 3cm;

            @top-center {
                content: counter(page);
                font-family: 'Times New Roman', Times, serif;
                font-size: 9pt;
                color: #666;
            }
        }

        body {
            font-family: 'Times New Roman', Times, serif;
            font-size: 12pt;
            line-height: 1.5;
            color: #000;
        }

        /* Mejoras para impresión */
        .page-break {
            page-break-after: always;
        }

        .no-break {
            page-break-inside: avoid;
        }

        table {
            page-break-inside: auto;
        }

        tr {
            page-break-inside: avoid;
            page-break-after: auto;
        }

        h1, h2, h3, h4 {
            page-break-after: avoid;
        }

        /* Ocultar elementos no imprimibles */
        .no-print {
            display: none;
        }
        """

    def generate_pdf_from_html(
        self,
        html_content: str,
        base_url: Optional[str] = None,
        custom_css: Optional[str] = None,
        watermark: Optional[str] = None
    ) -> bytes:
        """
        Genera PDF desde contenido HTML

        Args:
            html_content: Contenido HTML a convertir
            base_url: URL base para resolver recursos relativos (imágenes, CSS)
            custom_css: CSS adicional a aplicar
            watermark: Texto de marca de agua (opcional)

        Returns:
            bytes: Contenido del PDF generado

        Raises:
            Exception: Si hay error en la generación del PDF
        """
        try:
            # Agregar marca de agua al HTML si se especifica
            if watermark:
                html_content = self._add_watermark(html_content, watermark)

            # Crear objeto HTML de WeasyPrint
            html_doc = _HTML(string=html_content, base_url=base_url)

            # Construir CSS completo
            css_list = [_CSS(string=self.pdf_css, font_config=self.font_config)]

            if custom_css:
                css_list.append(_CSS(string=custom_css, font_config=self.font_config))

            # Generar PDF en memoria
            pdf_bytes = html_doc.write_pdf(
                stylesheets=css_list,
                font_config=self.font_config
            )

            return pdf_bytes

        except Exception as e:
            raise Exception(f"Error al generar PDF: {str(e)}")

    def generate_pdf_to_file(
        self,
        html_content: str,
        output_path: str,
        base_url: Optional[str] = None,
        custom_css: Optional[str] = None,
        watermark: Optional[str] = None
    ) -> str:
        """
        Genera PDF y guarda en archivo

        Args:
            html_content: Contenido HTML a convertir
            output_path: Ruta donde guardar el PDF
            base_url: URL base para resolver recursos
            custom_css: CSS adicional
            watermark: Marca de agua opcional

        Returns:
            str: Ruta del archivo generado

        Raises:
            Exception: Si hay error en la generación
        """
        try:
            # Generar PDF en memoria
            pdf_bytes = self.generate_pdf_from_html(
                html_content=html_content,
                base_url=base_url,
                custom_css=custom_css,
                watermark=watermark
            )

            # Crear directorio si no existe
            output_dir = os.path.dirname(output_path)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)

            # Guardar archivo
            with open(output_path, 'wb') as f:
                f.write(pdf_bytes)

            return output_path

        except Exception as e:
            raise Exception(f"Error al guardar PDF: {str(e)}")

    def _add_watermark(self, html_content: str, watermark_text: str) -> str:
        """
        Agrega marca de agua al HTML

        Args:
            html_content: HTML original
            watermark_text: Texto de la marca de agua

        Returns:
            str: HTML con marca de agua
        """
        watermark_css = f"""
        <style>
            .watermark {{
                position: fixed;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%) rotate(-45deg);
                font-size: 80pt;
                font-weight: bold;
                color: rgba(0, 0, 0, 0.05);
                z-index: -1;
                user-select: none;
                pointer-events: none;
            }}
        </style>
        <div class="watermark">{watermark_text}</div>
        """

        # Insertar marca de agua después del <body>
        if '<body>' in html_content:
            html_content = html_content.replace('<body>', f'<body>{watermark_css}', 1)
        elif '<body ' in html_content:
            # Buscar el cierre del tag body
            body_end = html_content.find('>', html_content.find('<body '))
            if body_end != -1:
                html_content = html_content[:body_end + 1] + watermark_css + html_content[body_end + 1:]

        return html_content

    def add_metadata(
        self,
        html_content: str,
        title: str,
        author: str,
        subject: str,
        keywords: Optional[str] = None
    ) -> str:
        """
        Agrega metadatos al HTML para el PDF

        Args:
            html_content: HTML original
            title: Título del documento
            author: Autor del documento
            subject: Asunto/tema del documento
            keywords: Palabras clave (opcional)

        Returns:
            str: HTML con metadatos
        """
        metadata = f"""
        <meta name="author" content="{author}">
        <meta name="subject" content="{subject}">
        <meta name="description" content="{subject}">
        """

        if keywords:
            metadata += f'<meta name="keywords" content="{keywords}">'

        # Actualizar título si existe
        if '<title>' in html_content:
            html_content = html_content.replace(
                '<title>',
                f'<title>{title} - ',
                1
            )
        else:
            # Agregar título antes de </head>
            html_content = html_content.replace(
                '</head>',
                f'<title>{title}</title>\n</head>',
                1
            )

        # Insertar metadatos antes de </head>
        html_content = html_content.replace(
            '</head>',
            f'{metadata}\n</head>',
            1
        )

        return html_content

    def get_css_for_document_type(self, tipo_documento: str) -> str:
        """
        Retorna CSS específico según el tipo de documento

        Args:
            tipo_documento: Tipo de documento (TipoDocumentoSIA)

        Returns:
            str: CSS adicional para el tipo de documento
        """
        # CSS específicos por tipo de documento
        css_map = {
            'CONTRATO_FIRMADO': """
                .clausula {
                    margin: 20px 0;
                }
                .clausula-titulo {
                    font-weight: bold;
                    text-transform: uppercase;
                    margin-bottom: 10px;
                }
            """,
            'ESTUDIO_PREVIO': """
                table {
                    font-size: 11pt;
                }
                .info-block {
                    background-color: #f5f5f5;
                    padding: 15px;
                    margin: 15px 0;
                }
            """,
            'ACTA_INICIO': """
                .info-block {
                    border: 2px solid #333;
                    padding: 15px;
                }
                .firma-bloque {
                    margin-top: 80px;
                }
            """
        }

        return css_map.get(tipo_documento, "")

    def estimate_pdf_size(self, html_content: str) -> int:
        """
        Estima el tamaño aproximado del PDF en bytes

        Args:
            html_content: Contenido HTML

        Returns:
            int: Tamaño estimado en bytes
        """
        # Estimación simple: ~1KB por cada 100 caracteres de HTML
        # Esto es una aproximación muy básica
        html_size = len(html_content)
        estimated_pdf_size = html_size * 10  # Factor de conversión aproximado

        return estimated_pdf_size
