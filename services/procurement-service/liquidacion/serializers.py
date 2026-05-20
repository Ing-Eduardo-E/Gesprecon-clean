from __future__ import annotations

from rest_framework import serializers

from liquidacion.models import Liquidacion


class LiquidacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Liquidacion
        fields = ("id", "contrato", "acta", "fecha",
                  "created_at", "updated_at", "created_by", "updated_by")
        read_only_fields = ("id", "created_at", "updated_at",
                             "created_by", "updated_by")
