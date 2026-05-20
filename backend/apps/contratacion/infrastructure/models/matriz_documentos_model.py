from django.db import models
from django.utils.translation import gettext_lazy as _

from ...domain.enums.modalidad_seleccion import ModalidadSeleccion
from ...domain.enums.procedimiento_causal import ProcedimientoCausal
from ...domain.enums.tipo_documento_sia import TipoDocumentoSIA
from ...domain.enums.etapa_proceso import EtapaProceso


class MatrizDocumentosRequeridosModel(models.Model):
    class Meta:
        db_table = 'contratacion_matriz_documentos'
        verbose_name = _('Matriz de Documentos Requeridos')
        verbose_name_plural = _('Matrices de Documentos Requeridos')
        unique_together = [['modalidad', 'procedimiento_causal', 'tipo_documento', 'etapa']]

    modalidad = models.CharField(
        _('Modalidad de Selección'),
        max_length=50,
        choices=ModalidadSeleccion.get_choices()
    )
    procedimiento_causal = models.CharField(
        _('Procedimiento o Causal'),
        max_length=50,
        choices=ProcedimientoCausal.get_choices(),
        blank=True,
        null=True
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
    obligatorio = models.BooleanField(
        _('Es Obligatorio'),
        default=True,
        help_text=_('True=Obligatorio, False=Opcional')
    )
    orden = models.IntegerField(
        _('Orden de Presentación'),
        default=0
    )
    nota = models.TextField(
        _('Nota aclaratoria'),
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.modalidad} | {self.tipo_documento} | {self.etapa}"
