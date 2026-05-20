"""
Modelos de ubicación geográfica — Departamentos y Municipios de Colombia
Catálogo DANE administrable por el superadministrador.

Uso:
    from apps.comun.models import Departamento, Municipio
"""
from django.db import models


class Departamento(models.Model):
    """Departamento de Colombia según catálogo DANE."""
    codigo_dane = models.CharField(
        max_length=5,
        unique=True,
        help_text='Código DANE del departamento (2 dígitos)',
    )
    nombre = models.CharField(max_length=100)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'comun_departamento'
        ordering = ['nombre']
        verbose_name = 'Departamento'
        verbose_name_plural = 'Departamentos'

    def __str__(self):
        return self.nombre


class Municipio(models.Model):
    """Municipio de Colombia según catálogo DANE."""
    departamento = models.ForeignKey(
        Departamento,
        on_delete=models.CASCADE,
        related_name='municipios',
    )
    codigo_dane = models.CharField(
        max_length=10,
        blank=True,
        default='',
        help_text='Código DANE del municipio (5 dígitos)',
    )
    nombre = models.CharField(max_length=150)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'comun_municipio'
        ordering = ['nombre']
        verbose_name = 'Municipio'
        verbose_name_plural = 'Municipios'
        indexes = [
            models.Index(fields=['departamento', 'nombre'], name='municipio_depto_nombre_idx'),
        ]

    def __str__(self):
        return f'{self.nombre} ({self.departamento.nombre})'
