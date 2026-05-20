"""
Serializers para Modificaciones Presupuestales
Capa de presentación - Transformación de datos entre API y dominio
"""
from rest_framework import serializers
from decimal import Decimal

from apps.presupuestal.infrastructure.models.detalle_modificacion_model import DetalleModificacionPresupuestal
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.domain.value_objects.estados_modificacion import TipoMovimiento, PresupuestoAfectado


class DetalleModificacionSerializer(serializers.ModelSerializer):
    """
    Serializer para detalles de modificación presupuestal
    Soporta crear rubros nuevos durante modificaciones post-aprobación
    """
    # Campos relacionados (read-only)
    rubro_id = serializers.IntegerField(source='rubro.id', read_only=True)
    rubro_codigo = serializers.CharField(source='rubro.codigo_completo', read_only=True)
    rubro_nombre = serializers.CharField(source='rubro.nombre_cuenta', read_only=True)
    tipo_movimiento_display = serializers.CharField(source='get_tipo_movimiento_display', read_only=True)
    presupuesto_afectado_display = serializers.CharField(source='get_presupuesto_afectado_display', read_only=True)
    
    # Para usar rubro existente con ID
    rubro = serializers.PrimaryKeyRelatedField(
        queryset=RubroPresupuestal.objects.all(),
        write_only=True,
        required=False,
        allow_null=True
    )
    
    # Para crear rubro nuevo con código
    codigo_rubro_nuevo = serializers.CharField(
        write_only=True,
        required=False,
        allow_null=True,
        help_text="Código del rubro a crear (ej: 4.1.01.001). Usar cuando el rubro no existe."
    )
    
    nombre_rubro_nuevo = serializers.CharField(
        write_only=True,
        required=False,
        allow_null=True,
        help_text="Nombre del rubro a crear. Requerido si se proporciona codigo_rubro_nuevo."
    )
    
    nivel_rubro_nuevo = serializers.IntegerField(
        write_only=True,
        required=False,
        allow_null=True,
        help_text="Nivel jerárquico del rubro (1-10). Requerido si se proporciona codigo_rubro_nuevo."
    )
    
    tipo_cuenta_nuevo = serializers.CharField(
        write_only=True,
        required=False,
        allow_null=True,
        help_text="Tipo de cuenta (A=Auxiliar, C=Cuenta Final). Requerido si se proporciona codigo_rubro_nuevo."
    )
    
    class Meta:
        model = DetalleModificacionPresupuestal
        fields = [
            'id',
            'rubro',
            'rubro_id',
            'rubro_codigo',
            'rubro_nombre',
            'codigo_rubro_nuevo',
            'nombre_rubro_nuevo',
            'nivel_rubro_nuevo',
            'tipo_cuenta_nuevo',
            'tipo_movimiento',
            'tipo_movimiento_display',
            'presupuesto_afectado',
            'presupuesto_afectado_display',
            'monto',
            'saldo_anterior',
            'saldo_posterior',
            'justificacion',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']
    
    def validate_monto(self, value):
        """Validar que el monto sea positivo"""
        if value <= 0:
            raise serializers.ValidationError('El monto debe ser mayor a cero')
        return value
    
    def validate(self, data):
        """Validaciones adicionales"""
        # Validar que se proporcione rubro existente O datos para crear nuevo
        tiene_rubro_existente = data.get('rubro') is not None
        tiene_codigo_nuevo = data.get('codigo_rubro_nuevo') is not None
        
        if not tiene_rubro_existente and not tiene_codigo_nuevo:
            raise serializers.ValidationError(
                'Debe proporcionar "rubro" (ID de rubro existente) O "codigo_rubro_nuevo" (para crear rubro nuevo)'
            )
        
        if tiene_rubro_existente and tiene_codigo_nuevo:
            raise serializers.ValidationError(
                'No puede proporcionar ambos "rubro" y "codigo_rubro_nuevo". Use uno u otro.'
            )
        
        # Si se crea rubro nuevo, validar campos requeridos
        if tiene_codigo_nuevo:
            if not data.get('nombre_rubro_nuevo'):
                raise serializers.ValidationError({
                    'nombre_rubro_nuevo': 'Este campo es requerido cuando se crea un rubro nuevo'
                })
            if not data.get('nivel_rubro_nuevo'):
                raise serializers.ValidationError({
                    'nivel_rubro_nuevo': 'Este campo es requerido cuando se crea un rubro nuevo'
                })
            if not data.get('tipo_cuenta_nuevo'):
                raise serializers.ValidationError({
                    'tipo_cuenta_nuevo': 'Este campo es requerido cuando se crea un rubro nuevo (A o C)'
                })
            
            # Validar tipo_movimiento debe ser AUMENTO para rubros nuevos
            if data.get('tipo_movimiento') != TipoMovimiento.AUMENTO:
                raise serializers.ValidationError({
                    'tipo_movimiento': 'Solo se puede crear un rubro nuevo con movimiento de AUMENTO'
                })
            
            # Para rubros nuevos, saldo_anterior debe ser 0
            if data.get('saldo_anterior', Decimal('0')) != Decimal('0'):
                raise serializers.ValidationError({
                    'saldo_anterior': 'El saldo anterior debe ser 0 para rubros nuevos'
                })
        
        # Validar coherencia de saldos
        saldo_anterior = data.get('saldo_anterior', Decimal('0'))
        monto = data.get('monto', Decimal('0'))
        saldo_posterior = data.get('saldo_posterior', Decimal('0'))
        tipo_movimiento = data.get('tipo_movimiento')
        
        if tipo_movimiento == TipoMovimiento.AUMENTO:
            saldo_esperado = saldo_anterior + monto
        elif tipo_movimiento == TipoMovimiento.DISMINUCION:
            saldo_esperado = saldo_anterior - monto
        else:
            saldo_esperado = saldo_posterior
        
        if abs(saldo_posterior - saldo_esperado) > Decimal('0.01'):
            raise serializers.ValidationError(
                f'Saldo posterior inconsistente. Esperado: {saldo_esperado}, Recibido: {saldo_posterior}'
            )
        
        return data
