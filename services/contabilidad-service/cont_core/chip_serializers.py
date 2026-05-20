"""Serializers CHIP / BDME / ECIC (F3.5.h)."""

from __future__ import annotations

from rest_framework import serializers

from common.tenant import tenant_id_from_request, user_id_from_request

from .models import (
    CalendarioReportes,
    CambioRelevanteCGN,
    DeudorMorosoBDME,
    EvaluacionECIC,
    ReporteGenerado,
)


def _tenant_user(context):
    request = context.get("request")
    return tenant_id_from_request(request), user_id_from_request(request)


class _BaseChipSerializer(serializers.ModelSerializer):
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


class DeudorMorosoBDMESerializer(_BaseChipSerializer):
    class Meta:
        model = DeudorMorosoBDME
        fields = [
            "id", "tercero_id", "nombre_tercero", "identificacion",
            "valor_mora", "dias_vencidos", "supera_umbral",
            "vigencia", "mes",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class EvaluacionECICSerializer(_BaseChipSerializer):
    class Meta:
        model = EvaluacionECIC
        fields = [
            "id", "vigencia", "respuestas",
            "puntaje_total", "valoracion_cualitativa",
            "observaciones",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "puntaje_total", "valoracion_cualitativa",
            "created_at", "updated_at",
        ]


class CambioRelevanteCGNSerializer(_BaseChipSerializer):
    class Meta:
        model = CambioRelevanteCGN
        fields = [
            "id", "vigencia", "descripcion", "justificacion", "fecha",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class ReporteGeneradoSerializer(_BaseChipSerializer):
    class Meta:
        model = ReporteGenerado
        fields = [
            "id", "tipo_reporte", "vigencia", "mes",
            "estado", "archivo", "hash_contenido", "payload",
            "generado_at", "enviado_at", "respuesta_cgn",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "estado", "archivo", "hash_contenido", "payload",
            "generado_at", "enviado_at",
            "created_at", "updated_at",
        ]


class CalendarioReportesSerializer(_BaseChipSerializer):
    class Meta:
        model = CalendarioReportes
        fields = [
            "id", "tipo_reporte", "vigencia", "mes",
            "fecha_vencimiento", "notas",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class EstadoReporteSerializer(serializers.Serializer):
    estado = serializers.CharField()
    respuesta = serializers.CharField(required=False, allow_blank=True)
