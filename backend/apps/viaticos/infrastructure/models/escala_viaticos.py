"""
Modelo Django: Escala de Viáticos y Rangos.
Basada en Resolución 003/2025 Personería de Albán.
"""
from django.db import models


class EscalaViaticos(models.Model):
    """Escala de viáticos configurable por entidad y vigencia."""
    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='escalas_viaticos',
    )
    vigencia = models.ForeignKey(
        'comun.VigenciaFiscal',
        on_delete=models.CASCADE,
        related_name='escalas_viaticos',
    )
    numero_resolucion = models.CharField(max_length=50)
    fecha_resolucion = models.DateField()
    activa = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'viaticos_escala'
        unique_together = ['empresa', 'vigencia']
        verbose_name = 'Escala de viáticos'
        verbose_name_plural = 'Escalas de viáticos'

    def __str__(self):
        return f"Escala {self.numero_resolucion} - Vigencia {self.vigencia_id}"


class RangoEscalaViaticos(models.Model):
    """Rango individual dentro de la escala."""
    escala = models.ForeignKey(
        EscalaViaticos,
        on_delete=models.CASCADE,
        related_name='rangos',
    )
    numero = models.PositiveIntegerField()
    salario_desde = models.DecimalField(max_digits=15, decimal_places=2)
    salario_hasta = models.DecimalField(
        max_digits=15, decimal_places=2, null=True, blank=True,
        help_text='null = "en adelante"',
    )
    valor_diario_dentro_depto = models.DecimalField(max_digits=12, decimal_places=2)
    valor_diario_fuera_depto = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = 'viaticos_rango_escala'
        ordering = ['numero']
        unique_together = ['escala', 'numero']
        verbose_name = 'Rango de escala de viáticos'
        verbose_name_plural = 'Rangos de escala de viáticos'

    def __str__(self):
        tope = f"${self.salario_hasta:,.0f}" if self.salario_hasta else "en adelante"
        return f"Rango {self.numero}: ${self.salario_desde:,.0f} - {tope}"
