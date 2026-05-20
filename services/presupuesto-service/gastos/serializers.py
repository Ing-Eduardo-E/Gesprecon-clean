from __future__ import annotations

from rest_framework import serializers

from gastos.models import GastoPresupuestal


class GastoSerializer(serializers.ModelSerializer):
    disponible = serializers.SerializerMethodField()

    class Meta:
        model = GastoPresupuestal
        fields = (
            "id", "rubro", "descripcion",
            "valor_inicial", "valor_modificado",
            "valor_comprometido", "valor_obligado", "valor_pagado",
            "disponible", "estado",
            "created_at", "updated_at", "created_by", "updated_by",
        )
        read_only_fields = (
            "id", "valor_modificado", "valor_comprometido", "valor_obligado",
            "valor_pagado", "disponible",
            "created_at", "updated_at", "created_by", "updated_by",
        )

    def get_disponible(self, obj):
        return str(obj.disponible)


class GastoUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = GastoPresupuestal
        fields = ("descripcion", "estado")
