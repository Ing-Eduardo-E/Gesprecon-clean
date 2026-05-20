"""
Modelo Django: Configuración de viáticos por empresa.
"""
from django.db import models


class ConfiguracionViaticos(models.Model):
    """Configuración de viáticos por empresa."""
    empresa = models.OneToOneField(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='configuracion_viaticos',
    )
    autoridad_comisionante = models.CharField(max_length=200)
    cargo_autoridad = models.CharField(max_length=200)
    dias_legalizacion = models.PositiveIntegerField(
        default=3,
        help_text='Decreto 1083/2015: 3 días. Personería Albán Art. 11: 10 días.',
    )
    departamento_sede = models.CharField(max_length=100)
    municipio_sede = models.CharField(max_length=100)
    rubro_viaticos = models.ForeignKey(
        'presupuestal.RubroPresupuestal',
        on_delete=models.PROTECT,
        null=True, blank=True,
        related_name='configuraciones_viaticos',
        help_text='Rubro presupuestal único para viáticos + transporte.',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'viaticos_configuracion'
        verbose_name = 'Configuración de viáticos'
        verbose_name_plural = 'Configuraciones de viáticos'

    def __str__(self):
        return f"Config viáticos - {self.empresa}"
