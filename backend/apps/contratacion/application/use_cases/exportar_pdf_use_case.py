"""
Use Case para exportar documentos contractuales a PDF
"""
import os
from typing import Optional
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

from ...infrastructure.models import DocumentoContractualModel
from ..services.pdf_generator_service import PDFGeneratorService


class ExportarPDFUseCase:
    """
    Use Case para exportar documentos contractuales a formato PDF

    Responsabilidades:
    - Validar que el documento existe y tiene contenido HTML
    - Generar PDF usando PDFGeneratorService
    - Guardar archivo PDF en storage
    - Actualizar modelo con ruta del archivo
    - Retornar bytes del PDF para descarga
    """

    def __init__(self):
        self.pdf_service = PDFGeneratorService()

    def execute(
        self,
        documento_id: int,
        empresa_id: int,
        watermark: Optional[str] = None,
        save_to_storage: bool = True
    ) -> bytes:
        """
        Exporta documento a PDF

        Args:
            documento_id: ID del documento a exportar
            empresa_id: ID de la empresa (validación multi-tenant)
            watermark: Texto de marca de agua (opcional)
            save_to_storage: Si True, guarda el PDF en storage

        Returns:
            bytes: Contenido del PDF generado

        Raises:
            ValidationError: Si el documento no existe o no tiene contenido HTML
        """
        # 1. Obtener documento
        documento = self._obtener_documento(documento_id, empresa_id)

        # 2. Validar que tenga contenido HTML
        if not documento.contenido_html:
            raise ValidationError(
                "El documento no tiene contenido HTML generado. "
                "Debe generar el documento primero."
            )

        # 3. Obtener CSS adicional según tipo de documento
        custom_css = self.pdf_service.get_css_for_document_type(
            documento.tipo_documento
        )

        # 4. Agregar metadatos al HTML
        html_with_metadata = self.pdf_service.add_metadata(
            html_content=documento.contenido_html,
            title=documento.nombre_documento,
            author=str(documento.creado_por) if documento.creado_por else "GESPRECON",
            subject=f"{documento.get_tipo_documento_display()} - {documento.numero_documento}",
            keywords=f"{documento.tipo_documento}, {documento.empresa.razon_social}"
        )

        # 5. Generar PDF
        try:
            pdf_bytes = self.pdf_service.generate_pdf_from_html(
                html_content=html_with_metadata,
                custom_css=custom_css,
                watermark=watermark
            )
        except Exception as e:
            raise ValidationError(f"Error al generar PDF: {str(e)}")

        # 6. Guardar en storage si se solicita
        if save_to_storage:
            file_path = self._guardar_pdf_en_storage(
                documento=documento,
                pdf_bytes=pdf_bytes
            )

            # Actualizar modelo con ruta del archivo
            documento.ruta_archivo = file_path
            documento.tamano_archivo = len(pdf_bytes)
            documento.hash_archivo = self._calculate_hash(pdf_bytes)
            documento.fecha_exportacion_pdf = timezone.now()
            documento.save(update_fields=[
                'ruta_archivo',
                'tamano_archivo',
                'hash_archivo',
                'fecha_exportacion_pdf'
            ])

        return pdf_bytes

    def _obtener_documento(
        self,
        documento_id: int,
        empresa_id: int
    ) -> DocumentoContractualModel:
        """
        Obtiene el documento con validación multi-tenant

        Args:
            documento_id: ID del documento
            empresa_id: ID de la empresa

        Returns:
            DocumentoContractualModel

        Raises:
            ValidationError: Si el documento no existe
        """
        try:
            documento = DocumentoContractualModel.objects.select_related(
                'empresa',
                'creado_por'
            ).get(
                id=documento_id,
                empresa_id=empresa_id
            )
            return documento
        except DocumentoContractualModel.DoesNotExist:
            raise ValidationError(
                f"Documento {documento_id} no encontrado o no pertenece a la empresa"
            )

    def _guardar_pdf_en_storage(
        self,
        documento: DocumentoContractualModel,
        pdf_bytes: bytes
    ) -> str:
        """
        Guarda el PDF en el sistema de archivos

        Args:
            documento: Modelo del documento
            pdf_bytes: Bytes del PDF

        Returns:
            str: Ruta relativa del archivo guardado
        """
        # Construir ruta: contratos/documentos/{YEAR}/{MONTH}/{numero_documento}.pdf
        fecha = timezone.now()
        year = fecha.strftime('%Y')
        month = fecha.strftime('%m')

        # Nombre de archivo seguro
        filename = self._safe_filename(f"{documento.numero_documento}.pdf")

        # Ruta relativa
        relative_path = os.path.join(
            'contratos',
            'documentos',
            year,
            month,
            filename
        )

        # Ruta absoluta
        media_root = getattr(settings, 'MEDIA_ROOT', 'media')
        absolute_path = os.path.join(media_root, relative_path)

        # Crear directorios si no existen
        os.makedirs(os.path.dirname(absolute_path), exist_ok=True)

        # Guardar archivo
        with open(absolute_path, 'wb') as f:
            f.write(pdf_bytes)

        return relative_path

    def _safe_filename(self, filename: str) -> str:
        """
        Crea nombre de archivo seguro (sin caracteres especiales)

        Args:
            filename: Nombre original

        Returns:
            str: Nombre seguro
        """
        import re
        # Remover caracteres no válidos
        filename = re.sub(r'[^\w\s\-\.]', '', filename)
        # Reemplazar espacios por guiones
        filename = re.sub(r'[\s]+', '-', filename)
        return filename

    def _calculate_hash(self, data: bytes) -> str:
        """
        Calcula hash SHA256 del contenido

        Args:
            data: Bytes del archivo

        Returns:
            str: Hash hexadecimal
        """
        import hashlib
        return hashlib.sha256(data).hexdigest()
