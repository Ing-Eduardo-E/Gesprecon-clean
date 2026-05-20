from __future__ import annotations

from rest_framework import serializers

from contratos.models import Contrato


class ContratoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contrato
        fields = ("id", "proceso", "rp_id", "contratista_id", "supervisor_id",
                  "fecha_inicio", "fecha_fin", "valor", "estado",
                  "created_at", "updated_at", "created_by", "updated_by")
        read_only_fields = ("id", "estado",
                             "created_at", "updated_at", "created_by", "updated_by")


class CrearContratoDesdeRPSerializer(serializers.Serializer):
    proceso_id = serializers.UUIDField()
    rp_id = serializers.UUIDField()
    contratista_id = serializers.UUIDField()
    supervisor_id = serializers.UUIDField(required=False, allow_null=True)
    valor = serializers.DecimalField(max_digits=18, decimal_places=2)
    fecha_inicio = serializers.DateField()
    fecha_fin = serializers.DateField()
