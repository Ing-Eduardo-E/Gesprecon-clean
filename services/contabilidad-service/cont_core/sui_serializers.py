"""Serializers SIA + SUI (F3.5.i)."""

from __future__ import annotations

from rest_framework import serializers

from common.tenant import tenant_id_from_request, user_id_from_request

from .models import MapeoTaxonomiaSUI, PlanCuentas, ReglaMapeoPUC, TaxonomiaSUI


def _tenant_user(context):
    request = context.get("request")
    return tenant_id_from_request(request), user_id_from_request(request)


class _BaseTenantSerializer(serializers.ModelSerializer):
    def create(self, validated_data):
        tenant_id, user_id = _tenant_user(self.context)
        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = user_id
        validated_data["updated_by"] = user_id
        return super().create(validated_data)

    def update(self, instance, validated_data):
        _, user_id = _tenant_user(self.context)
        validated_data["updated_by"] = user_id
        return super().update(instance, validated_data)


class TaxonomiaSUISerializer(_BaseTenantSerializer):
    class Meta:
        model = TaxonomiaSUI
        fields = [
            "id", "codigo_sui", "descripcion", "tipo_valor",
            "formulario", "activo",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class ReglaMapeoPUCSerializer(_BaseTenantSerializer):
    class Meta:
        model = ReglaMapeoPUC
        fields = [
            "id", "codigo", "descripcion", "expresion",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class MapeoTaxonomiaSUISerializer(_BaseTenantSerializer):
    class Meta:
        model = MapeoTaxonomiaSUI
        fields = [
            "id", "codigo_sui", "cuenta_puc", "regla",
            "factor", "signo_invertido",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        tenant_id, _ = _tenant_user(self.context)
        for label in ("codigo_sui", "cuenta_puc", "regla"):
            obj = attrs.get(label)
            if obj is not None and getattr(obj, "tenant_id", None) != tenant_id:
                raise serializers.ValidationError({label: "Pertenece a otro tenant."})
        return attrs
