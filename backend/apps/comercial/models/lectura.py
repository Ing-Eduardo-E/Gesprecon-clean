from django.db import models
from .suscriptor import Suscriptor

class Micromedicion(models.Model):
    """
    Registro mensual de lecturas para suscriptores con medidor.
    """
    suscriptor = models.ForeignKey(Suscriptor, on_delete=models.CASCADE, related_name='lecturas')
    fecha_lectura = models.DateField()
    lectura_anterior = models.DecimalField(max_digits=12, decimal_places=2)
    lectura_actual = models.DecimalField(max_digits=12, decimal_places=2)
    consumo = models.DecimalField(max_digits=12, decimal_places=2, help_text="Calculado: Actual - Anterior")
    observaciones = models.CharField(max_length=255, blank=True, null=True)
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'comercial_micromedicion'
        verbose_name = 'Micromedición'
        verbose_name_plural = 'Micromediciones'
        unique_together = ('suscriptor', 'fecha_lectura')

    def save(self, *args, **kwargs):
        self.consumo = self.lectura_actual - self.lectura_anterior
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.suscriptor.nuid} - {self.fecha_lectura} ({self.consumo} m3)"
