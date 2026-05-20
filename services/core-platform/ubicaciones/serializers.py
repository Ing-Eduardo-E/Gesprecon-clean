"""Serializers de catálogo DANE."""

from __future__ import annotations

from rest_framework import serializers

from .models import Departamento, Municipio


class DepartamentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Departamento
        fields = ["id", "codigo_dane", "nombre", "activo"]
        read_only_fields = ["id"]


class MunicipioSerializer(serializers.ModelSerializer):
    departamento_nombre = serializers.CharField(source="departamento.nombre", read_only=True)
    departamento_codigo_dane = serializers.CharField(source="departamento.codigo_dane", read_only=True)

    class Meta:
        model = Municipio
        fields = [
            "id",
            "departamento",
            "departamento_nombre",
            "departamento_codigo_dane",
            "codigo_dane",
            "nombre",
            "activo",
        ]
        read_only_fields = ["id", "departamento_nombre", "departamento_codigo_dane"]
