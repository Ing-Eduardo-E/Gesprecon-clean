from rest_framework import serializers
from apps.presupuestal.infrastructure.models.pagos_no_presupuestales.deduccion_model import (
    DeduccionPresupuestal,
)


class DeduccionListSerializer(serializers.ModelSerializer):
    """Serializer compacto para listados de deducciones."""

    tipo_deduccion_display = serializers.CharField(
        source='get_tipo_deduccion_display', read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display', read_only=True
    )
    pago_origen_numero = serializers.ReadOnlyField(
        source='pago_origen.numero_pp'
    )
    beneficiario_destino_nombre = serializers.ReadOnlyField(
        source='beneficiario_destino.nombre_completo'
    )
    numero_orden_pnp = serializers.ReadOnlyField(
        source='pago_no_presupuestal.numero_orden'
    )

    class Meta:
        model = DeduccionPresupuestal
        fields = [
            'id',
            'tipo_deduccion',
            'tipo_deduccion_display',
            'concepto',
            'base_gravable',
            'porcentaje',
            'valor',
            'estado',
            'estado_display',
            'pago_origen_id',
            'pago_origen_numero',
            'beneficiario_destino_id',
            'beneficiario_destino_nombre',
            'pago_no_presupuestal_id',
            'numero_orden_pnp',
            'fecha_causacion',
            'created_at',
        ]


class DeduccionDetailSerializer(serializers.ModelSerializer):
    """Serializer detallado para una deducción individual."""

    tipo_deduccion_display = serializers.CharField(
        source='get_tipo_deduccion_display', read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display', read_only=True
    )
    pago_origen_numero = serializers.ReadOnlyField(
        source='pago_origen.numero_pp'
    )
    obligacion_origen_numero = serializers.ReadOnlyField(
        source='obligacion_origen.numero_op'
    )
    beneficiario_destino_nombre = serializers.ReadOnlyField(
        source='beneficiario_destino.nombre_completo'
    )
    beneficiario_destino_documento = serializers.ReadOnlyField(
        source='beneficiario_destino.identificacion'
    )
    numero_orden_pnp = serializers.ReadOnlyField(
        source='pago_no_presupuestal.numero_orden'
    )

    class Meta:
        model = DeduccionPresupuestal
        fields = [
            'id',
            'empresa_id',
            'vigencia_id',
            'tipo_deduccion',
            'tipo_deduccion_display',
            'concepto',
            'base_gravable',
            'porcentaje',
            'valor',
            'estado',
            'estado_display',
            'pago_origen_id',
            'pago_origen_numero',
            'obligacion_origen_id',
            'obligacion_origen_numero',
            'beneficiario_destino_id',
            'beneficiario_destino_nombre',
            'beneficiario_destino_documento',
            'pago_no_presupuestal_id',
            'numero_orden_pnp',
            'fecha_causacion',
            'created_at',
            'updated_at',
        ]
