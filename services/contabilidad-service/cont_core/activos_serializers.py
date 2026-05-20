"""Serializers de activos fijos + depreciación (F3.5.e)."""

from __future__ import annotations

from rest_framework import serializers

from common.tenant import tenant_id_from_request, user_id_from_request

from .models import ActivoFijo, DepreciacionMensual


def _tenant_user(context):
    request = context.get("request")
    return tenant_id_from_request(request), user_id_from_request(request)


class ActivoFijoSerializer(serializers.ModelSerializer):
    es_depreciable = serializers.SerializerMethodField()

    class Meta:
        model = ActivoFijo
        fields = [
            "id",
            "codigo",
            "nombre",
            "categoria",
            "fecha_adquisicion",
            "costo_historico",
            "vida_util_meses",
            "valor_residual",
            "cuenta_activo",
            "cuenta_depreciacion_acumulada",
            "cuenta_gasto_depreciacion",
            "depreciacion_acumulada",
            "estado",
            "fecha_baja",
            "motivo_baja",
            "es_depreciable",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "depreciacion_acumulada",
            "estado",
            "fecha_baja",
            "motivo_baja",
            "es_depreciable",
            "created_at",
            "updated_at",
        ]

    def get_es_depreciable(self, obj):
        return obj.es_depreciable

    def _validar_tenant_fk(self, cuenta, tenant_id, label):
        if cuenta is None:
            return
        if cuenta.tenant_id != tenant_id:
            raise serializers.ValidationError({label: "Pertenece a otro tenant."})

    def validate(self, attrs):
        tenant_id, _ = _tenant_user(self.context)
        for label in (
            "cuenta_activo",
            "cuenta_depreciacion_acumulada",
            "cuenta_gasto_depreciacion",
        ):
            self._validar_tenant_fk(attrs.get(label), tenant_id, label)
        if attrs.get("costo_historico") is not None and attrs["costo_historico"] < 0:
            raise serializers.ValidationError(
                {"costo_historico": "No puede ser negativo."}
            )
        if attrs.get("valor_residual") is not None and attrs["valor_residual"] < 0:
            raise serializers.ValidationError(
                {"valor_residual": "No puede ser negativo."}
            )
        return attrs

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


class DepreciacionMensualSerializer(serializers.ModelSerializer):
    activo_codigo = serializers.CharField(source="activo.codigo", read_only=True)
    activo_nombre = serializers.CharField(source="activo.nombre", read_only=True)
    comprobante_numero = serializers.IntegerField(
        source="asiento_contable.numero", read_only=True,
    )

    class Meta:
        model = DepreciacionMensual
        fields = [
            "id",
            "activo",
            "activo_codigo",
            "activo_nombre",
            "vigencia",
            "mes",
            "valor_depreciacion",
            "valor_acumulado",
            "asiento_contable",
            "comprobante_numero",
            "created_at",
        ]
        read_only_fields = fields


class GenerarDepreciacionSerializer(serializers.Serializer):
    vigencia = serializers.IntegerField()
    mes = serializers.IntegerField(min_value=1, max_value=12)
