"""
Puntos de integración para generación futura de Comprobantes de Egreso.
TODO: Integrar con módulo contable cuando esté disponible (Q3 2026)
"""

from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils import timezone


class PuntoIntegracionContable(models.Model):
    """Registra documentos de nómina que generarán CE en el futuro."""

    class TipoDocumento(models.TextChoices):
        RP_MENSUAL = 'RP_MENSUAL', 'RP Mensual'
        OP_MENSUAL = 'OP_MENSUAL', 'OP Mensual'
        PP_INDIVIDUAL = 'PP_INDIVIDUAL', 'PP Individual'

    class Estado(models.TextChoices):
        PENDIENTE = 'PENDIENTE', 'Pendiente'
        GENERADO = 'GENERADO', 'CE Generado'
        ERROR = 'ERROR', 'Error'

    empresa = models.ForeignKey('comun.Empresa', on_delete=models.PROTECT)
    tipo_documento = models.CharField(max_length=20, choices=TipoDocumento.choices)

    # Referencia genérica al documento
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    documento_origen = GenericForeignKey('content_type', 'object_id')

    estado = models.CharField(max_length=15, choices=Estado.choices, default=Estado.PENDIENTE)

    # Futuro: FK a ComprobanteEgreso
    ce_generado = models.BooleanField(default=False)
    ce_id = models.PositiveIntegerField(null=True, blank=True)
    fecha_generacion = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)

    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nomina_punto_integracion_contable'
        indexes = [
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['tipo_documento']),
        ]

    def marcar_generado(self, ce_id: int):
        self.ce_generado = True
        self.ce_id = ce_id
        self.estado = self.Estado.GENERADO
        self.fecha_generacion = timezone.now()
        self.save()

    def marcar_error(self, mensaje: str):
        self.estado = self.Estado.ERROR
        self.error_message = mensaje
        self.save()