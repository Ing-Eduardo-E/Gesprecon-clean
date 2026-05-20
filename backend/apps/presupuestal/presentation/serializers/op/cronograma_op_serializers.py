"""
Serializers para cronogramas de pago de Obligaciones Presupuestales

Este módulo contiene los serializers para exponer el cronograma heredado
de pagos en las OPs a través de la API REST.
"""

from rest_framework import serializers
from decimal import Decimal

from apps.presupuestal.infrastructure.models.op.cronograma_op_model import (
    CronogramaPagoOP,
    EstadoCuotaOP
)
from apps.comun.serializers.fields import NaiveDateField


class CronogramaPagoOPSerializer(serializers.ModelSerializer):
    """
    Serializer completo para cronograma de pago de OP

    Incluye información de la cuota heredada, estado actual,
    y propiedades calculadas útiles para el frontend.
    """

    # Información de la cuota origen en el RP
    numero_cuota_rp = serializers.ReadOnlyField(source='cuota_origen_rp.numero_cuota')
    descripcion_rp = serializers.ReadOnlyField(source='cuota_origen_rp.descripcion')

    # Información de la OP
    numero_op = serializers.ReadOnlyField(source='op.numero_op')
    estado_op = serializers.ReadOnlyField(source='op.estado')

    # Indicadores de negocio
    esta_vencida = serializers.ReadOnlyField()
    dias_hasta_pago = serializers.ReadOnlyField()

    # Campos de fecha con NaiveDateField para evitar conversiones de timezone
    fecha_pago_programada = NaiveDateField(required=True)
    fecha_pago_real = NaiveDateField(read_only=True, allow_null=True)

    class Meta:
        model = CronogramaPagoOP
        fields = [
            'id',
            'op',
            'numero_op',
            'estado_op',
            'cuota_origen_rp',
            'numero_cuota',
            'numero_cuota_rp',
            'descripcion_rp',
            'valor_cuota',
            'porcentaje_cuota',
            'descripcion',
            'fecha_pago_programada',
            'fecha_pago_real',
            'estado',
            'config_dias_laborales_snapshot',
            'esta_vencida',
            'dias_hasta_pago',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'numero_op',
            'estado_op',
            'numero_cuota_rp',
            'descripcion_rp',
            'esta_vencida',
            'dias_hasta_pago',
            'created_at',
            'updated_at',
        ]


class CronogramaPagoOPListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado para listados de cuotas

    Versión ligera que omite campos pesados como config_dias_laborales_snapshot.
    """

    numero_op = serializers.ReadOnlyField(source='op.numero_op')
    esta_vencida = serializers.ReadOnlyField()
    dias_hasta_pago = serializers.ReadOnlyField()
    fecha_pago_programada = NaiveDateField()
    fecha_pago_real = NaiveDateField(allow_null=True)

    class Meta:
        model = CronogramaPagoOP
        fields = [
            'id',
            'op',
            'numero_op',
            'numero_cuota',
            'valor_cuota',
            'porcentaje_cuota',
            'descripcion',
            'fecha_pago_programada',
            'fecha_pago_real',
            'estado',
            'esta_vencida',
            'dias_hasta_pago',
        ]


class HeredarCronogramaSerializer(serializers.Serializer):
    """
    Serializer para heredar cronograma desde RP a OP

    Define los parámetros necesarios para ejecutar la operación
    de herencia de cronograma.
    """

    rp_id = serializers.IntegerField(
        required=True,
        help_text='ID del Registro Presupuestal origen'
    )
    op_id = serializers.IntegerField(
        required=True,
        help_text='ID de la Obligación Presupuestal destino'
    )
    heredar_fechas = serializers.BooleanField(
        default=True,
        help_text='Si se heredan las fechas de pago programadas'
    )
    heredar_valores = serializers.BooleanField(
        default=True,
        help_text='Si se heredan los valores de las cuotas'
    )
    heredar_descripciones = serializers.BooleanField(
        default=True,
        help_text='Si se heredan las descripciones'
    )
    heredar_configuracion_dias = serializers.BooleanField(
        default=True,
        help_text='Si se hereda el snapshot de configuración de días laborales'
    )
    validar_suma_valores = serializers.BooleanField(
        default=True,
        help_text='Si se valida que la suma de cuotas coincida con valor total OP'
    )

    def validate(self, attrs):
        """Validaciones adicionales"""
        if not attrs.get('heredar_fechas') and not attrs.get('heredar_valores'):
            raise serializers.ValidationError(
                'Debe heredar al menos fechas o valores'
            )
        return attrs


class ResumenCronogramaOPSerializer(serializers.Serializer):
    """
    Serializer para resumen estadístico de cronograma de OP

    Proporciona métricas y estadísticas del cronograma heredado.
    """

    total_cuotas = serializers.IntegerField(
        help_text='Número total de cuotas en el cronograma'
    )
    cuotas_pendientes = serializers.IntegerField(
        help_text='Número de cuotas en estado PENDIENTE'
    )
    cuotas_pagadas = serializers.IntegerField(
        help_text='Número de cuotas en estado PAGADA'
    )
    cuotas_vencidas = serializers.IntegerField(
        help_text='Número de cuotas en estado VENCIDA'
    )
    cuotas_anuladas = serializers.IntegerField(
        default=0,
        help_text='Número de cuotas en estado ANULADA'
    )

    valor_total = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        help_text='Suma de valores de todas las cuotas'
    )
    valor_pagado = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        help_text='Suma de valores de cuotas PAGADAS'
    )
    valor_pendiente = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        help_text='Suma de valores de cuotas PENDIENTES'
    )
    valor_vencido = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text='Suma de valores de cuotas VENCIDAS'
    )

    proxima_cuota_fecha = NaiveDateField(
        allow_null=True,
        help_text='Fecha de la próxima cuota pendiente'
    )
    proxima_cuota_valor = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        allow_null=True,
        help_text='Valor de la próxima cuota pendiente'
    )
    proxima_cuota_numero = serializers.IntegerField(
        allow_null=True,
        help_text='Número de la próxima cuota pendiente'
    )

    porcentaje_ejecutado = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text='Porcentaje de cuotas pagadas respecto al total'
    )


class MarcarCuotaPagadaSerializer(serializers.Serializer):
    """
    Serializer para marcar una cuota como pagada

    Define los datos necesarios para registrar el pago de una cuota.
    """

    fecha_pago = NaiveDateField(
        required=False,
        allow_null=True,
        help_text='Fecha del pago (hoy si no se especifica)'
    )
    observaciones = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Observaciones del pago'
    )


class ActualizarEstadoCuotaSerializer(serializers.Serializer):
    """
    Serializer para actualizar el estado de una cuota

    Permite transiciones de estado permitidas.
    """

    nuevo_estado = serializers.ChoiceField(
        choices=EstadoCuotaOP.choices,
        help_text='Nuevo estado de la cuota'
    )
    motivo = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Motivo del cambio de estado'
    )

    def validate_nuevo_estado(self, value):
        """Valida que el estado sea válido"""
        if value not in [choice[0] for choice in EstadoCuotaOP.choices]:
            raise serializers.ValidationError(f'Estado inválido: {value}')
        return value
