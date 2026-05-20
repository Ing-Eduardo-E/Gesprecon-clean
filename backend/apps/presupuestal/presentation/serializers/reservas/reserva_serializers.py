"""
Serializers para Reservas Presupuestales y Cuentas por Pagar
Basado en Art. 89 del Decreto 111 de 1996
"""
from rest_framework import serializers
from decimal import Decimal

from apps.comun.serializers.fields import NaiveDateField
from apps.presupuestal.infrastructure.models.reservas import (
    ReservaPresupuestal,
    MovimientoReserva,
    TipoReserva,
    EstadoReserva,
    TipoGastoReserva
)


class MovimientoReservaSerializer(serializers.ModelSerializer):
    """Serializer para movimientos de reserva"""
    
    tipo_movimiento_display = serializers.CharField(
        source='get_tipo_movimiento_display',
        read_only=True
    )
    usuario_nombre = serializers.CharField(
        source='usuario.get_full_name',
        read_only=True
    )
    
    class Meta:
        model = MovimientoReserva
        fields = [
            'id',
            'tipo_movimiento',
            'tipo_movimiento_display',
            'valor',
            'observacion',
            'pago_relacionado',
            'fecha',
            'usuario',
            'usuario_nombre'
        ]
        read_only_fields = ['id', 'fecha', 'usuario']


class ReservaPresupuestalListSerializer(serializers.ModelSerializer):
    """Serializer para listado de reservas"""
    
    tipo_reserva_display = serializers.CharField(
        source='get_tipo_reserva_display',
        read_only=True
    )
    tipo_gasto_display = serializers.CharField(
        source='get_tipo_gasto_display',
        read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display',
        read_only=True
    )
    vigencia_origen_anio = serializers.IntegerField(
        source='vigencia_origen.anio',
        read_only=True
    )
    vigencia_ejecucion_anio = serializers.IntegerField(
        source='vigencia_ejecucion.anio',
        read_only=True
    )
    rubro_codigo = serializers.CharField(
        source='rubro.codigo',
        read_only=True
    )
    rubro_nombre = serializers.CharField(
        source='rubro.nombre',
        read_only=True
    )
    valor_pendiente = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        read_only=True
    )
    porcentaje_ejecucion = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True
    )
    esta_vencida = serializers.BooleanField(read_only=True)
    dias_para_vencimiento = serializers.IntegerField(read_only=True)
    
    # Documento origen
    documento_origen = serializers.SerializerMethodField()
    
    class Meta:
        model = ReservaPresupuestal
        fields = [
            'id',
            'numero_reserva',
            'tipo_reserva',
            'tipo_reserva_display',
            'tipo_gasto',
            'tipo_gasto_display',
            'estado',
            'estado_display',
            'vigencia_origen_anio',
            'vigencia_ejecucion_anio',
            'rubro_codigo',
            'rubro_nombre',
            'valor_constituido',
            'valor_ejecutado',
            'valor_cancelado',
            'valor_pendiente',
            'porcentaje_ejecucion',
            'fecha_constitucion',
            'fecha_limite_ejecucion',
            'esta_vencida',
            'dias_para_vencimiento',
            'documento_origen',
            'concepto',
        ]
    
    def get_documento_origen(self, obj):
        """Retorna información del documento origen (RP u OP)"""
        if obj.tipo_reserva == TipoReserva.RESERVA_PRESUPUESTAL and obj.rp_origen:
            return {
                'tipo': 'RP',
                'numero': obj.rp_origen.numero_rp,
                'id': obj.rp_origen.id
            }
        elif obj.tipo_reserva == TipoReserva.CUENTA_POR_PAGAR and obj.op_origen:
            return {
                'tipo': 'OP',
                'numero': obj.op_origen.numero_op,
                'id': obj.op_origen.id
            }
        return None


