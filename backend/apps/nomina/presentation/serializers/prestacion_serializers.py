"""
SERIALIZERS: Prestaciones Sociales
Serializers para la gestión de prestaciones (Decreto 1045/1978)
Adaptados a la estructura actual de modelos.
"""

from apps.comun.serializers.fields import NaiveDateField
from apps.nomina.infrastructure.models.prestaciones import (
    ControlVacaciones,
    DetalleCalculoPrestacion,
    LiquidacionPrestaciones,
    PrestacionesSociales,
    SolicitudVacaciones,
)
from rest_framework import serializers

# ============================================
# SERIALIZERS: Prestaciones Sociales (Acumulados)
# ============================================

class PrestacionSocialSerializer(serializers.ModelSerializer):
    """Serializer para prestaciones sociales acumuladas"""
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True
    )

    class Meta:
        model = PrestacionesSociales
        fields = [
            'id', 'empleado_id', 'empleado_nombre', 'anio',
            'cesantias_acumuladas', 'intereses_cesantias_acumulados',
            'prima_junio_acumulada', 'prima_diciembre_acumulada',
            'dias_vacaciones_acumulados', 'vacaciones_acumuladas',
            'prima_vacaciones_acumulada',
            'fecha_ultimo_pago_cesantias', 'fecha_ultimo_pago_prima',
            'fecha_ultimo_pago_vacaciones',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class PrestacionSocialCalculoSerializer(serializers.Serializer):
    """Serializer para solicitar cálculo de prestaciones"""
    tipo_prestacion = serializers.ChoiceField(choices=[
        ('PRIMA', 'Prima de Servicios'),
        ('CESANTIAS', 'Cesantías'),
        ('INTERESES_CESANTIAS', 'Intereses sobre Cesantías'),
        ('VACACIONES', 'Vacaciones'),
        ('BONIFICACION', 'Bonificación por Servicios'),
    ])
    anio = serializers.IntegerField(min_value=2020, max_value=2100)
    semestre = serializers.IntegerField(
        min_value=1, max_value=2,
        required=False,
        help_text='Requerido para Prima de Servicios (1=Junio, 2=Diciembre)'
    )
    fecha_corte = NaiveDateField(
        required=False,
        help_text='Fecha de corte para el cálculo'
    )


# ============================================
# SERIALIZERS: Cálculos de Prestaciones
# ============================================

class DetalleLiquidacionPrestacionSerializer(serializers.ModelSerializer):
    """Serializer para detalle de cálculo de prestaciones"""
    factor_nombre = serializers.CharField(source='factor.nombre', read_only=True)

    class Meta:
        model = DetalleCalculoPrestacion
        fields = [
            'id', 'factor_id', 'factor_nombre',
            'valor', 'porcentaje_aplicado', 'valor_aplicado',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']


# ============================================
# SERIALIZERS: Liquidación de Prestaciones
# ============================================

class LiquidacionPrestacionesListSerializer(serializers.ModelSerializer):
    """Serializer para listar liquidaciones de prestaciones"""
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True
    )
    empleado_documento = serializers.CharField(
        source='empleado.beneficiario.numero_identificacion',
        read_only=True
    )
    tipo_nombre = serializers.CharField(
        source='get_tipo_display',
        read_only=True
    )

    class Meta:
        model = LiquidacionPrestaciones
        fields = [
            'id', 'empleado_id', 'empleado_nombre', 'empleado_documento',
            'tipo', 'tipo_nombre', 'tipo_ajuste',
            'fecha_inicio', 'fecha_fin', 'fecha_liquidacion', 'fecha_procesamiento',
            # Valores prestacionales
            'cesantias', 'intereses_cesantias',
            'prima_servicios', 'prima_navidad',
            'prima_vacaciones', 'vacaciones',
            'bonificacion_recreacion', 'bonificacion_servicios',
            # Totales
            'total_bruto', 'deducciones', 'total_neto',
            'estado', 'motivo_retiro', 'created_at',
        ]


class LiquidacionPrestacionesDetailSerializer(serializers.ModelSerializer):
    """Serializer para detalle completo de liquidación de prestaciones"""
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True
    )
    empleado_documento = serializers.CharField(
        source='empleado.beneficiario.numero_identificacion',
        read_only=True
    )
    tipo_nombre = serializers.CharField(
        source='get_tipo_display',
        read_only=True
    )

    class Meta:
        model = LiquidacionPrestaciones
        fields = [
            'id', 'empresa_id', 'empleado_id', 'empleado_nombre', 'empleado_documento',
            'tipo', 'tipo_nombre', 'tipo_ajuste',
            'fecha_inicio', 'fecha_fin', 'fecha_liquidacion', 'fecha_procesamiento',
            'motivo_retiro',
            # Valores detallados
            'cesantias', 'intereses_cesantias',
            'prima_servicios', 'prima_navidad',
            'prima_vacaciones', 'vacaciones',
            'bonificacion_recreacion', 'bonificacion_servicios',
            # Totales
            'total_bruto', 'deducciones', 'total_neto',
            # Estado y trazabilidad
            'estado', 'observaciones',
            'liquidacion_origen_id',
            'desglose_calculo',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class LiquidacionPrestacionesCreateSerializer(serializers.Serializer):
    """Serializer para crear o simular liquidación de prestaciones individuales"""
    empleado_id = serializers.IntegerField()
    tipo_liquidacion = serializers.ChoiceField(choices=[
        ('por_periodo_activo', 'Pago por Periodo (Activo)'),
        ('definitiva', 'Liquidación Definitiva (Retiro)'),
        ('parcial', 'Liquidación Parcial'),
        ('retiro', 'Liquidación por Retiro'),
    ])
    fecha_corte = NaiveDateField(
        required=False,
        help_text='Requerido para liquidación por_periodo_activo'
    )
    fecha_retiro = NaiveDateField(
        required=False,
        help_text='Requerido para liquidación definitiva o por retiro'
    )
    motivo_retiro = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
    )
    # Opciones de inclusión
    incluir_prima_vacaciones = serializers.BooleanField(default=True)
    incluir_bonificacion_servicios = serializers.BooleanField(default=True)
    incluir_bonificacion_recreacion = serializers.BooleanField(default=True)
    incluir_vacaciones = serializers.BooleanField(default=True)
    indemnizar_vacaciones = serializers.BooleanField(default=False)
    incluir_prima_servicios = serializers.BooleanField(default=True)
    incluir_prima_navidad = serializers.BooleanField(default=True)
    incluir_cesantias = serializers.BooleanField(default=True)
    incluir_intereses_cesantias = serializers.BooleanField(default=True)
    observaciones = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True
    )

    def validate(self, data):
        tipo = data.get('tipo_liquidacion')
        if tipo == 'por_periodo_activo':
            if not data.get('fecha_corte'):
                raise serializers.ValidationError({
                    'fecha_corte': 'Fecha de corte requerida para liquidación por período activo'
                })
        elif tipo in ('definitiva', 'retiro'):
            if not data.get('fecha_retiro'):
                raise serializers.ValidationError({
                    'fecha_retiro': 'Fecha de retiro requerida para liquidación definitiva'
                })
            if not data.get('motivo_retiro'):
                raise serializers.ValidationError({
                    'motivo_retiro': 'Motivo de retiro requerido para liquidación definitiva'
                })
        return data


