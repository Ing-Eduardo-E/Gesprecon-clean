"""Serializers de Empresa + EmpresaDomain."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Empresa, EmpresaDomain


class EmpresaSerializer(serializers.ModelSerializer):
    """Serializer principal de Empresa (tenant).

    Campo derivado `vigencia_actual` calculado en `to_representation`:
    consulta `vigencias.VigenciaFiscal` con estado=ABIERTA dentro del schema
    del tenant. Si se invoca desde el schema public devuelve `None`.
    """

    vigencia_actual = serializers.SerializerMethodField()

    class Meta:
        model = Empresa
        fields = [
            "id",
            "schema_name",
            "nombre",
            "razon_social",
            "nit",
            "tipo",
            "subtipo_entidad",
            "tipo_entidad_presupuestal",
            "departamento",
            "ciudad",
            "direccion",
            "codigo_dane_municipio",
            "email",
            "telefono",
            "representante_legal",
            "cargo_representante",
            "servicios",
            "nuid",
            "nups",
            "logotipo_url",
            "activa",
            "fecha_activacion_licencia",
            "fecha_vencimiento_licencia",
            "dias_licencia",
            "anio_base_vigencia",
            "dias_laborales",
            "tipo_horario",
            "ajustar_pagos_primeros_dias",
            "dia_limite_pago_mes",
            "dia_inicio_rango_pago",
            "dia_fin_rango_pago",
            "created_at",
            "updated_at",
            "vigencia_actual",
        ]
        read_only_fields = ["id", "schema_name", "created_at", "updated_at"]

    @extend_schema_field(
        {
            "type": "object",
            "nullable": True,
            "properties": {
                "id": {"type": "string", "format": "uuid"},
                "anio": {"type": "integer"},
                "estado": {"type": "string"},
            },
        }
    )
    def get_vigencia_actual(self, obj):
        """Vigencia ABIERTA actual de la empresa (sólo accesible desde su schema)."""
        try:
            from vigencias.models import EstadoVigencia, VigenciaFiscal
        except ImportError:
            return None
        try:
            vig = (
                VigenciaFiscal.objects
                .filter(empresa_id=obj.id, estado=EstadoVigencia.ABIERTA)
                .order_by("-anio")
                .first()
            )
        except Exception:
            # Tabla TENANT no existe en este schema (ej. consulta desde public).
            return None
        if not vig:
            return None
        return {"id": str(vig.id), "anio": vig.anio, "estado": vig.estado}


class EmpresaCreateSerializer(EmpresaSerializer):
    """Variante para POST: `schema_name` requerido."""

    schema_name = serializers.CharField(required=True, max_length=63)

    class Meta(EmpresaSerializer.Meta):
        read_only_fields = ["id", "created_at", "updated_at"]


class EmpresaDomainSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmpresaDomain
        fields = ["id", "domain", "tenant", "is_primary"]
        read_only_fields = ["id"]
