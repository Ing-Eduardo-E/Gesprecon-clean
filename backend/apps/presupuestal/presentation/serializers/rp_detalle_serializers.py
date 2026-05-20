"""
Serializers para detalles de RP
"""
from rest_framework import serializers
from apps.presupuestal.models import RPDetalleCDP, RPDetalleRubro
from apps.presupuestal.presentation.serializers.rubro_serializer import RubroPresupuestalSerializer


class RPDetalleCDPSerializer(serializers.ModelSerializer):
    """Serializer para el detalle RP-CDP"""
    cdp_numero = serializers.CharField(source='cdp.numero_cdp', read_only=True)
    cdp_objeto = serializers.CharField(source='cdp.objeto_gasto', read_only=True)
    cdp_fecha = serializers.DateTimeField(source='cdp.fecha_elaboracion', read_only=True)
    
    class Meta:
        model = RPDetalleCDP
        fields = [
            'id',
            'cdp',
            'cdp_numero',
            'cdp_objeto',
            'cdp_fecha',
            'valor_cdp_original',
            'valor_utilizado',
            'valor_liberado',
            'porcentaje_utilizacion',
            'observaciones'
        ]
        read_only_fields = ['porcentaje_utilizacion']


class RPDetalleRubroSerializer(serializers.ModelSerializer):
    """Serializer para el detalle de rubros en RP"""
    rubro_codigo = serializers.CharField(source='rubro.codigo', read_only=True)
    rubro_nombre = serializers.CharField(source='rubro.descripcion', read_only=True)
    rubro_codigo_completo = serializers.CharField(source='rubro.codigo_completo', read_only=True)
    
    class Meta:
        model = RPDetalleRubro
        fields = [
            'id',
            'rubro',
            'rubro_codigo',
            'rubro_nombre',
            'rubro_codigo_completo',
            'valor_cdp_original',
            'valor_rp_comprometido',
            'valor_liberado',
            'porcentaje_rp'
        ]
        read_only_fields = ['porcentaje_rp']
