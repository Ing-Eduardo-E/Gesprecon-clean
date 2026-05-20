"""
Modelo Django: Documento generado en el proceso de viáticos.
"""
from django.db import models

from ...domain.enums.tipo_destino import TipoDocumentoViatico, EstadoDocumentoViatico


class DocumentoViatico(models.Model):
    """Documento generado en el proceso de viáticos."""
    comision = models.ForeignKey(
        'viaticos.ComisionServicio',
        on_delete=models.CASCADE,
        related_name='documentos',
    )
    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='documentos_viaticos',
    )
    tipo_documento = models.CharField(
        max_length=50,
        choices=TipoDocumentoViatico.CHOICES,
    )
    numero_documento = models.CharField(max_length=100)
    contenido_json = models.JSONField(default=dict)
    plantilla_usada = models.CharField(max_length=255)
    ruta_archivo = models.FileField(
        upload_to='viaticos/documentos/%Y/%m/',
        blank=True,
    )
    hash_archivo = models.CharField(max_length=64, blank=True)
    estado = models.CharField(
        max_length=20,
        choices=EstadoDocumentoViatico.CHOICES,
        default=EstadoDocumentoViatico.BORRADOR,
    )
    version = models.PositiveIntegerField(default=1)
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.PROTECT,
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'viaticos_documento'
        ordering = ['-fecha_creacion']
        verbose_name = 'Documento de viáticos'
        verbose_name_plural = 'Documentos de viáticos'

    def __str__(self):
        return f"{self.get_tipo_documento_display()} - {self.numero_documento}"
