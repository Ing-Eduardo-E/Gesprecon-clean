from django.db import models
from apps.comun.models import Empresa
from .servicio import ServicioPublico
from .concepto import ConceptoFacturacion

class ClaseUso(models.TextChoices):
    RESIDENCIAL = 'RESIDENCIAL', 'Residencial'
    COMERCIAL = 'COMERCIAL', 'Comercial'
    INDUSTRIAL = 'INDUSTRIAL', 'Industrial'
    OFICIAL = 'OFICIAL', 'Oficial'
    ESPECIAL = 'ESPECIAL', 'Especial'

class Tarifa(models.Model):
    """
    Valores tarifarios vigentes por concepto, estrato y clase de uso.
    """
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name='tarifas_comerciales')
    concepto = models.ForeignKey(ConceptoFacturacion, on_delete=models.CASCADE)
    estrato = models.IntegerField(null=True, blank=True, help_text="1-6 para Residencial")
    clase_uso = models.CharField(max_length=20, choices=ClaseUso.choices)
    valor = models.DecimalField(max_digits=12, decimal_places=4)
    vigencia_desde = models.DateField()
    vigencia_hasta = models.DateField(null=True, blank=True)
    observaciones = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'comercial_tarifa'
        verbose_name = 'Tarifa'
        verbose_name_plural = 'Tarifas'
        unique_together = ('empresa', 'concepto', 'estrato', 'clase_uso', 'vigencia_desde')

    def __str__(self):
        return f"{self.concepto.nombre} - {self.clase_uso} - {self.estrato} (${self.valor})"
