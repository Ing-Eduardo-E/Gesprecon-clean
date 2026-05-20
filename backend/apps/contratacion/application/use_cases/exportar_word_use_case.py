"""
Use Case para exportar documentos contractuales a Word (DOCX)
"""
import os
from typing import Optional
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone

from ...infrastructure.models import DocumentoContractualModel
from ..services.word_generator_service import WordGeneratorService


class ExportarWordUseCase:
    """
    Use Case para exportar documentos contractuales a formato Word (DOCX)

    Responsabilidades:
    - Validar que el documento existe
    - Generar DOCX desde HTML o desde contexto
    - Guardar archivo en storage
    - Actualizar modelo con ruta del archivo
    - Retornar bytes del DOCX para descarga
    """

    def __init__(self):
        self.word_service = WordGeneratorService()

    def execute(
        self,
        documento_id: int,
        empresa_id: int,
        save_to_storage: bool = True,
        use_context: bool = False
    ) -> bytes:
        """
        Exporta documento a Word (DOCX)

        Args:
            documento_id: ID del documento a exportar
            empresa_id: ID de la empresa (validación multi-tenant)
            save_to_storage: Si True, guarda el DOCX en storage
            use_context: Si True, usa contenido_json en vez de HTML

        Returns:
            bytes: Contenido del DOCX generado

        Raises:
            ValidationError: Si el documento no existe o no tiene contenido
        """
        # 1. Obtener documento
        documento = self._obtener_documento(documento_id, empresa_id)

        # 2. Validar que tenga contenido
        if use_context:
            if not documento.contenido_json:
                raise ValidationError(
                    "El documento no tiene contenido JSON. "
                    "Use use_context=False para exportar desde HTML."
                )
        else:
            if not documento.contenido_html:
                raise ValidationError(
                    "El documento no tiene contenido HTML generado. "
                    "Debe generar el documento primero o use use_context=True."
                )

        # 3. Generar DOCX
        try:
            if use_context:
                # Generar desde contexto estructurado
                docx_bytes = self.word_service.generate_word_from_context(
                    context=documento.contenido_json,
                    tipo_documento=documento.tipo_documento
                )
            else:
                # Generar desde HTML
                docx_bytes = self.word_service.generate_word_from_html(
                    html_content=documento.contenido_html,
                    document_title=documento.nombre_documento
                )
        except Exception as e:
            raise ValidationError(f"Error al generar Word: {str(e)}")

        # 4. Guardar en storage si se solicita
        if save_to_storage:
            file_path = self._guardar_word_en_storage(
                documento=documento,
                docx_bytes=docx_bytes
            )

            # Actualizar modelo
            documento.ruta_archivo_word = file_path
            documento.tamano_archivo_word = len(docx_bytes)
            documento.fecha_exportacion_word = timezone.now()
            documento.save(update_fields=[
                'ruta_archivo_word',
                'tamano_archivo_word',
                'fecha_exportacion_word'
            ])

        return docx_bytes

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

    def _guardar_word_en_storage(
        self,
        documento: DocumentoContractualModel,
        docx_bytes: bytes
    ) -> str:
        """
        Guarda el DOCX en el sistema de archivos

        Args:
            documento: Modelo del documento
            docx_bytes: Bytes del DOCX

        Returns:
            str: Ruta relativa del archivo guardado
        """
        # Construir ruta: contratos/documentos/{YEAR}/{MONTH}/{numero_documento}.docx
        fecha = timezone.now()
        year = fecha.strftime('%Y')
        month = fecha.strftime('%m')

        # Nombre de archivo seguro
        filename = self._safe_filename(f"{documento.numero_documento}.docx")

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
            f.write(docx_bytes)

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
