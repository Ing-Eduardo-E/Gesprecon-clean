"""CatalogoEntidad — EPS, AFP, Bancos, ARL, Cajas, etc.

Migrado desde `backend/apps/comun/models/entidad.py` sin cambios funcionales.
"""

from __future__ import annotations

import uuid

from django.db import models


class CatalogoEntidad(models.Model):
    """Catálogos de entidades (EPS, Fondos, Bancos, ARL, etc.)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    TIPO_ENTIDAD_CHOICES = [
        ("EPS", "EPS"),
        ("PENSION", "Fondo de Pensión"),
        ("CESANTIAS", "Fondo de Cesantías"),
        ("CAJA", "Caja de Compensación"),
        ("ARL", "ARL"),
        ("BANCO", "Banco"),
    ]

    tipo = models.CharField(max_length=20, choices=TIPO_ENTIDAD_CHOICES)
    nombre = models.CharField(max_length=200)
    codigo_pila = models.CharField(
        max_length=20, blank=True, null=True,
        help_text="Código para archivos PILA",
    )
    nit = models.CharField(max_length=20, blank=True, null=True)
    activo = models.BooleanField(default=True)

    class Meta:
        app_label = "catalogos"
        db_table = "comun_catalogo_entidad"
        verbose_name = "Entidad de Catálogo"
        verbose_name_plural = "Entidades de Catálogo"
        ordering = ["tipo", "nombre"]
        unique_together = [("tipo", "nombre")]

    def __str__(self) -> str:
        return f"[{self.tipo}] {self.nombre}"
