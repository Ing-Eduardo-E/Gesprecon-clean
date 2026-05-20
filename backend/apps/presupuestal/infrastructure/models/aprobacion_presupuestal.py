"""
Modelo de infraestructura para Aprobaciones Presupuestales
Control de estado BORRADOR/APROBADO por empresa/vigencia/tipo
"""
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.comun.models.empresa import Empresa
from ...domain.value_objects.tipos_presupuestales import TipoPresupuesto, EstadoAprobacion


class AprobacionPresupuestalInicial(models.Model):
    """
    Modelo para registrar la aprobación del presupuesto inicial por empresa y vigencia.
    Una vez aprobado, los valores presupuesto_inicial de los rubros se bloquean.
    """
    id = models.AutoField(primary_key=True)

    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        verbose_name="Empresa",
        help_text="Empresa a la que pertenece la aprobación"
    )

    vigencia_fiscal = models.PositiveIntegerField(
        verbose_name="Vigencia Fiscal",
        help_text="Año de la vigencia fiscal"
    )

    tipo_presupuesto = models.CharField(
        max_length=10,
        choices=TipoPresupuesto.choices,
        verbose_name="Tipo de Presupuesto",
        help_text="Tipo de presupuesto (Ingreso o Gasto)"
    )

    estado = models.CharField(
        max_length=10,
        choices=EstadoAprobacion.choices,
        default=EstadoAprobacion.BORRADOR,
        verbose_name="Estado",
        help_text="Estado de aprobación del presupuesto"
    )

    fecha_aprobacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Fecha de Aprobación",
        help_text="Fecha y hora cuando se aprobó el presupuesto"
    )

    aprobado_por = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Aprobado por",
        help_text="Usuario que aprobó el presupuesto"
    )

    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name="Observaciones",
        help_text="Observaciones sobre la aprobación"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de Creación"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Fecha de Actualización"
    )

    class Meta:
        app_label = 'presupuestal'
        verbose_name = "Aprobación Presupuestal Inicial"
        verbose_name_plural = "Aprobaciones Presupuestales Iniciales"
        db_table = 'aprobaciones_presupuestales_iniciales'
        ordering = ['-vigencia_fiscal', 'empresa__nombre', 'tipo_presupuesto']
        indexes = [
            models.Index(fields=['empresa', 'vigencia_fiscal']),
            models.Index(fields=['empresa', 'vigencia_fiscal', 'tipo_presupuesto']),
            models.Index(fields=['estado']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['empresa', 'vigencia_fiscal', 'tipo_presupuesto'],
                name='unique_aprobacion_por_empresa_vigencia_tipo'
            ),
        ]

    def __str__(self):
        return f"{self.empresa.nombre} - {self.vigencia_fiscal} - {self.tipo_presupuesto} - {self.estado}"

    def clean(self):
        """Validaciones del modelo"""
        if self.vigencia_fiscal and self.vigencia_fiscal < 2000:
            raise ValidationError({
                'vigencia_fiscal': 'La vigencia fiscal debe ser un año válido (mayor a 2000)'
            })

    def save(self, *args, **kwargs):
        """Override del save para aplicar validaciones y lógica automática"""
        self.full_clean()

        # Si se está cambiando a APROBADO y no tiene fecha_aprobacion, asignarla
        if self.estado == EstadoAprobacion.APROBADO and not self.fecha_aprobacion:
            self.fecha_aprobacion = timezone.now()

        # Si se cambia de APROBADO a BORRADOR, limpiar datos de aprobación
        elif self.estado == EstadoAprobacion.BORRADOR:
            self.fecha_aprobacion = None
            self.aprobado_por = None

        super().save(*args, **kwargs)

    @property
    def esta_aprobado(self):
        """Verifica si el presupuesto está aprobado"""
        return self.estado == EstadoAprobacion.APROBADO

    @classmethod
    def presupuesto_esta_aprobado(cls, empresa, vigencia_fiscal, tipo_presupuesto):
        """
        Método de clase para verificar si un presupuesto específico está aprobado
        """
        try:
            aprobacion = cls.objects.get(
                empresa=empresa,
                vigencia_fiscal=vigencia_fiscal,
                tipo_presupuesto=tipo_presupuesto
            )
            return aprobacion.esta_aprobado
        except cls.DoesNotExist:
            return False

    def aprobar(self, usuario=None, observaciones=None):
        """Método para aprobar el presupuesto"""
        if self.estado == EstadoAprobacion.APROBADO:
            raise ValidationError("El presupuesto ya está aprobado")

        self.estado = EstadoAprobacion.APROBADO
        self.aprobado_por = usuario
        if observaciones:
            self.observaciones = observaciones
        self.save()

    def desaprobar(self, observaciones=None):
        """Método para cambiar el presupuesto a borrador"""
        if self.estado == EstadoAprobacion.BORRADOR:
            raise ValidationError("El presupuesto ya está en borrador")

        self.estado = EstadoAprobacion.BORRADOR
        if observaciones:
            self.observaciones = observaciones
        self.save()
