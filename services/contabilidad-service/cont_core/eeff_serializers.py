"""Serializers de Estados Financieros (F3.5.d)."""

from __future__ import annotations

from rest_framework import serializers

from common.tenant import tenant_id_from_request, user_id_from_request

from .models import (
    NotaEstadosFinancieros,
    ParametrizacionEntidad,
    PlanCuentas,
    PoliticaContable,
)


def _tenant_user(context):
    request = context.get("request")
    return tenant_id_from_request(request), user_id_from_request(request)


class ParametrizacionEntidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParametrizacionEntidad
        fields = [
            "id",
            "razon_social",
            "nit",
            "codigo_entidad_cgn",
            "marco_normativo",
            "moneda_funcional",
            "periodo_contable_meses",
            "cuenta_resultado_ejercicio",
            "activa",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_cuenta_resultado_ejercicio(self, cuenta):
        if cuenta is None:
            return cuenta
        tenant_id, _ = _tenant_user(self.context)
        if cuenta.tenant_id != tenant_id:
            raise serializers.ValidationError("La cuenta pertenece a otro tenant.")
        return cuenta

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


class PoliticaContableSerializer(serializers.ModelSerializer):
    cuentas_afectadas = serializers.PrimaryKeyRelatedField(
        many=True, queryset=PlanCuentas.objects.all(), required=False,
    )

    class Meta:
        model = PoliticaContable
        fields = [
            "id",
            "codigo",
            "titulo",
            "contenido",
            "referencia_normativa",
            "cuentas_afectadas",
            "vigente_desde",
            "vigente_hasta",
            "activa",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_cuentas_afectadas(self, cuentas):
        tenant_id, _ = _tenant_user(self.context)
        for c in cuentas:
            if c.tenant_id != tenant_id:
                raise serializers.ValidationError(
                    f"Cuenta {c.codigo} pertenece a otro tenant."
                )
        return cuentas

    def create(self, validated_data):
        tenant_id, user_id = _tenant_user(self.context)
        cuentas = validated_data.pop("cuentas_afectadas", [])
        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = user_id
        validated_data["updated_by"] = user_id
        instance = super().create(validated_data)
        if cuentas:
            instance.cuentas_afectadas.set(cuentas)
        return instance

    def update(self, instance, validated_data):
        _, user_id = _tenant_user(self.context)
        cuentas = validated_data.pop("cuentas_afectadas", None)
        validated_data["updated_by"] = user_id
        instance = super().update(instance, validated_data)
        if cuentas is not None:
            instance.cuentas_afectadas.set(cuentas)
        return instance


class NotaEstadosFinancierosSerializer(serializers.ModelSerializer):
    cuentas_referenciadas = serializers.PrimaryKeyRelatedField(
        many=True, queryset=PlanCuentas.objects.all(), required=False,
    )

    class Meta:
        model = NotaEstadosFinancieros
        fields = [
            "id",
            "numero",
            "titulo",
            "contenido",
            "tipo",
            "tipo_estado_financiero",
            "vigencia",
            "padre",
            "cuentas_referenciadas",
            "politica",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        tenant_id, _ = _tenant_user(self.context)
        padre = attrs.get("padre") or getattr(self.instance, "padre", None)
        if padre is not None:
            if padre.tenant_id != tenant_id:
                raise serializers.ValidationError(
                    {"padre": "Pertenece a otro tenant."}
                )
            vigencia = attrs.get("vigencia", getattr(self.instance, "vigencia", None))
            if vigencia and padre.vigencia != vigencia:
                raise serializers.ValidationError(
                    {"padre": "La nota padre debe ser de la misma vigencia."}
                )
        politica = attrs.get("politica") or getattr(self.instance, "politica", None)
        if politica is not None and politica.tenant_id != tenant_id:
            raise serializers.ValidationError(
                {"politica": "Pertenece a otro tenant."}
            )
        return attrs

    def validate_cuentas_referenciadas(self, cuentas):
        tenant_id, _ = _tenant_user(self.context)
        for c in cuentas:
            if c.tenant_id != tenant_id:
                raise serializers.ValidationError(
                    f"Cuenta {c.codigo} pertenece a otro tenant."
                )
        return cuentas

    def create(self, validated_data):
        tenant_id, user_id = _tenant_user(self.context)
        cuentas = validated_data.pop("cuentas_referenciadas", [])
        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = user_id
        validated_data["updated_by"] = user_id
        instance = super().create(validated_data)
        if cuentas:
            instance.cuentas_referenciadas.set(cuentas)
        return instance

    def update(self, instance, validated_data):
        _, user_id = _tenant_user(self.context)
        cuentas = validated_data.pop("cuentas_referenciadas", None)
        validated_data["updated_by"] = user_id
        instance = super().update(instance, validated_data)
        if cuentas is not None:
            instance.cuentas_referenciadas.set(cuentas)
        return instance