class RetroactivoPrestacionesSerializer(serializers.Serializer):
    """Serializer para reliquidar prestaciones por retroactivo salarial"""
    empleado_id = serializers.IntegerField()
    liquidacion_origen_id = serializers.IntegerField()
    salario_anterior = serializers.DecimalField(max_digits=15, decimal_places=2)
    salario_nuevo = serializers.DecimalField(max_digits=15, decimal_places=2)
    auxilio_transporte_anterior = serializers.DecimalField(
        max_digits=15, decimal_places=2, default=0, required=False,
    )
    auxilio_transporte_nuevo = serializers.DecimalField(
        max_digits=15, decimal_places=2, default=0, required=False,
    )
    otros_factores_anterior = serializers.DecimalField(
        max_digits=15, decimal_places=2, default=0, required=False,
    )
    otros_factores_nuevo = serializers.DecimalField(
        max_digits=15, decimal_places=2, default=0, required=False,
    )
    observaciones = serializers.CharField(
        max_length=500, required=False, allow_blank=True,
    )


# ============================================
# SERIALIZERS: Vacaciones
# ============================================

class ControlVacacionesSerializer(serializers.ModelSerializer):
    """Serializer para control de vacaciones"""
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True
    )
    estado_saldo = serializers.SerializerMethodField()

    class Meta:
        model = ControlVacaciones
        fields = [
            'id', 'empleado_id', 'empleado_nombre',
            'dias_causados', 'dias_disfrutados', 'dias_compensados',
            'dias_pendientes',
            'ultimo_periodo_causado', 'ultimo_periodo_disfrutado',
            'dias_causados_anio', 'dias_disfrutados_anio',
            'estado_saldo',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_estado_saldo(self, obj):
        pendientes = float(obj.dias_pendientes or 0)
        if pendientes <= 0:
            return {'estado': 'sin_saldo', 'mensaje': 'Sin días pendientes'}
        elif pendientes > 30:
            return {'estado': 'acumulado', 'mensaje': f'Acumulación alta: {pendientes} días'}
        elif pendientes > 15:
            return {'estado': 'normal', 'mensaje': f'{pendientes} días disponibles'}
        else:
            return {'estado': 'bajo', 'mensaje': f'Solo {pendientes} días disponibles'}


class SolicitudVacacionesListSerializer(serializers.ModelSerializer):
    """Serializer para listar solicitudes de vacaciones"""
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True
    )
    estado_nombre = serializers.CharField(
        source='get_estado_display',
        read_only=True
    )

    class Meta:
        model = SolicitudVacaciones
        fields = [
            'id', 'empleado_id', 'empleado_nombre',
            'fecha_solicitud', 'fecha_inicio', 'fecha_fin',
            'dias_solicitados', 'dias_habiles',
            'estado', 'estado_nombre',
        ]


