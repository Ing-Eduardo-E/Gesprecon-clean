"""Serializers de configuración (TENANT)."""

from __future__ import annotations

from rest_framework import serializers

from .models import (
    ConfiguracionDiasLaboralesHistorial,
    FestivoEmpresa,
    ResponsableRolDocumento,
    ResponsableSistema,
)


class FestivoEmpresaSerializer(serializers.ModelSerializer):
    class Meta:
        model = FestivoEmpresa
        fields = [
            "id",
            "empresa",
            "fecha",
            "nombre",
            "descripcion",
            "es_recurrente",
            "activo",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class ConfiguracionDiasLaboralesHistorialSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConfiguracionDiasLaboralesHistorial
        fields = [
            "id",
            "empresa",
            "tipo_horario",
            "dias_laborales",
            "ajustar_pagos_primeros_dias",
            "dia_limite_pago_mes",
            "dia_inicio_rango_pago",
            "dia_fin_rango_pago",
            "fecha_inicio_vigencia",
            "fecha_fin_vigencia",
            "activo",
            "motivo_cambio",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class ResponsableRolDocumentoInlineSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResponsableRolDocumento
        fields = ["id", "tipo_documento", "rol", "orden"]
        read_only_fields = ["id"]


class ResponsableSistemaSerializer(serializers.ModelSerializer):
    roles_documento = ResponsableRolDocumentoInlineSerializer(many=True, read_only=True)
    contrato_ops_vigente = serializers.BooleanField(read_only=True)

    class Meta:
        model = ResponsableSistema
        fields = [
            "id",
            "empresa",
            "tipo_responsable",
            "tipo_vinculo",
            "beneficiario_id",
            "nombre_manual",
            "cargo_manual",
            "numero_tarjeta_profesional",
            "numero_contrato_ops",
            "fecha_inicio_ops",
            "fecha_fin_ops",
            "es_activo",
            "orden_visualizacion",
            "observaciones",
            "contrato_ops_vigente",
            "roles_documento",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, data):
        if not data.get("beneficiario_id") and not data.get("nombre_manual"):
            raise serializers.ValidationError(
                "Debe especificar `beneficiario_id` (UUID cross-servicio) o `nombre_manual`."
            )
        fini = data.get("fecha_inicio_ops")
        ffin = data.get("fecha_fin_ops")
        if fini and ffin and fini > ffin:
            raise serializers.ValidationError("`fecha_inicio_ops` no puede ser posterior a `fecha_fin_ops`.")
        return data


class ResponsableRolDocumentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResponsableRolDocumento
        fields = ["id", "responsable", "tipo_documento", "rol", "orden"]
        read_only_fields = ["id"]
