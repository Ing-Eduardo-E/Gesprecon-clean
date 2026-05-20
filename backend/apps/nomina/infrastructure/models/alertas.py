"""
Modelos de Alertas - Nómina
Réplica de: alertas
"""
from apps.comun.models import Empresa
from django.db import models


class Alerta(models.Model):
    """
    Alertas del sistema de nómina
    """
    
    class TipoAlerta(models.TextChoices):
        # Alertas de empleado
        VENCIMIENTO_CONTRATO = 'vencimiento_contrato', 'Vencimiento de Contrato'
        VENCIMIENTO_PERIODO_PRUEBA = 'vencimiento_periodo_prueba', 'Vencimiento Período de Prueba'
        CUMPLEANOS = 'cumpleanos', 'Cumpleaños'
        ANIVERSARIO = 'aniversario', 'Aniversario Laboral'
        
        # Alertas de salud
        VENCIMIENTO_EXAMEN_MEDICO = 'vencimiento_examen_medico', 'Vencimiento Examen Médico'
        INCAPACIDAD_PROLONGADA = 'incapacidad_prolongada', 'Incapacidad Prolongada'
        
        # Alertas de documentos
        DOCUMENTO_PENDIENTE = 'documento_pendiente', 'Documento Pendiente'
        DOCUMENTO_VENCIDO = 'documento_vencido', 'Documento Vencido'
        
        # Alertas de nómina
        NOVEDAD_PENDIENTE = 'novedad_pendiente', 'Novedad Pendiente'
        PERIODO_SIN_CERRAR = 'periodo_sin_cerrar', 'Período sin Cerrar'
        PAGO_PENDIENTE = 'pago_pendiente', 'Pago Pendiente'
        
        # Alertas de vacaciones
        VACACIONES_PENDIENTES = 'vacaciones_pendientes', 'Vacaciones Pendientes'
        ACUMULACION_VACACIONES = 'acumulacion_vacaciones', 'Acumulación de Vacaciones'
        
        # Alertas de cesantías
        CONSIGNACION_CESANTIAS = 'consignacion_cesantias', 'Consignación de Cesantías'
        
        # Alertas de afiliaciones
        AFILIACION_PENDIENTE = 'afiliacion_pendiente', 'Afiliación Pendiente'
        CAMBIO_AFILIACION = 'cambio_afiliacion', 'Cambio de Afiliación'
        
        # Alertas de nómina electrónica
        NOMINA_ELECTRONICA_PENDIENTE = 'nomina_electronica_pendiente', 'Nómina Electrónica Pendiente'
        ERROR_NOMINA_ELECTRONICA = 'error_nomina_electronica', 'Error en Nómina Electrónica'
        
        # Otras
        OTRA = 'otra', 'Otra'
    
    class PrioridadAlerta(models.TextChoices):
        BAJA = 'baja', 'Baja'
        MEDIA = 'media', 'Media'
        ALTA = 'alta', 'Alta'
        URGENTE = 'urgente', 'Urgente'
    
    class EstadoAlerta(models.TextChoices):
        ACTIVA = 'activa', 'Activa'
        LEIDA = 'leida', 'Leída'
        RESUELTA = 'resuelta', 'Resuelta'
        IGNORADA = 'ignorada', 'Ignorada'
    
    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='alertas_nomina',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='alertas',
    )
    
    # ========================================
    # DATOS DE LA ALERTA
    # ========================================
    tipo = models.CharField(
        max_length=35,
        choices=TipoAlerta.choices,
    )
    titulo = models.CharField(max_length=255)
    mensaje = models.TextField()
    
    prioridad = models.CharField(
        max_length=10,
        choices=PrioridadAlerta.choices,
        default=PrioridadAlerta.MEDIA,
    )
    
    # Fecha de vencimiento (cuando aplica)
    fecha_vencimiento = models.DateField(blank=True, null=True)
    dias_anticipacion = models.IntegerField(default=0)
    
    # ========================================
    # ESTADO
    # ========================================
    estado = models.CharField(
        max_length=10,
        choices=EstadoAlerta.choices,
        default=EstadoAlerta.ACTIVA,
    )
    
    fecha_lectura = models.DateTimeField(blank=True, null=True)
    fecha_resolucion = models.DateTimeField(blank=True, null=True)
    
    # ========================================
    # METADATOS
    # ========================================
    # Referencia a entidad relacionada (ej: id de novedad, documento, etc.)
    entidad_tipo = models.CharField(max_length=50, blank=True, null=True)
    entidad_id = models.IntegerField(blank=True, null=True)
    
    # URL de acción
    url_accion = models.TextField(blank=True, null=True)
    
    observaciones = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_alertas'
        verbose_name = 'Alerta'
        verbose_name_plural = 'Alertas'
        indexes = [
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['empresa', 'empleado', 'tipo']),
            models.Index(fields=['fecha_vencimiento']),
        ]

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.titulo}"
