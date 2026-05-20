"""Serializers F3.5.j — XBRL, IFE y reportes de cierre."""

from __future__ import annotations

from rest_framework import serializers

from common.tenant import tenant_id_from_request, user_id_from_request

from .models import IFEGenerado, ReglaXBRL, XBRLGenerado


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


class ReglaXBRLSerializer(_BaseTenantSerializer):
    class Meta:
        model = ReglaXBRL
        fields = [
            "id", "codigo_xbrl", "descripcion", "tipo_valor",
            "expresion", "activo",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class XBRLGeneradoSerializer(serializers.ModelSerializer):
    class Meta:
        model = XBRLGenerado
        fields = [
            "id", "vigencia", "trimestre", "archivo", "hash_sha256",
            "payload", "estado", "enviado_at", "respuesta",
            "created_at", "updated_at",
        ]
        read_only_fields = fields


class IFEGeneradoSerializer(serializers.ModelSerializer):
    class Meta:
        model = IFEGenerado
        fields = [
            "id", "vigencia", "trimestre", "archivo", "hash_sha256",
            "payload", "estado", "enviado_at", "respuesta",
            "created_at", "updated_at",
        ]
        read_only_fields = fields


class GenerarReportePeriodoSerializer(serializers.Serializer):
    vigencia = serializers.IntegerField(min_value=1900, max_value=2999)
    trimestre = serializers.IntegerField(min_value=1, max_value=4)


class CierreAnualSerializer(serializers.Serializer):
    vigencia = serializers.IntegerField(min_value=1900, max_value=2999)


class AperturaSerializer(serializers.Serializer):
    vigencia_siguiente = serializers.IntegerField(min_value=1900, max_value=2999)