class ReservaPresupuestalDetailSerializer(serializers.ModelSerializer):
    """Serializer detallado para una reserva"""
    
    tipo_reserva_display = serializers.CharField(
        source='get_tipo_reserva_display',
        read_only=True
    )
    tipo_gasto_display = serializers.CharField(
        source='get_tipo_gasto_display',
        read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display',
        read_only=True
    )
    
    # Vigencias
    vigencia_origen_info = serializers.SerializerMethodField()
    vigencia_ejecucion_info = serializers.SerializerMethodField()
    
    # Rubro
    rubro_info = serializers.SerializerMethodField()
    
    # Documento origen detallado
    documento_origen_detalle = serializers.SerializerMethodField()
    
    # Propiedades calculadas
    valor_pendiente = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        read_only=True
    )
    porcentaje_ejecucion = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True
    )
    esta_vencida = serializers.BooleanField(read_only=True)
    dias_para_vencimiento = serializers.IntegerField(read_only=True)
    
    # Movimientos
    movimientos = MovimientoReservaSerializer(many=True, read_only=True)
    
    # Auditoría
    created_by_nombre = serializers.CharField(
        source='created_by.get_full_name',
        read_only=True
    )
    ejecutado_por_nombre = serializers.CharField(
        source='ejecutado_por.get_full_name',
        read_only=True,
        allow_null=True
    )
    cancelado_por_nombre = serializers.CharField(
        source='cancelado_por.get_full_name',
        read_only=True,
        allow_null=True
    )
    
    class Meta:
        model = ReservaPresupuestal
        fields = [
            'id',
            'numero_reserva',
            'tipo_reserva',
            'tipo_reserva_display',
            'tipo_gasto',
            'tipo_gasto_display',
            'estado',
            'estado_display',
            'empresa',
            'vigencia_origen',
            'vigencia_origen_info',
            'vigencia_ejecucion',
            'vigencia_ejecucion_info',
            'rp_origen',
            'op_origen',
            'documento_origen_detalle',
            'rubro',
            'rubro_info',
            'valor_constituido',
            'valor_ejecutado',
            'valor_cancelado',
            'valor_pendiente',
            'porcentaje_ejecucion',
            'fecha_constitucion',
            'fecha_limite_ejecucion',
            'fecha_ejecucion',
            'fecha_cancelacion',
            'esta_vencida',
            'dias_para_vencimiento',
            'concepto',
            'justificacion_constitucion',
            'observaciones',
            'acto_constitucion',
            'movimientos',
            'created_at',
            'updated_at',
            'created_by',
            'created_by_nombre',
            'ejecutado_por',
            'ejecutado_por_nombre',
            'cancelado_por',
            'cancelado_por_nombre',
        ]
    
    def get_vigencia_origen_info(self, obj):
        return {
            'id': obj.vigencia_origen.id,
            'anio': obj.vigencia_origen.anio,
            'estado': obj.vigencia_origen.estado
        }
    
    def get_vigencia_ejecucion_info(self, obj):
        return {
            'id': obj.vigencia_ejecucion.id,
            'anio': obj.vigencia_ejecucion.anio,
            'estado': obj.vigencia_ejecucion.estado
        }
    
    def get_rubro_info(self, obj):
        return {
            'id': obj.rubro.id,
            'codigo': obj.rubro.codigo,
            'nombre': obj.rubro.nombre,
            'tipo_presupuesto': obj.rubro.tipo_presupuesto
        }
    
    def get_documento_origen_detalle(self, obj):
        if obj.tipo_reserva == TipoReserva.RESERVA_PRESUPUESTAL and obj.rp_origen:
            rp = obj.rp_origen
            return {
                'tipo': 'RP',
                'id': rp.id,
                'numero': rp.numero_rp,
                'objeto': rp.objeto_contrato,
                'beneficiario': str(rp.beneficiario) if rp.beneficiario else None,
                'valor_contrato': str(rp.valor_contrato),
                'estado': rp.estado
            }
        elif obj.tipo_reserva == TipoReserva.CUENTA_POR_PAGAR and obj.op_origen:
            op = obj.op_origen
            return {
                'tipo': 'OP',
                'id': op.id,
                'numero': op.numero_op,
                'concepto': op.concepto,
                'valor_total': str(op.valor_total),
                'estado': op.estado
            }
        return None


class ConstituirReservasSerializer(serializers.Serializer):
    """Serializer para el proceso de constitución masiva de reservas"""
    
    vigencia_cierre_id = serializers.IntegerField(
        help_text='ID de la vigencia fiscal que se cierra'
    )
    vigencia_nueva_id = serializers.IntegerField(
        help_text='ID de la vigencia fiscal donde se ejecutarán las reservas'
    )
    acto_administrativo_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text='ID del acto administrativo que formaliza la constitución'
    )
    fecha_limite = NaiveDateField(
        required=False,
        allow_null=True,
        help_text='Fecha límite de ejecución (por defecto 31/dic de la nueva vigencia)'
    )


class EjecutarReservaSerializer(serializers.Serializer):
    """Serializer para ejecutar (pagar) una reserva"""
    
    valor = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        min_value=Decimal('0.01'),
        help_text='Valor a ejecutar'
    )
    observacion = serializers.CharField(
        required=False,
        allow_blank=True,
        help_text='Observación del pago'
    )
    pago_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text='ID del pago presupuestal relacionado'
    )


class CancelarReservaSerializer(serializers.Serializer):
    """Serializer para cancelar una reserva"""
    
    valor = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        min_value=Decimal('0.01'),
        help_text='Valor a cancelar'
    )
    justificacion = serializers.CharField(
        min_length=10,
        help_text='Justificación de la cancelación (mínimo 10 caracteres)'
    )


class ResumenReservasSerializer(serializers.Serializer):
    """Serializer para resumen de reservas de una vigencia"""
    
    total_reservas = serializers.IntegerField()
    total_cuentas_pagar = serializers.IntegerField()
    valor_reservas = serializers.DecimalField(max_digits=18, decimal_places=2)
    valor_cuentas_pagar = serializers.DecimalField(max_digits=18, decimal_places=2)
    valor_total = serializers.DecimalField(max_digits=18, decimal_places=2)
    
    # Por estado
    constituidas = serializers.IntegerField()
    en_ejecucion = serializers.IntegerField()
    ejecutadas = serializers.IntegerField()
    canceladas = serializers.IntegerField()
    fenecidas = serializers.IntegerField()
    
    # Por tipo de gasto
    funcionamiento = serializers.DecimalField(max_digits=18, decimal_places=2)
    inversion = serializers.DecimalField(max_digits=18, decimal_places=2)
    servicio_deuda = serializers.DecimalField(max_digits=18, decimal_places=2)
    
    # Límites Art. 78
    limite_funcionamiento = serializers.DecimalField(
        max_digits=18, 
        decimal_places=2,
        allow_null=True
    )
    limite_inversion = serializers.DecimalField(
        max_digits=18, 
        decimal_places=2,
        allow_null=True
    )
    cumple_limite_funcionamiento = serializers.BooleanField()
    cumple_limite_inversion = serializers.BooleanField()
