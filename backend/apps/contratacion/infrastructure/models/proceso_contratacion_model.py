"""
Modelo Django para ProcesoContratacion

Según SIA OBSERVA (Contraloría General de la República de Colombia):
- El proceso de contratación se INICIA con un CDP certificado (etapa pre-contractual)
- Los estudios previos, invitaciones y evaluaciones se realizan CON el CDP
- El RP se expide después de la adjudicación para perfeccionar el contrato
"""
from django.db import models
from django.core.validators import MinValueValidator
from django.utils.translation import gettext_lazy as _

from apps.comun.models import Empresa
from apps.autenticacion.models import Usuario
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal
from ...domain.enums.tipo_contratacion import TipoContratacion
from ...domain.enums.modalidad_seleccion import ModalidadSeleccion
from ...domain.enums.estado_proceso import EstadoProceso
from ...domain.enums.etapa_proceso import EtapaProceso
from ...domain.enums.procedimiento_causal import ProcedimientoCausal


class ProcesoContratacionModel(models.Model):
    """
    Modelo ORM que representa un proceso de contratación
    
    Flujo según SIA OBSERVA:
    1. CDP Certificado → Se crea el Proceso de Contratación (etapa pre-contractual)
    2. Estudios Previos, Invitación, Evaluación, Adjudicación
    3. RP Expedido → Se perfecciona el Contrato (etapa contractual)
    """

    class Meta:
        db_table = 'contratacion_proceso_contratacion'
        verbose_name = _('Proceso de Contratación')
        verbose_name_plural = _('Procesos de Contratación')
        ordering = ['-fecha_creacion']
        indexes = [
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['numero_proceso']),
            models.Index(fields=['fecha_creacion']),
            # Nota: El índice para CDP se maneja automáticamente por el ForeignKey
        ]

    # Identificación
    numero_proceso = models.CharField(_('Número de Proceso'), max_length=50, unique=True)
    objeto_contrato = models.TextField(_('Objeto del Contrato'))
    descripcion = models.TextField(_('Descripción'), blank=True, null=True)
    
    # === RELACIÓN PRESUPUESTAL - CDP (Etapa Pre-Contractual) ===
    cdp = models.ForeignKey(
        CertificadoDisponibilidadPresupuestal,
        on_delete=models.PROTECT,
        verbose_name=_('CDP Asociado'),
        related_name='procesos_contratacion',
        help_text=_('CDP certificado que respalda este proceso de contratación (etapa pre-contractual)'),
        # Temporalmente nullable para migración - hacer NOT NULL cuando se complete
        null=True,
        blank=True,
    )

    # Información básica
    tipo_contratacion = models.CharField(
        _('Tipo de Contratación'),
        max_length=50,
        choices=TipoContratacion.get_choices(),
        default=TipoContratacion.PRESTACION_SERVICIOS
    )
    modalidad_seleccion = models.CharField(
        _('Modalidad de Selección'),
        max_length=50,
        choices=ModalidadSeleccion.get_choices(),
        default=ModalidadSeleccion.LICITACION_PUBLICA
    )
    procedimiento_causal = models.CharField(
        _('Procedimiento o Causal'),
        max_length=50,
        choices=ProcedimientoCausal.get_choices(),
        blank=True,
        null=True
    )
    estado = models.CharField(
        _('Estado'),
        max_length=50,
        choices=EstadoProceso.get_choices(),
        default=EstadoProceso.BORRADOR
    )
    etapa_actual = models.CharField(
        _('Etapa Actual'),
        max_length=50,
        choices=EtapaProceso.get_choices(),
        default=EtapaProceso.PRECONTRACTUAL
    )

    # Fechas
    fecha_creacion = models.DateTimeField(_('Fecha de Creación'), auto_now_add=True)
    fecha_publicacion = models.DateTimeField(_('Fecha de Publicación'), blank=True, null=True)
    fecha_adjudicacion = models.DateTimeField(_('Fecha de Adjudicación'), blank=True, null=True)

    # Valores
    valor_presupuesto = models.DecimalField(
        _('Valor del Presupuesto'),
        max_digits=20,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)]
    )

    # Empresa (Multi-tenant)
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.PROTECT,
        verbose_name=_('Empresa'),
        related_name='procesos_contratacion'
    )

    # SEC (Sistema Electrónico de Contratación)
    publicado_sec = models.BooleanField(_('Publicado en SEC'), default=False)
    numero_publicacion_sec = models.CharField(_('Número de Publicación SEC'), max_length=50, blank=True, null=True)
    enlace_secop = models.URLField(_('Enlace de Publicación SECOP'), max_length=2000, blank=True, null=True)
    fecha_publicacion_secop = models.DateTimeField(_('Fecha de Publicación SECOP'), blank=True, null=True)
    plan_adquisiciones_referencia = models.CharField(_('Referencia Plan Adquisiciones'), max_length=100, blank=True, null=True)

    # Metadatos
    creado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='procesos_contratacion_creados'
    )
    actualizado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='procesos_contratacion_actualizados'
    )
    fecha_actualizacion = models.DateTimeField(_('Fecha de Actualización'), auto_now=True)

    def __str__(self):
        return f"{self.numero_proceso} - {self.objeto_contrato[:50]}"
