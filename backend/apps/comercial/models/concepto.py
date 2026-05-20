from django.db import models
from .servicio import ServicioPublico

class TipoConcepto(models.TextChoices):
    CARGO_FIJO = 'CARGO_FIJO', 'Cargo Fijo'
    CONSUMO_BASICO = 'CONSUMO_BASICO', 'Consumo Básico'
    CONSUMO_COMPLEMENTARIO = 'CONSUMO_COMPLEMENTARIO', 'Consumo Complementario'
    CONSUMO_SUNTUARIO = 'CONSUMO_SUNTUARIO', 'Consumo Suntuario'
    SERVICIO_ASEO = 'SERVICIO_ASEO', 'Servicio de Aseo (TFS)'
    RECARGOS = 'RECARGOS', 'Recargos'
    INTERESES_MORA = 'INTERESES_MORA', 'Intereses de Mora'
    OTROS = 'OTROS', 'Otros Conceptos'

class ConceptoFacturacion(models.Model):
    """
    Conceptos definidos según resoluciones CRA (825/2017, 853/2018)
    """
    nombre = models.CharField(max_length=100)
    codigo = models.CharField(max_length=20, unique=True)
    tipo = models.CharField(max_length=30, choices=TipoConcepto.choices)
    servicio = models.CharField(max_length=20, choices=ServicioPublico.choices)
    descripcion = models.TextField(blank=True, null=True)
    es_obligatorio = models.BooleanField(default=True)
    cuenta_contable = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text="Código de cuenta contable del catálogo (clase 4xxx para ingresos)"
    )
    
    class Meta:
        db_table = 'comercial_concepto'
        verbose_name = 'Concepto de Facturación'
        verbose_name_plural = 'Conceptos de Facturación'

    def __str__(self):
        return f"{self.nombre} ({self.servicio})"
