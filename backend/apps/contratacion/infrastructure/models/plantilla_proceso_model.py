"""
Modelo ORM para Plantilla de Proceso de Contratación

Permite a las entidades guardar plantillas reutilizables para contratos
recurrentes (ej: contador trimestral, servicio de aseo mensual, etc.)
"""
from django.db import models

from apps.comun.models import Empresa
from apps.autenticacion.models import Usuario

from ...domain.enums.tipo_contratacion import TipoContratacion
from ...domain.enums.modalidad_seleccion import ModalidadSeleccion


class PlantillaProcesoModel(models.Model):
    """
    Plantilla reutilizable para procesos de contratación.

    Permite a los usuarios de una entidad guardar los datos de procesos
    recurrentes (objeto, justificación, obligaciones, plazo, forma de pago)
    para pre-llenar el asistente precontractual en contratos futuros.

    Seguridad: multi-tenant estricto por empresa.
    """

    class Meta:
        db_table = 'contratacion_plantilla_proceso'
        verbose_name = 'Plantilla de Proceso'
        verbose_name_plural = 'Plantillas de Procesos'
        ordering = ['nombre']
        unique_together = [['empresa', 'nombre']]
        indexes = [
            models.Index(fields=['empresa', 'activa']),
            models.Index(fields=['empresa', 'tipo_contratacion']),
            models.Index(fields=['empresa', 'modalidad_seleccion']),
        ]

    # IDENTIFICACIÓN
    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre de la Plantilla',
        help_text='Nombre descriptivo para identificar la plantilla (ej: "Contador PSP Trimestral")'
    )
    descripcion = models.TextField(
        blank=True,
        default='',
        verbose_name='Descripción',
        help_text='Descripción detallada del uso de esta plantilla'
    )

    # CLASIFICACIÓN
    tipo_contratacion = models.CharField(
        max_length=50,
        choices=TipoContratacion.get_choices(),
        verbose_name='Tipo de Contratación'
    )
    modalidad_seleccion = models.CharField(
        max_length=50,
        choices=ModalidadSeleccion.get_choices(),
        verbose_name='Modalidad de Selección'
    )

    # CONTENIDO DEL PROCESO
    objeto_template = models.TextField(
        verbose_name='Objeto del Contrato (Template)',
        help_text='Texto base del objeto. Se puede personalizar al crear el proceso.'
    )
    justificacion_template = models.TextField(
        blank=True,
        default='',
        verbose_name='Justificación (Template)',
        help_text='Justificación general reutilizable'
    )
    justificacion_tecnica_template = models.TextField(
        blank=True,
        default='',
        verbose_name='Justificación Técnica (Template)'
    )
    justificacion_legal_template = models.TextField(
        blank=True,
        default='',
        verbose_name='Justificación Legal (Template)'
    )
    justificacion_economica_template = models.TextField(
        blank=True,
        default='',
        verbose_name='Justificación Económica (Template)'
    )

    # OBLIGACIONES (lista de ítems)
    obligaciones_contratista = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Obligaciones del Contratista',
        help_text='Lista de obligaciones como array JSON: ["Obligación 1", "Obligación 2"]'
    )
    obligaciones_contratante = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Obligaciones del Contratante',
        help_text='Lista de obligaciones de la entidad contratante'
    )

    # CONDICIONES CONTRACTUALES
    plazo_dias = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='Plazo en Días',
        help_text='Plazo típico del contrato en días calendario'
    )
    forma_pago = models.TextField(
        blank=True,
        default='',
        verbose_name='Forma de Pago',
        help_text='Descripción de la forma y periodicidad de pago típica'
    )

    # CONTROL
    activa = models.BooleanField(
        default=True,
        verbose_name='Plantilla Activa',
        help_text='Solo las plantillas activas aparecen en el asistente'
    )

    # MULTI-TENANT
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='plantillas_proceso',
        verbose_name='Empresa'
    )

    # AUDITORÍA
    creado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='plantillas_proceso_creadas',
        verbose_name='Creado por'
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    fecha_actualizacion = models.DateTimeField(auto_now=True, verbose_name='Fecha de Actualización')

    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_contratacion_display()} - {self.get_modalidad_seleccion_display()})"

    @property
    def plazo_meses_aproximado(self):
        """Calcula plazo aproximado en meses"""
        if self.plazo_dias:
            return round(self.plazo_dias / 30, 1)
        return None
