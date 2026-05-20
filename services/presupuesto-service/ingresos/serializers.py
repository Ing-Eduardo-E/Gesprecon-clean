from __future__ import annotations

from rest_framework import serializers

from ingresos.models import IngresoPresupuestal


class IngresoSerializer(serializers.ModelSerializer):
    class Meta:
        model = IngresoPresupuestal
        fields = (
            "id", "rubro", "descripcion",
            "valor_inicial", "valor_modificado", "valor_recaudado",
            "estado",
            "created_at", "updated_at", "created_by", "updated_by",
        )
        read_only_fields = (
            "id", "valor_modificado", "valor_recaudado",
            "created_at", "updated_at", "created_by", "updated_by",
        )


class IngresoUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = IngresoPresupuestal
        fields = ("descripcion", "estado", "valor_recaudado")
