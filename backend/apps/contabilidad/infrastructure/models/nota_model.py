"""
Modelo de Notas a los Estados Financieros
RCP - CGN: Marco Normativo - Información a Revelar (NIC SP 1)
"""
from django.db import models
from apps.comun.models.empresa import Empresa


class TipoEstadoFinanciero(models.TextChoices):
    SITUACION_FINANCIERA = 'SITUACION', 'Estado de Situación Financiera'
    RESULTADOS = 'RESULTADOS', 'Estado de Resultados / Actividad Financiera'
    CAMBIOS_PATRIMONIO = 'PATRIMONIO', 'Estado de Cambios en el Patrimonio'
    FLUJO_EFECTIVO = 'FLUJO', 'Estado de Flujos de Efectivo'
    GENERAL = 'GENERAL', 'Nota General (aplica a todos)'


class NotaEstadosFinancieros(models.Model):
    """
    Notas explicativas a los estados financieros.
    
    Las notas son parte integral de los estados financieros según el
    Marco Normativo RCP-CGN. Revelan información adicional sobre los
    criterios contables aplicados y el detalle de las partidas.
    
    Res. 356/2022 CGN - Procedimiento para preparación de informes financieros.
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='notas_estados_financieros',
        verbose_name='Empresa'
    )
    vigencia = models.PositiveIntegerField(
        verbose_name='Vigencia Fiscal',
        db_index=True
    )

    # Clasificación
    estado_financiero = models.CharField(
        max_length=15,
        choices=TipoEstadoFinanciero.choices,
        default=TipoEstadoFinanciero.GENERAL,
        verbose_name='Estado Financiero Relacionado'
    )
    numero_nota = models.PositiveSmallIntegerField(
        verbose_name='Número de Nota',
        help_text='Número secuencial de la nota (ej: 1, 2, 3...)'
    )
    orden = models.PositiveSmallIntegerField(
        default=0,
        verbose_name='Orden de Presentación'
    )

    # Contenido
    titulo = models.CharField(
        max_length=400,
        verbose_name='Título de la Nota'
    )
    contenido = models.TextField(
        verbose_name='Contenido',
        help_text='Texto de la nota. Puede incluir tablas en formato Markdown'
    )

    # Período de la nota
    fecha_corte = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Corte',
        help_text='Fecha a la que aplica la nota (ej: 31/12/2025)'
    )

    # Control
    publicada = models.BooleanField(
        default=False,
        verbose_name='Publicada'
    )

    # Auditoría
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notas_creadas',
        verbose_name='Creado por'
    )
    modificado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notas_modificadas',
        verbose_name='Modificado por'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_nota_estados'
        verbose_name = 'Nota a los Estados Financieros'
        verbose_name_plural = 'Notas a los Estados Financieros'
        ordering = ['vigencia', 'estado_financiero', 'numero_nota']
        unique_together = [('empresa', 'vigencia', 'estado_financiero', 'numero_nota')]
        indexes = [
            models.Index(fields=['empresa', 'vigencia'], name='idx_nota_empresa_vigencia'),
            models.Index(fields=['estado_financiero'], name='idx_nota_estado_fin'),
        ]

    def __str__(self):
        return f"Nota {self.numero_nota}: {self.titulo} [{self.vigencia}]"
