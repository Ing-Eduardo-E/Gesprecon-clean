from django.db import models
from django.utils.translation import gettext_lazy as _

from .proceso_contratacion_model import ProcesoContratacionModel
from .documento_contractual_model import DocumentoContractualModel
from ...domain.enums.tipo_documento_sia import TipoDocumentoSIA
from ...domain.enums.etapa_proceso import EtapaProceso


class ChecklistProcesoContratacionModel(models.Model):
    class Meta:
        db_table = 'contratacion_checklist'
        verbose_name = _('Checklist de Proceso de Contratación')
        verbose_name_plural = _('Checklists de Procesos de Contratación')

    proceso = models.ForeignKey(
        ProcesoContratacionModel,
        on_delete=models.CASCADE,
        related_name='checklist_documentos'
    )
    tipo_documento = models.CharField(
        _('Tipo de Documento SIA'),
        max_length=50,
        choices=TipoDocumentoSIA.get_choices()
    )
    etapa = models.CharField(
        _('Etapa del Proceso'),
        max_length=50,
        choices=EtapaProceso.get_choices()
    )
    obligatorio = models.BooleanField(_('Es Obligatorio'), default=True)
    
    ESTADO_CHOICES = [
        ('PENDIENTE', 'Pendiente'),
        ('CARGADO', 'Cargado'),
        ('APROBADO', 'Aprobado'),
        ('NO_APLICA', 'No Aplica')
    ]
    estado = models.CharField(
        _('Estado'),
        max_length=20,
        choices=ESTADO_CHOICES,
        default='PENDIENTE'
    )
    
    documento = models.ForeignKey(
        DocumentoContractualModel,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='elemento_checklist'
    )
    
    fecha_cargue = models.DateTimeField(_('Fecha de Cargue'), null=True, blank=True)
    fecha_limite = models.DateTimeField(_('Fecha Límite'), null=True, blank=True)
    observaciones = models.TextField(_('Observaciones'), blank=True, null=True)

    def __str__(self):
        return f"{self.proceso.numero_proceso} - {self.tipo_documento} [{self.estado}]"
