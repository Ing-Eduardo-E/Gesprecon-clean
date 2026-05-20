"""
Servicio para generación de documentos Word (DOCX) usando python-docx
"""
import os
import re
from typing import Dict, Any, Optional, List
from io import BytesIO
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from html.parser import HTMLParser


class HTMLToDocxParser(HTMLParser):
    """Parser para convertir HTML simple a elementos de DOCX"""

    def __init__(self, document):
        super().__init__()
        self.document = document
        self.current_paragraph = None
        self.current_run = None
        self.in_bold = False
        self.in_italic = False
        self.in_table = False
        self.current_table = None
        self.current_row = None
        self.list_items = []
        self.in_list = False

    def handle_starttag(self, tag, attrs):
        """Maneja tags de apertura HTML"""
        if tag == 'p':
            self.current_paragraph = self.document.add_paragraph()
        elif tag == 'h1':
            self.current_paragraph = self.document.add_heading(level=1)
        elif tag == 'h2':
            self.current_paragraph = self.document.add_heading(level=2)
        elif tag == 'h3':
            self.current_paragraph = self.document.add_heading(level=3)
        elif tag == 'strong' or tag == 'b':
            self.in_bold = True
        elif tag == 'em' or tag == 'i':
            self.in_italic = True
        elif tag == 'table':
            self.in_table = True
        elif tag == 'ul' or tag == 'ol':
            self.in_list = True
        elif tag == 'li':
            self.current_paragraph = self.document.add_paragraph(style='List Bullet')

    def handle_endtag(self, tag):
        """Maneja tags de cierre HTML"""
        if tag == 'strong' or tag == 'b':
            self.in_bold = False
        elif tag == 'em' or tag == 'i':
            self.in_italic = False
        elif tag == 'table':
            self.in_table = False
        elif tag == 'ul' or tag == 'ol':
            self.in_list = False

    def handle_data(self, data):
        """Maneja el contenido de texto"""
        data = data.strip()
        if not data:
            return

        if self.current_paragraph is not None:
            run = self.current_paragraph.add_run(data)
            if self.in_bold:
                run.bold = True
            if self.in_italic:
                run.italic = True


