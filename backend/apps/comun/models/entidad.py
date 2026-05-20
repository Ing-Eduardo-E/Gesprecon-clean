from django.db import models

class CatalogoEntidad(models.Model):
    """
    Catálogos de entidades (EPS, Fondos, Bancos, etc.)
    """
    TIPO_ENTIDAD_CHOICES = [
        ('EPS', 'EPS'),
        ('PENSION', 'Fondo de Pensión'),
        ('CESANTIAS', 'Fondo de Cesantías'),
        ('CAJA', 'Caja de Compensación'),
        ('ARL', 'ARL'),
        ('BANCO', 'Banco'),
    ]
    
    tipo = models.CharField(max_length=20, choices=TIPO_ENTIDAD_CHOICES)
    nombre = models.CharField(max_length=200)
    codigo_pila = models.CharField(max_length=20, blank=True, null=True, help_text="Código para archivos PILA")
    nit = models.CharField(max_length=20, blank=True, null=True)
    activo = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'comun_catalogo_entidad'
        verbose_name = 'Entidad de Catálogo'
        verbose_name_plural = 'Entidades de Catálogo'
        ordering = ['tipo', 'nombre']
        unique_together = [['tipo', 'nombre']]

    def __str__(self):
        return f"[{self.tipo}] {self.nombre}"
