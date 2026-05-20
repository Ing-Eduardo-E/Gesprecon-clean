from __future__ import annotations

from rest_framework import serializers

from clasificadores.models import ClasificadorPresupuestal


class ClasificadorSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClasificadorPresupuestal
        fields = ("id", "codigo", "nombre", "descripcion", "nivel", "parent",
                  "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")
