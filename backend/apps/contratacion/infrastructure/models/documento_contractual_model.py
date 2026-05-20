"""
Modelo ORM para Documento Contractual
Modelo crítico para el sistema de generación de documentos
"""
from django.db import models
from django.core.validators import MinValueValidator

from apps.comun.models import Empresa
from apps.autenticacion.models import Usuario

from ...domain.enums.tipo_documento_sia import TipoDocumentoSIA
from ...domain.enums.estado_documento import EstadoDocumento
from .proceso_contratacion_model import ProcesoContratacionModel
from .contrato_model import ContratoModel, GarantiaModel
from .estudio_previo_model import EstudioPrevioModel


class DocumentoContractualModel(models.Model):
    """
    Modelo ORM para documentos contractuales con sistema de generación automática
    Soporta versionamiento, aprobación y publicación en SEC
    """

    class Meta:
        db_table = 'contratacion_documento_contractual'
        verbose_name = 'Documento Contractual'
        verbose_name_plural = 'Documentos Contractuales'
        ordering = ['-fecha_creacion']
        unique_together = [['empresa', 'numero_documento']]
        indexes = [
            models.Index(fields=['empresa', 'numero_documento']),
            models.Index(fields=['empresa', 'tipo_documento', 'estado']),
            models.Index(fields=['proceso_contratacion']),
            models.Index(fields=['contrato']),
            models.Index(fields=['estudio_previo']),
            models.Index(fields=['tipo_documento']),
            models.Index(fields=['estado']),
            models.Index(fields=['es_version_actual']),
            models.Index(fields=['publicado_sec']),
        ]

    # IDENTIFICACIÓN
    numero_documento = models.CharField(
        max_length=100,
        help_text="Número único del documento"
    )
    nombre_documento = models.CharField(
        max_length=255,
        help_text="Nombre descriptivo del documento"
    )
    tipo_documento = models.CharField(
        max_length=100,
        choices=TipoDocumentoSIA.get_choices(),
        help_text="Tipo de documento según SIA OBSERVA"
    )

    # ASOCIACIONES (al menos una debe estar presente)
    proceso_contratacion = models.ForeignKey(
        ProcesoContratacionModel,
        on_delete=models.CASCADE,
        related_name='documentos',
        null=True,
        blank=True
    )
    estudio_previo = models.ForeignKey(
        EstudioPrevioModel,
        on_delete=models.CASCADE,
        related_name='documentos',
        null=True,
        blank=True
    )
    contrato = models.ForeignKey(
        ContratoModel,
        on_delete=models.CASCADE,
        related_name='documentos',
        null=True,
        blank=True
    )
    garantia = models.ForeignKey(
        GarantiaModel,
        on_delete=models.CASCADE,
        related_name='documentos',
        null=True,
        blank=True
    )

    # ARCHIVO Y CONTENIDO
    ruta_archivo = models.FileField(
        upload_to='contratos/documentos/%Y/%m/',
        max_length=500,
        null=True,
        blank=True,
        help_text="Archivo PDF o Word generado"
    )
    hash_archivo = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        help_text="Hash SHA-256 del archivo para integridad"
    )
    tamano_archivo = models.IntegerField(
        null=True,
        blank=True,
        help_text="Tamaño del archivo en bytes"
    )

    # GENERACIÓN DE DOCUMENTOS (CRÍTICO)
    contenido_json = models.JSONField(
        default=dict,
        help_text="Variables del template usadas para generar el documento"
    )
    plantilla_usada = models.CharField(
        max_length=255,
        blank=True,
        help_text="Nombre de la plantilla Jinja2 utilizada"
    )

    # VERSIONAMIENTO
    version = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text="Versión del documento"
    )
    documento_original = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='versiones',
        help_text="Documento original del cual esta es una versión"
    )
    es_version_actual = models.BooleanField(
        default=True,
        help_text="Indica si es la versión vigente"
    )

    # ESTADO Y APROBACIÓN
    estado = models.CharField(
        max_length=50,
        choices=EstadoDocumento.get_choices(),
        default=EstadoDocumento.BORRADOR
    )
    aprobado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documentos_aprobados'
    )
    fecha_aprobacion = models.DateTimeField(null=True, blank=True)

    # PUBLICACIÓN SEC (Sistema Electrónico de Contratación)
    publicado_sec = models.BooleanField(
        default=False,
        help_text="Indica si fue publicado en SEC Colombia Compra Eficiente"
    )
    numero_publicacion_sec = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="Número de publicación en SEC"
    )
    url_publicacion_sec = models.URLField(
        max_length=500,
        null=True,
        blank=True,
        help_text="URL de la publicación en SEC"
    )
    fecha_publicacion_sec = models.DateTimeField(
        null=True,
        blank=True
    )

    # MULTI-TENANT
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.PROTECT,
        related_name='documentos_contractuales'
    )

    # METADATOS
    creado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        related_name='documentos_creados'
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    observaciones = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.numero_documento} - {self.get_tipo_documento_display()}"

    def clean(self):
        """Validación: al menos una asociación debe estar presente"""
        from django.core.exceptions import ValidationError
        if not any([self.proceso_contratacion, self.estudio_previo, self.contrato, self.garantia]):
            raise ValidationError(
                "El documento debe estar asociado al menos a un proceso, estudio previo, contrato o garantía"
            )
