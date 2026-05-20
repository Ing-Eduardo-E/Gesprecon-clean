from rest_framework import serializers
from ..models import (
    ConceptoFacturacion, Tarifa, Suscriptor,
    Micromedicion, Factura, DetalleFactura, RecaudoComercial,
    ParametrosFacturacion, PeriodoFacturacion, EstadoPeriodo,
    HistorialConsumo, AuditoriaFacturacion, ParametrosFacturacionHistorial
)
from apps.deudores.serializers import DeudorSerializer

class ConceptoFacturacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConceptoFacturacion
        fields = '__all__'

class TarifaSerializer(serializers.ModelSerializer):
    concepto_nombre = serializers.ReadOnlyField(source='concepto.nombre')
    
    class Meta:
        model = Tarifa
        fields = '__all__'

class SuscriptorSerializer(serializers.ModelSerializer):
    deudor_detalle = DeudorSerializer(source='deudor', read_only=True)
    servicios_detalle = ConceptoFacturacionSerializer(source='servicios', many=True, read_only=True)
    
    class Meta:
        model = Suscriptor
        fields = '__all__'

class MicromedicionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Micromedicion
        fields = '__all__'

class DetalleFacturaSerializer(serializers.ModelSerializer):
    concepto_nombre = serializers.ReadOnlyField(source='concepto.nombre')
    
    class Meta:
        model = DetalleFactura
        fields = '__all__'

class FacturaSerializer(serializers.ModelSerializer):
    detalles = DetalleFacturaSerializer(many=True, read_only=True)
    suscriptor_nombre = serializers.ReadOnlyField(source='suscriptor.deudor.nombre_completo')
    
    class Meta:
        model = Factura
        fields = '__all__'

class RecaudoComercialSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecaudoComercial
        fields = '__all__'

class ParametrosFacturacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ParametrosFacturacion
        fields = '__all__'
        read_only_fields = ('created_at', 'updated_at')


# ========== NUEVOS SERIALIZERS - PRELIQUIDACIÓN/LIQUIDACIÓN ==========

class PeriodoFacturacionSerializer(serializers.ModelSerializer):
    """Serializer para PeriodoFacturacion con campos calculados."""
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    vigencia_nombre = serializers.ReadOnlyField(source='vigencia.nombre')
    puede_preliquidar = serializers.ReadOnlyField()
    puede_liquidar = serializers.ReadOnlyField()
    esta_cerrado = serializers.ReadOnlyField()

    class Meta:
        model = PeriodoFacturacion
        fields = '__all__'
        read_only_fields = (
            'created_at', 'created_by', 'fecha_preliquidacion', 'preliquidado_por',
            'fecha_liquidacion', 'liquidado_por', 'fecha_cierre', 'cerrado_por',
            'total_suscriptores', 'total_preliquidado', 'total_liquidado', 'total_recaudado'
        )


class PeriodoFacturacionListSerializer(serializers.ModelSerializer):
    """Serializer ligero para listados de periodos."""
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)

    class Meta:
        model = PeriodoFacturacion
        fields = [
            'id', 'codigo', 'nombre', 'estado', 'estado_display',
            'periodo_consumo_inicio', 'periodo_consumo_fin',
            'fecha_facturacion', 'fecha_vencimiento',
            'total_suscriptores', 'total_preliquidado', 'total_liquidado'
        ]


class HistorialConsumoSerializer(serializers.ModelSerializer):
    """Serializer para HistorialConsumo."""
    suscriptor_nuid = serializers.ReadOnlyField(source='suscriptor.nuid')
    suscriptor_nombre = serializers.ReadOnlyField(source='suscriptor.deudor.nombre_completo')
    periodo_codigo = serializers.ReadOnlyField(source='periodo.codigo')
    periodo_nombre = serializers.ReadOnlyField(source='periodo.nombre')
    factura_numero = serializers.ReadOnlyField(source='factura.numero_factura')

    class Meta:
        model = HistorialConsumo
        fields = '__all__'
        read_only_fields = ('created_at',)


class AuditoriaFacturacionSerializer(serializers.ModelSerializer):
    """Serializer para AuditoriaFacturacion."""
    accion_display = serializers.CharField(source='get_accion_display', read_only=True)
    usuario_username = serializers.ReadOnlyField(source='usuario.username')
    usuario_nombre = serializers.ReadOnlyField(source='usuario.get_full_name')
    factura_numero = serializers.ReadOnlyField(source='factura.numero_factura')

    class Meta:
        model = AuditoriaFacturacion
        fields = '__all__'
        read_only_fields = ('timestamp',)


class ParametrosFacturacionHistorialSerializer(serializers.ModelSerializer):
    """Serializer para historial de versiones de parámetros."""
    empresa_nombre = serializers.ReadOnlyField(source='empresa.nombre')
    created_by_username = serializers.ReadOnlyField(source='created_by.username')

    class Meta:
        model = ParametrosFacturacionHistorial
        fields = '__all__'
        read_only_fields = ('created_at',)


# ========== SERIALIZERS MEJORADOS ==========

class DetalleFacturaEnhancedSerializer(DetalleFacturaSerializer):
    """DetalleFactura con campos de snapshot de tarifa."""
    class Meta(DetalleFacturaSerializer.Meta):
        fields = '__all__'


class FacturaEnhancedSerializer(FacturaSerializer):
    """Factura mejorada con nuevos campos de estado y auditoría."""
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    puede_editarse = serializers.ReadOnlyField()
    puede_liquidar = serializers.ReadOnlyField()
    esta_anulada = serializers.ReadOnlyField()
    periodo_nombre = serializers.ReadOnlyField(source='periodo_facturacion_obj.nombre')
    factura_preliquidacion_numero = serializers.ReadOnlyField(source='factura_preliquidacion.numero_factura')

    # Auditoría
    created_by_username = serializers.ReadOnlyField(source='created_by.username')
    updated_by_username = serializers.ReadOnlyField(source='updated_by.username')
    liquidado_por_username = serializers.ReadOnlyField(source='liquidado_por.username')
    anulado_por_username = serializers.ReadOnlyField(source='anulado_por.username')

    class Meta(FacturaSerializer.Meta):
        fields = '__all__'
        read_only_fields = (
            'created_at', 'updated_at', 'created_by', 'updated_by',
            'fecha_liquidacion', 'liquidado_por', 'fecha_anulacion', 'anulado_por'
        )
