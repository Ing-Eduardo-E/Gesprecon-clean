from __future__ import annotations

from rest_framework import serializers

from rubros.models import RubroPresupuestal


class RubroSerializer(serializers.ModelSerializer):
    class Meta:
        model = RubroPresupuestal
        fields = ("id", "codigo", "nombre", "tipo", "nivel", "parent",
                  "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")
