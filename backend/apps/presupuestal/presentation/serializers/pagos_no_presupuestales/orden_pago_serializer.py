from rest_framework import serializers
from apps.presupuestal.infrastructure.models.pagos_no_presupuestales.orden_pago_no_presupuestal_model import (
    OrdenPagoNoPresupuestal,
)
from apps.presupuestal.presentation.serializers.pagos_no_presupuestales.deduccion_serializer import (
    DeduccionListSerializer,
)


class OrdenPagoNPListSerializer(serializers.ModelSerializer):
    """Serializer compacto para listados de Órdenes de Pago No Presupuestal."""

    tipo_deduccion_display = serializers.CharField(
        source='get_tipo_deduccion_display', read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display', read_only=True
    )
    beneficiario_nombre = serializers.ReadOnlyField(
        source='beneficiario.nombre_completo'
    )
    beneficiario_documento = serializers.ReadOnlyField(
        source='beneficiario.identificacion'
    )
    elaborado_por_nombre = serializers.SerializerMethodField()
    cantidad_deducciones = serializers.IntegerField(
        source='deducciones.count', read_only=True
    )

    class Meta:
        model = OrdenPagoNoPresupuestal
        fields = [
            'id',
            'numero_orden',
            'fecha_orden',
            'fecha_pago',
            'beneficiario_id',
            'beneficiario_nombre',
            'beneficiario_documento',
            'tipo_deduccion',
            'tipo_deduccion_display',
            'valor_total',
            'estado',
            'estado_display',
            'medio_pago',
            'numero_comprobante',
            'elaborado_por_nombre',
            'cantidad_deducciones',
            'created_at',
        ]

    def get_elaborado_por_nombre(self, obj):
        return obj.elaborado_por.get_full_name() if obj.elaborado_por else ''


class OrdenPagoNPDetailSerializer(serializers.ModelSerializer):
    """Serializer detallado con deducciones incluidas."""

    tipo_deduccion_display = serializers.CharField(
        source='get_tipo_deduccion_display', read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display', read_only=True
    )
    beneficiario_nombre = serializers.ReadOnlyField(
        source='beneficiario.nombre_completo'
    )
    beneficiario_documento = serializers.ReadOnlyField(
        source='beneficiario.identificacion'
    )
    elaborado_por_nombre = serializers.SerializerMethodField()
    pagado_por_nombre = serializers.SerializerMethodField()
    deducciones = DeduccionListSerializer(many=True, read_only=True)

    # Indicadores para frontend
    puede_pagarse = serializers.SerializerMethodField()
    puede_anularse = serializers.SerializerMethodField()

    class Meta:
        model = OrdenPagoNoPresupuestal
        fields = [
            'id',
            'numero_orden',
            'fecha_orden',
            'fecha_pago',
            'beneficiario_id',
            'beneficiario_nombre',
            'beneficiario_documento',
            'tipo_deduccion',
            'tipo_deduccion_display',
            'valor_total',
            'estado',
            'estado_display',
            'medio_pago',
            'numero_comprobante',
            'cuenta_bancaria_destino',
            'banco_destino',
            'observaciones',
            'elaborado_por_nombre',
            'pagado_por_nombre',
            'deducciones',
            'puede_pagarse',
            'puede_anularse',
            'created_at',
            'updated_at',
        ]

    def get_elaborado_por_nombre(self, obj):
        return obj.elaborado_por.get_full_name() if obj.elaborado_por else ''

    def get_pagado_por_nombre(self, obj):
        return obj.pagado_por.get_full_name() if obj.pagado_por else ''

    def get_puede_pagarse(self, obj):
        return obj.estado == 'PENDIENTE'

    def get_puede_anularse(self, obj):
        return obj.estado in ('PENDIENTE', 'PAGADO')


class OrdenPagoNPCreateSerializer(serializers.Serializer):
    """Serializer para crear una Orden de Pago No Presupuestal desde deducciones."""

    deduccion_ids = serializers.ListField(
        child=serializers.IntegerField(),
        min_length=1,
        help_text='IDs de deducciones a agrupar en esta orden',
    )
    medio_pago = serializers.ChoiceField(
        choices=[('TRANSFERENCIA', 'Transferencia'), ('CHEQUE', 'Cheque'), ('CONSIGNACION', 'Consignación')],
        default='TRANSFERENCIA',
    )
    cuenta_bancaria_destino = serializers.CharField(
        max_length=50, required=False, default='',
    )
    banco_destino = serializers.CharField(
        max_length=100, required=False, default='',
    )
    observaciones = serializers.CharField(
        required=False, default='',
    )


class PagarOrdenSerializer(serializers.Serializer):
    """Serializer para confirmar el pago de una orden."""

    numero_comprobante = serializers.CharField(
        max_length=50, required=False, default='',
    )
