"""Serializer de CatalogoEntidad."""

from __future__ import annotations

from rest_framework import serializers

from .models import CatalogoEntidad


class CatalogoEntidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = CatalogoEntidad
        fields = ["id", "tipo", "nombre", "codigo_pila", "nit", "activo"]
        read_only_fields = ["id"]
