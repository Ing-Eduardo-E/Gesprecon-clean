"""Serializers para DRXC - Documento de Recaudo por Clasificar (DRXC-YYYY-NNNN)
Sincronizado con frontend types: drxc.types.ts
"""
from decimal import Decimal
from rest_framework import serializers
from apps.presupuestal.infrastructure.models.ingresos.drxc_model import (
    DocumentoRecaudoPorClasificar,
    ClasificacionDRXC,
    EstadoDRXC,
)


class ClasificacionDRXCSerializer(serializers.ModelSerializer):
    """Serializer para clasificaciones dentro de un DRXC"""

    rubro_codigo = serializers.CharField(
        source="rubro_ingreso.codigo_completo", read_only=True
    )
    rubro_nombre = serializers.CharField(
        source="rubro_ingreso.nombre_cuenta", read_only=True
    )
    reconocimiento_numero = serializers.CharField(
        source="ingreso_reconocido.numero_reconocimiento",
        read_only=True,
        default=None,
    )
    recaudo_numero = serializers.CharField(
        source="ingreso_recaudado.numero_recaudo",
        read_only=True,
        default=None,
    )
    clasificado_por_nombre = serializers.CharField(
        source="clasificado_por.get_full_name", read_only=True
    )

    class Meta:
        model = ClasificacionDRXC
        fields = [
            "id",
            "drxc",
            "rubro_ingreso",
            "rubro_codigo",
            "rubro_nombre",
            "ingreso_reconocido",
            "reconocimiento_numero",
            "ingreso_recaudado",
            "recaudo_numero",
            "valor",
            "observaciones",
            "clasificado_por",
            "clasificado_por_nombre",
            "fecha_clasificacion",
        ]
        read_only_fields = ["id", "drxc", "clasificado_por", "fecha_clasificacion"]


class DRXCListSerializer(serializers.ModelSerializer):
    """Serializer para listar DRXC"""

    vigencia_anio = serializers.IntegerField(source="vigencia.anio", read_only=True)
    empresa_nombre = serializers.CharField(source="empresa.nombre", read_only=True)
    registrado_por_nombre = serializers.CharField(
        source="registrado_por.get_full_name", read_only=True
    )
    estado_display = serializers.CharField(
        source="get_estado_display", read_only=True
    )
    origen_recaudo_display = serializers.CharField(
        source="get_origen_recaudo_display", read_only=True
    )
    total_clasificaciones = serializers.SerializerMethodField()
    puede_clasificarse = serializers.SerializerMethodField()
    puede_anularse = serializers.SerializerMethodField()

    class Meta:
        model = DocumentoRecaudoPorClasificar
        fields = [
            "id",
            "numero_drxc",
            "fecha_recaudo",
            "fecha_registro",
            "vigencia",
            "vigencia_anio",
            "empresa_nombre",
            "valor_total",
            "valor_clasificado",
            "valor_pendiente",
            "estado",
            "estado_display",
            "origen_recaudo",
            "origen_recaudo_display",
            "referencia_bancaria",
            "cuenta_bancaria",
            "entidad_bancaria",
            "tercero_nombre",
            "tercero_identificacion",
            "concepto",
            "registrado_por_nombre",
            "total_clasificaciones",
            "puede_clasificarse",
            "puede_anularse",
            "created_at",
        ]

    def get_total_clasificaciones(self, obj):
        return obj.clasificaciones.count()

    def get_puede_clasificarse(self, obj):
        return obj.estado in (EstadoDRXC.PENDIENTE, EstadoDRXC.CLASIFICADO_PARCIAL)

    def get_puede_anularse(self, obj):
        return (
            obj.estado != EstadoDRXC.ANULADO
            and obj.valor_clasificado == Decimal("0.00")
        )


class DRXCDetailSerializer(serializers.ModelSerializer):
    """Serializer detallado con clasificaciones nested"""

    vigencia_anio = serializers.IntegerField(source="vigencia.anio", read_only=True)
    empresa_nombre = serializers.CharField(source="empresa.nombre", read_only=True)
    registrado_por_nombre = serializers.CharField(
        source="registrado_por.get_full_name", read_only=True
    )
    estado_display = serializers.CharField(
        source="get_estado_display", read_only=True
    )
    origen_recaudo_display = serializers.CharField(
        source="get_origen_recaudo_display", read_only=True
    )
    clasificaciones = ClasificacionDRXCSerializer(many=True, read_only=True)
    puede_clasificarse = serializers.SerializerMethodField()
    puede_anularse = serializers.SerializerMethodField()

    class Meta:
        model = DocumentoRecaudoPorClasificar
        fields = [
            "id",
            "numero_drxc",
            "fecha_recaudo",
            "fecha_registro",
            "vigencia",
            "vigencia_anio",
            "empresa_nombre",
            "valor_total",
            "valor_clasificado",
            "valor_pendiente",
            "estado",
            "estado_display",
            "origen_recaudo",
            "origen_recaudo_display",
            "referencia_bancaria",
            "cuenta_bancaria",
            "entidad_bancaria",
            "tercero_nombre",
            "tercero_identificacion",
            "concepto",
            "observaciones",
            "registrado_por",
            "registrado_por_nombre",
            "clasificaciones",
            "puede_clasificarse",
            "puede_anularse",
            "created_at",
            "updated_at",
        ]

    def get_puede_clasificarse(self, obj):
        return obj.estado in (EstadoDRXC.PENDIENTE, EstadoDRXC.CLASIFICADO_PARCIAL)

    def get_puede_anularse(self, obj):
        return (
            obj.estado != EstadoDRXC.ANULADO
            and obj.valor_clasificado == Decimal("0.00")
        )


class DRXCCreateSerializer(serializers.Serializer):
    """Serializer para crear un nuevo DRXC"""

    fecha_recaudo = serializers.DateField()
    valor_total = serializers.DecimalField(
        max_digits=20, decimal_places=2, min_value=Decimal("0.01")
    )
    origen_recaudo = serializers.ChoiceField(
        choices=[c[0] for c in DocumentoRecaudoPorClasificar._meta.get_field("origen_recaudo").choices]
    )
    referencia_bancaria = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )
    cuenta_bancaria = serializers.CharField(
        max_length=50, required=False, allow_blank=True, default=""
    )
    entidad_bancaria = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )
    tercero_nombre = serializers.CharField(
        max_length=200, required=False, allow_blank=True, default=""
    )
    tercero_identificacion = serializers.CharField(
        max_length=20, required=False, allow_blank=True, default=""
    )
    concepto = serializers.CharField(
        required=False, allow_blank=True, default=""
    )
    observaciones = serializers.CharField(
        required=False, allow_blank=True, default=""
    )


class ClasificarDRXCSerializer(serializers.Serializer):
    """Serializer para la acción de clasificar un DRXC"""

    rubro_ingreso_id = serializers.IntegerField()
    ingreso_reconocido_id = serializers.IntegerField(required=False, allow_null=True)
    valor = serializers.DecimalField(
        max_digits=20, decimal_places=2, min_value=Decimal("0.01")
    )
    observaciones = serializers.CharField(
        required=False, allow_blank=True, default=""
    )


class AnularDRXCSerializer(serializers.Serializer):
    """Serializer para la acción de anular un DRXC"""

    motivo = serializers.CharField(required=False, allow_blank=True, default="")
