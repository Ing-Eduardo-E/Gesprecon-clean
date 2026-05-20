from __future__ import annotations

from rest_framework import serializers

from procesos.models import ProcesoContratacion


class ProcesoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProcesoContratacion
        fields = ("id", "cdp_id", "objeto", "modalidad", "valor_estimado",
                  "estado", "created_at", "updated_at", "created_by", "updated_by")
        read_only_fields = ("id", "estado", "created_at", "updated_at",
                             "created_by", "updated_by")


class CrearProcesoDesdeCDPSerializer(serializers.Serializer):
    cdp_id = serializers.UUIDField()
    objeto = serializers.CharField()
    modalidad = serializers.CharField(max_length=40)
    valor_estimado = serializers.DecimalField(max_digits=18, decimal_places=2)
