"""Serializer de VigenciaFiscal."""

from __future__ import annotations

from rest_framework import serializers

from .models import VigenciaFiscal


class VigenciaFiscalSerializer(serializers.ModelSerializer):
    esta_abierta = serializers.BooleanField(read_only=True)
    esta_cerrada = serializers.BooleanField(read_only=True)
    es_editable = serializers.BooleanField(read_only=True)
    tiene_rezago = serializers.BooleanField(read_only=True)

    class Meta:
        model = VigenciaFiscal
        fields = [
            "id",
            "empresa",
            "anio",
            "estado",
            "tipo_periodo",
            "fecha_apertura",
            "fecha_cierre",
            "tiene_reservas",
            "tiene_cuentas_pagar",
            "notas_cierre",
            "esta_abierta",
            "esta_cerrada",
            "es_editable",
            "tiene_rezago",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]
