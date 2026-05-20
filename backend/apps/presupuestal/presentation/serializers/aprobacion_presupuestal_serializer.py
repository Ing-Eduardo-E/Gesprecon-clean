"""
Serializers para Aprobaciones Presupuestales
"""
from rest_framework import serializers
from ...infrastructure.models.aprobacion_presupuestal import AprobacionPresupuestalInicial
from ...domain.value_objects.tipos_presupuestales import TipoPresupuesto, EstadoAprobacion


class AprobacionPresupuestalSerializer(serializers.ModelSerializer):
    """Serializer para mostrar información de aprobaciones"""
    empresa_nombre = serializers.CharField(source='empresa.nombre', read_only=True)
    
    class Meta:
        model = AprobacionPresupuestalInicial
        fields = [
            'id',
            'empresa',
            'empresa_nombre',
            'vigencia_fiscal',
            'tipo_presupuesto',
            'estado',
            'fecha_aprobacion',
            'aprobado_por',
            'observaciones',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AprobarPresupuestoSerializer(serializers.Serializer):
    """Serializer para aprobar/desaprobar presupuestos"""
    empresa_id = serializers.IntegerField(required=True)
    vigencia = serializers.IntegerField(required=True, min_value=2000, max_value=2100)
    tipo_presupuesto = serializers.ChoiceField(
        choices=[TipoPresupuesto.INGRESO, TipoPresupuesto.GASTO],
        required=True
    )
    usuario = serializers.CharField(required=False, allow_blank=True)
    observaciones = serializers.CharField(required=False, allow_blank=True)
