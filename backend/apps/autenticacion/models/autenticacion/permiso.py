"""
Modelo de Permisos del Sistema GESPRECON
Permisos granulares asignables directamente a usuarios
"""

from django.db import models


class Permiso(models.Model):
    """
    Modelo de permisos granulares del sistema

    Los permisos se asignan directamente a usuarios, permitiendo
    configuraciones flexibles donde un usuario puede tener permisos
    de múltiples módulos sin necesidad de crear roles artificiales.

    Ejemplo:
        - Eduardo puede tener permisos de Vigencias, Presupuesto y Contratación
        - Sin necesidad de crear un "ROL_EDUARDO" específico
    """

    # Módulos del sistema
    MODULOS = [
        ('VIGENCIAS', 'Vigencias Fiscales'),
        ('PRESUPUESTO', 'Presupuesto'),
        ('CONTABLE', 'Contabilidad'),
        ('COMERCIAL', 'Comercial'),
        ('CONTRATACION', 'Contratación'),
    ]

    # Campos principales
    codigo = models.CharField(
        max_length=100,
        unique=True,
        help_text='Código único del permiso (ej: vigencias.crear_futura)'
    )
    nombre = models.CharField(
        max_length=200,
        help_text='Nombre descriptivo del permiso'
    )
    descripcion = models.TextField(
        help_text='Descripción detallada del permiso'
    )
    modulo = models.CharField(
        max_length=50,
        choices=MODULOS,
        help_text='Módulo al que pertenece el permiso'
    )

    # Estado
    activo = models.BooleanField(
        default=True,
        help_text='Indica si el permiso está activo'
    )
    es_sistema = models.BooleanField(
        default=False,
        help_text='Indica si es un permiso del sistema (no modificable)'
    )

    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'permisos'
        verbose_name = 'Permiso'
        verbose_name_plural = 'Permisos'
        ordering = ['modulo', 'nombre']
        indexes = [
            models.Index(fields=['modulo']),
            models.Index(fields=['codigo']),
        ]

    def __str__(self):
        return f"{self.nombre} ({self.modulo})"

    def __repr__(self):
        return f"<Permiso: {self.codigo}>"