class WordGeneratorService:
    """
    Servicio para generar documentos Word (DOCX) desde HTML o contexto

    Responsabilidades:
    - Convertir HTML a formato DOCX
    - Aplicar estilos corporativos de Word
    - Generar tablas con formato
    - Agregar encabezados y pies de página
    - Exportar a bytes o archivo
    """

    def __init__(self):
        """Inicializa el servicio"""
        self.default_font = 'Times New Roman'
        self.default_font_size = Pt(12)

    def generate_word_from_html(
        self,
        html_content: str,
        document_title: Optional[str] = None
    ) -> bytes:
        """
        Genera documento Word desde HTML

        Args:
            html_content: Contenido HTML a convertir
            document_title: Título del documento (opcional)

        Returns:
            bytes: Contenido del documento Word generado
        """
        # Crear documento
        doc = Document()

        # Configurar estilos del documento
        self._configure_document_styles(doc)

        # Agregar título si se proporciona
        if document_title:
            title = doc.add_heading(document_title, level=0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Parsear HTML y convertir a DOCX
        parser = HTMLToDocxParser(doc)
        parser.feed(html_content)

        # Guardar en BytesIO
        docx_bytes = BytesIO()
        doc.save(docx_bytes)
        docx_bytes.seek(0)

        return docx_bytes.getvalue()

    def generate_word_from_context(
        self,
        context: Dict[str, Any],
        tipo_documento: str
    ) -> bytes:
        """
        Genera documento Word desde contexto estructurado

        Args:
            context: Diccionario con datos del documento
            tipo_documento: Tipo de documento (TipoDocumentoSIA)

        Returns:
            bytes: Contenido del documento Word
        """
        # Crear documento
        doc = Document()

        # Configurar estilos
        self._configure_document_styles(doc)

        # Generar contenido según tipo de documento
        if tipo_documento == 'CONTRATO_FIRMADO':
            self._generate_contrato_docx(doc, context)
        elif tipo_documento == 'ESTUDIO_PREVIO':
            self._generate_estudio_previo_docx(doc, context)
        elif tipo_documento == 'ACTA_INICIO':
            self._generate_acta_inicio_docx(doc, context)
        else:
            # Documento genérico
            self._generate_generic_docx(doc, context)

        # Guardar en BytesIO
        docx_bytes = BytesIO()
        doc.save(docx_bytes)
        docx_bytes.seek(0)

        return docx_bytes.getvalue()

    def generate_word_to_file(
        self,
        html_content: str,
        output_path: str,
        document_title: Optional[str] = None
    ) -> str:
        """
        Genera documento Word y guarda en archivo

        Args:
            html_content: Contenido HTML
            output_path: Ruta donde guardar el DOCX
            document_title: Título del documento

        Returns:
            str: Ruta del archivo generado
        """
        # Generar DOCX
        docx_bytes = self.generate_word_from_html(html_content, document_title)

        # Crear directorio si no existe
        output_dir = os.path.dirname(output_path)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        # Guardar archivo
        with open(output_path, 'wb') as f:
            f.write(docx_bytes)

        return output_path

    def _configure_document_styles(self, doc: Document):
        """
        Configura estilos corporativos del documento

        Args:
            doc: Documento de python-docx
        """
        # Estilo Normal
        style = doc.styles['Normal']
        font = style.font
        font.name = self.default_font
        font.size = self.default_font_size

        # Estilo Heading 1
        style = doc.styles['Heading 1']
        font = style.font
        font.name = self.default_font
        font.size = Pt(14)
        font.bold = True

        # Estilo Heading 2
        style = doc.styles['Heading 2']
        font = style.font
        font.name = self.default_font
        font.size = Pt(13)
        font.bold = True

    def _generate_contrato_docx(self, doc: Document, context: Dict[str, Any]):
        """Genera documento de contrato en DOCX"""
        # Encabezado
        empresa = context.get('empresa', {})
        doc.add_heading(empresa.get('razon_social', ''), level=0).alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.add_heading('CONTRATO DE PRESTACIÓN DE SERVICIOS', level=1).alignment = WD_ALIGN_PARAGRAPH.CENTER

        contrato = context.get('contrato', {})
        doc.add_heading(f"No. {contrato.get('numero', '')}", level=2).alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Partes
        doc.add_heading('PARTES CONTRATANTES', level=2)
        # ... contenido del contrato

        # Cláusulas
        doc.add_heading('CLÁUSULA PRIMERA - OBJETO', level=2)
        p = doc.add_paragraph(contrato.get('objeto', ''))
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    def _generate_estudio_previo_docx(self, doc: Document, context: Dict[str, Any]):
        """Genera estudio previo en DOCX"""
        # Similar a contrato pero con estructura de estudio previo
        pass

    def _generate_acta_inicio_docx(self, doc: Document, context: Dict[str, Any]):
        """Genera acta de inicio en DOCX"""
        # Similar a contrato pero con estructura de acta
        pass

    def _generate_generic_docx(self, doc: Document, context: Dict[str, Any]):
        """Genera documento genérico en DOCX"""
        doc.add_heading('DOCUMENTO CONTRACTUAL', level=1)
        doc.add_paragraph('Contenido generado desde contexto.')

    def add_table_from_data(
        self,
        doc: Document,
        headers: List[str],
        rows: List[List[str]],
        title: Optional[str] = None
    ):
        """
        Agrega tabla al documento

        Args:
            doc: Documento de python-docx
            headers: Lista de encabezados
            rows: Lista de filas (cada fila es lista de celdas)
            title: Título de la tabla (opcional)
        """
        if title:
            doc.add_heading(title, level=3)

        # Crear tabla
        table = doc.add_table(rows=1 + len(rows), cols=len(headers))
        table.style = 'Light Grid Accent 1'

        # Agregar encabezados
        header_cells = table.rows[0].cells
        for i, header in enumerate(headers):
            header_cells[i].text = header
            # Formato bold para encabezados
            for paragraph in header_cells[i].paragraphs:
                for run in paragraph.runs:
                    run.bold = True

        # Agregar filas
        for row_idx, row_data in enumerate(rows, start=1):
            row_cells = table.rows[row_idx].cells
            for col_idx, cell_data in enumerate(row_data):
                row_cells[col_idx].text = str(cell_data)

    def add_signature_block(
        self,
        doc: Document,
        nombre: str,
        cargo: str,
        rol: str
    ):
        """
        Agrega bloque de firma al documento

        Args:
            doc: Documento
            nombre: Nombre del firmante
            cargo: Cargo del firmante
            rol: Rol (Contratante, Contratista, Supervisor)
        """
        # Espacio para firma
        doc.add_paragraph()
        doc.add_paragraph()
        doc.add_paragraph('_' * 50)

        # Nombre y cargo
        p = doc.add_paragraph()
        run = p.add_run(nombre.upper())
        run.bold = True
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        p = doc.add_paragraph(cargo)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        p = doc.add_paragraph(rol)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
