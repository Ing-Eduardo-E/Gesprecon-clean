from __future__ import annotations

from rest_framework import serializers

from garantias.models import Garantia


class GarantiaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Garantia
        fields = ("id", "contrato", "tipo", "aseguradora", "numero_poliza",
                  "fecha_inicio", "fecha_fin", "valor_asegurado", "estado",
                  "created_at", "updated_at", "created_by", "updated_by")
        read_only_fields = ("id", "created_at", "updated_at",
                             "created_by", "updated_by")
