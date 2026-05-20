"""Serializers nómina contable (F3.5.f)."""

from __future__ import annotations

from rest_framework import serializers

from common.tenant import tenant_id_from_request, user_id_from_request

from .models import (
    ComprobanteEgresoNomina,
    ComprobantePagoPILA,
    DetalleEgresoNomina,
    DetalleEmpleadoPILA,
    FirmanteComprobanteEgreso,
)


def _tenant_user(context):
    request = context.get("request")
    return tenant_id_from_request(request), user_id_from_request(request)


class DetalleEgresoNominaSerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleEgresoNomina
        fields = [
            "id", "comprobante", "empleado_id", "nombre_empleado",
            "devengado", "deduccion", "aporte_patronal",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class FirmanteComprobanteEgresoSerializer(serializers.ModelSerializer):
    class Meta:
        model = FirmanteComprobanteEgreso
        fields = [
            "id", "comprobante", "nombre", "cargo", "orden_firma",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_comprobante(self, comprobante):
        tenant_id, _ = _tenant_user(self.context)
        if comprobante.tenant_id != tenant_id:
            raise serializers.ValidationError("Pertenece a otro tenant.")
        return comprobante

    def create(self, validated_data):
        tenant_id, user_id = _tenant_user(self.context)
        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = user_id
        validated_data["updated_by"] = user_id
        return super().create(validated_data)


class ComprobanteEgresoNominaSerializer(serializers.ModelSerializer):
    detalles = DetalleEgresoNominaSerializer(many=True, read_only=True)
    firmantes = FirmanteComprobanteEgresoSerializer(many=True, read_only=True)
    comprobante_contable_numero = serializers.IntegerField(
        source="comprobante_contable.numero", read_only=True,
    )

    class Meta:
        model = ComprobanteEgresoNomina
        fields = [
            "id", "tipo", "periodo_nomina_id", "fecha_pago",
            "vigencia", "mes",
            "total_devengado", "total_deducciones",
            "total_aportes_patronales", "total_pagar",
            "comprobante_contable", "comprobante_contable_numero",
            "snapshot_periodo",
            "detalles", "firmantes",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "vigencia", "mes", "comprobante_contable",
            "comprobante_contable_numero", "snapshot_periodo",
            "created_at", "updated_at",
        ]

    def create(self, validated_data):
        tenant_id, user_id = _tenant_user(self.context)
        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = user_id
        validated_data["updated_by"] = user_id
        validated_data.setdefault("vigencia", validated_data["fecha_pago"].year)
        validated_data.setdefault("mes", validated_data["fecha_pago"].month)
        return super().create(validated_data)


class DetalleEmpleadoPILASerializer(serializers.ModelSerializer):
    class Meta:
        model = DetalleEmpleadoPILA
        fields = [
            "id", "comprobante_pila", "empleado_id",
            "ibc", "salud", "pension", "arl", "parafiscales",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class ComprobantePagoPILASerializer(serializers.ModelSerializer):
    detalles = DetalleEmpleadoPILASerializer(many=True, read_only=True)
    comprobante_contable_numero = serializers.IntegerField(
        source="comprobante_contable.numero", read_only=True,
    )

    class Meta:
        model = ComprobantePagoPILA
        fields = [
            "id", "periodo_nomina_id", "fecha_pago",
            "vigencia", "mes",
            "total_ibc", "total_aportes",
            "comprobante_contable", "comprobante_contable_numero",
            "snapshot_periodo",
            "detalles",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "vigencia", "mes", "comprobante_contable",
            "comprobante_contable_numero", "snapshot_periodo",
            "created_at", "updated_at",
        ]

    def create(self, validated_data):
        tenant_id, user_id = _tenant_user(self.context)
        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = user_id
        validated_data["updated_by"] = user_id
        validated_data.setdefault("vigencia", validated_data["fecha_pago"].year)
        validated_data.setdefault("mes", validated_data["fecha_pago"].month)
        return super().create(validated_data)
