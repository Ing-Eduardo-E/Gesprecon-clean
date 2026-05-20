from django.db import models
from apps.deudores.models import Deudor
from .servicio import ServicioPublico
from .tarifa import ClaseUso

class EstadoSuscriptor(models.TextChoices):
    ACTIVO = 'ACTIVO', 'Activo'
    SUSPENDIDO = 'SUSPENDIDO', 'Suspendido'
    CORTADO = 'CORTADO', 'Cortado'
    INACTIVO = 'INACTIVO', 'Inactivo'

class Suscriptor(models.Model):
    """
    Extensión comercial para Deudores (Suscriptores de servicios públicos).
    """
    deudor = models.OneToOneField(Deudor, on_delete=models.CASCADE, related_name='perfil_comercial')
    nuid = models.CharField(max_length=50, unique=True, verbose_name="Número Único de Identificación")
    clase_uso = models.CharField(max_length=20, choices=ClaseUso.choices, default=ClaseUso.RESIDENCIAL)
    tiene_micromedicion = models.BooleanField(default=False)
    estado_comercial = models.CharField(max_length=20, choices=EstadoSuscriptor.choices, default=EstadoSuscriptor.ACTIVO)
    
    # Servicios contratados
    servicios = models.ManyToManyField(
        'comercial.ConceptoFacturacion',
        related_name='suscriptores',
        blank=True,
        help_text="Servicios y conceptos fijos asignados al suscriptor"
    )

    # Campos para usuarios SIN micromedición (CRA 750)
    consumo_promedio = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Consumo base para usuarios sin medidor o en promedios"
    )

    # Altitud para rangos de consumo (CRA 750/2016)
    altitud_zona = models.PositiveIntegerField(
        default=2640,
        verbose_name="Altitud de la zona (msnm)",
        help_text="Metros sobre el nivel del mar. Determina rangos de consumo básico: >2000m=11m³, 1000-2000m=13m³, <1000m=16m³"
    )

    # Programa de mínimo vital
    tiene_minimo_vital = models.BooleanField(
        default=False,
        verbose_name="Tiene mínimo vital",
        help_text="Metros cúbicos gratuitos para estratos 1-2 (según normativa municipal)"
    )
    metros_minimo_vital = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        verbose_name="M³ de mínimo vital",
        help_text="Cantidad de m³ gratuitos por mes"
    )

    class Meta:
        db_table = 'comercial_suscriptor'
        verbose_name = 'Suscriptor'
        verbose_name_plural = 'Suscriptores'

    def __str__(self):
        return f"{self.nuid} - {self.deudor.nombre_completo}"