class SolicitudVacacionesDetailSerializer(serializers.ModelSerializer):
    """Serializer para detalle de solicitud de vacaciones"""
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True
    )

    class Meta:
        model = SolicitudVacaciones
        fields = [
            'id', 'empresa_id', 'empleado_id', 'empleado_nombre',
            'fecha_solicitud', 'fecha_inicio', 'fecha_fin',
            'dias_solicitados', 'dias_habiles',
            'periodo_inicio', 'periodo_fin',
            'estado', 'fecha_aprobacion', 'aprobado_por',
            'observaciones', 'motivo_rechazo',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'fecha_solicitud', 'fecha_aprobacion', 'aprobado_por',
            'created_at', 'updated_at',
        ]


class SolicitudVacacionesCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear solicitud de vacaciones"""

    class Meta:
        model = SolicitudVacaciones
        fields = [
            'empleado_id', 'fecha_inicio', 'fecha_fin',
            'dias_solicitados', 'dias_habiles',
            'periodo_inicio', 'periodo_fin',
            'observaciones',
        ]

    def validate(self, data):
        fecha_inicio = data.get('fecha_inicio')
        fecha_fin = data.get('fecha_fin')

        if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
            raise serializers.ValidationError({
                'fecha_fin': 'La fecha fin debe ser posterior a la fecha inicio'
            })

        return data


class AprobarVacacionesSerializer(serializers.Serializer):
    """Serializer para aprobar vacaciones"""
    observaciones = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True
    )


class RechazarVacacionesSerializer(serializers.Serializer):
    """Serializer para rechazar vacaciones"""
    motivo = serializers.CharField(
        max_length=500,
        help_text='Motivo del rechazo'
    )


class CompensarVacacionesSerializer(serializers.Serializer):
    """Serializer para compensar vacaciones en dinero"""
    empleado_id = serializers.IntegerField()
    dias_a_compensar = serializers.IntegerField(min_value=1, max_value=15)
    observaciones = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True
    )
