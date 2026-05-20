"""
Serializers para Vigencias Futuras Presupuestales
Ley 819/2003 Art. 10 - Decreto 111/1996
"""
from decimal import Decimal
from rest_framework import serializers
from django.db import transaction

from apps.presupuestal.infrastructure.models.vigencias_futuras import (
    AutorizacionVigenciaFutura,
    DetalleVigenciaFutura,
)
from apps.presupuestal.domain.value_objects.estados_vigencia_futura import (
    TipoVigenciaFutura,
    EstadoVigenciaFutura,
    OrganismoAprobador,
)


class DetalleVigenciaFuturaSerializer(serializers.ModelSerializer):
    """Serializer para los detalles (distribución por año) de una vigencia futura"""
    saldo_por_ejecutar = serializers.DecimalField(
        max_digits=20, decimal_places=2, read_only=True
    )
    porcentaje_ejecucion = serializers.DecimalField(
        max_digits=5, decimal_places=2, read_only=True
    )

    class Meta:
        model = DetalleVigenciaFutura
        fields = [
            'id',
            'anio',
            'valor',
            'valor_ejecutado',
            'saldo_por_ejecutar',
            'porcentaje_ejecucion',
            'observaciones',
        ]
        read_only_fields = ['id', 'valor_ejecutado']


class AutorizacionVigenciaFuturaListSerializer(serializers.ModelSerializer):
    """Serializer resumido para listar vigencias futuras"""
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    organismo_aprobador_display = serializers.CharField(
        source='get_organismo_aprobador_display', read_only=True
    )
    porcentaje_vigencia_actual = serializers.DecimalField(
        max_digits=5, decimal_places=2, read_only=True
    )
    rubro_nombre = serializers.CharField(source='rubro.nombre', read_only=True)
    solicitante_nombre = serializers.SerializerMethodField()
    vigencia_anio = serializers.IntegerField(
        source='vigencia_solicitud.anio', read_only=True
    )

    class Meta:
        model = AutorizacionVigenciaFutura
        fields = [
            'id',
            'numero_autorizacion',
            'tipo',
            'tipo_display',
            'estado',
            'estado_display',
            'organismo_aprobador',
            'organismo_aprobador_display',
            'vigencia_solicitud',
            'vigencia_anio',
            'rubro',
            'rubro_nombre',
            'objeto',
            'valor_total',
            'valor_vigencia_actual',
            'porcentaje_vigencia_actual',
            'fecha_solicitud',
            'fecha_aprobacion',
            'fecha_caducidad',
            'solicitante',
            'solicitante_nombre',
            'created_at',
        ]

    def get_solicitante_nombre(self, obj):
        if obj.solicitante:
            return obj.solicitante.get_full_name() or obj.solicitante.email
        return None


class AutorizacionVigenciaFuturaDetailSerializer(serializers.ModelSerializer):
    """Serializer completo para detalle de una vigencia futura"""
    tipo_display = serializers.CharField(source='get_tipo_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    organismo_aprobador_display = serializers.CharField(
        source='get_organismo_aprobador_display', read_only=True
    )
    porcentaje_vigencia_actual = serializers.DecimalField(
        max_digits=5, decimal_places=2, read_only=True
    )
    valor_vigencias_futuras = serializers.DecimalField(
        max_digits=20, decimal_places=2, read_only=True
    )
    detalles = DetalleVigenciaFuturaSerializer(many=True, read_only=True)
    rubro_nombre = serializers.CharField(source='rubro.nombre', read_only=True)
    rubro_codigo = serializers.CharField(source='rubro.codigo', read_only=True)
    solicitante_nombre = serializers.SerializerMethodField()
    aprobador_nombre = serializers.SerializerMethodField()
    anulado_por_nombre = serializers.SerializerMethodField()
    vigencia_anio = serializers.IntegerField(
        source='vigencia_solicitud.anio', read_only=True
    )
    cdp_numero = serializers.CharField(
        source='cdp_vinculado.numero_cdp', read_only=True, default=None
    )
    rp_numero = serializers.CharField(
        source='rp_vinculado.numero_rp', read_only=True, default=None
    )

    class Meta:
        model = AutorizacionVigenciaFutura
        fields = [
            'id',
            'numero_autorizacion',
            'tipo',
            'tipo_display',
            'estado',
            'estado_display',
            'organismo_aprobador',
            'organismo_aprobador_display',
            'vigencia_solicitud',
            'vigencia_anio',
            'rubro',
            'rubro_nombre',
            'rubro_codigo',
            'objeto',
            'justificacion',
            'valor_total',
            'valor_vigencia_actual',
            'valor_vigencias_futuras',
            'porcentaje_vigencia_actual',
            'fecha_solicitud',
            'fecha_aprobacion',
            'fecha_caducidad',
            'numero_acto_aprobacion',
            'cdp_vinculado',
            'cdp_numero',
            'rp_vinculado',
            'rp_numero',
            'solicitante',
            'solicitante_nombre',
            'aprobador',
            'aprobador_nombre',
            'anulado_por',
            'anulado_por_nombre',
            'fecha_anulacion',
            'justificacion_anulacion',
            'observaciones',
            'detalles',
            'created_at',
            'updated_at',
        ]

    def get_solicitante_nombre(self, obj):
        if obj.solicitante:
            return obj.solicitante.get_full_name() or obj.solicitante.email
        return None

    def get_aprobador_nombre(self, obj):
        if obj.aprobador:
            return obj.aprobador.get_full_name() or obj.aprobador.email
        return None

    def get_anulado_por_nombre(self, obj):
        if obj.anulado_por:
            return obj.anulado_por.get_full_name() or obj.anulado_por.email
        return None


class DetalleVigenciaFuturaCreateSerializer(serializers.Serializer):
    """Serializer para crear detalles dentro de la creación de una autorización"""
    anio = serializers.IntegerField()
    valor = serializers.DecimalField(max_digits=20, decimal_places=2, min_value=Decimal('0.01'))
    observaciones = serializers.CharField(required=False, default='', allow_blank=True)


class AutorizacionVigenciaFuturaCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear una nueva autorización de vigencia futura con detalles"""
    detalles = DetalleVigenciaFuturaCreateSerializer(many=True, write_only=True)

    class Meta:
        model = AutorizacionVigenciaFutura
        fields = [
            'tipo',
            'organismo_aprobador',
            'vigencia_solicitud',
            'rubro',
            'objeto',
            'justificacion',
            'valor_total',
            'valor_vigencia_actual',
            'fecha_solicitud',
            'observaciones',
            'detalles',
        ]

    def validate_detalles(self, value):
        if not value:
            raise serializers.ValidationError(
                'Debe incluir al menos un detalle de vigencia futura.'
            )
        # Verificar que no haya años duplicados
        anios = [d['anio'] for d in value]
        if len(anios) != len(set(anios)):
            raise serializers.ValidationError(
                'No pueden existir detalles duplicados para el mismo año.'
            )
        return value

    def validate(self, attrs):
        """Validaciones cruzadas"""
        valor_total = attrs.get('valor_total', Decimal('0'))
        valor_vigencia_actual = attrs.get('valor_vigencia_actual', Decimal('0'))
        detalles = attrs.get('detalles', [])

        # Validar porcentaje mínimo 15%
        if valor_total > 0:
            porcentaje = (valor_vigencia_actual / valor_total) * Decimal('100')
            if porcentaje < Decimal('15'):
                raise serializers.ValidationError({
                    'valor_vigencia_actual': (
                        f'Debe ser al menos el 15% del valor total. '
                        f'Porcentaje actual: {porcentaje:.2f}%'
                    )
                })

        # Validar que suma de detalles + vigencia actual == valor total
        suma_detalles = sum(d['valor'] for d in detalles)
        if valor_vigencia_actual + suma_detalles != valor_total:
            raise serializers.ValidationError({
                'valor_total': (
                    f'El valor total ({valor_total}) debe ser igual a la suma del valor '
                    f'de la vigencia actual ({valor_vigencia_actual}) más los detalles '
                    f'({suma_detalles}). Diferencia: '
                    f'{valor_total - valor_vigencia_actual - suma_detalles}'
                )
            })

        # Validar organismo aprobador según tipo
        tipo = attrs.get('tipo')
        organismo = attrs.get('organismo_aprobador')
        if tipo == TipoVigenciaFutura.ORDINARIA and organismo != OrganismoAprobador.CONFIS:
            raise serializers.ValidationError({
                'organismo_aprobador': 'Las vigencias ordinarias solo las aprueba el CONFIS.'
            })
        if tipo == TipoVigenciaFutura.EXCEPCIONAL and organismo == OrganismoAprobador.CONFIS:
            raise serializers.ValidationError({
                'organismo_aprobador': (
                    'Las vigencias excepcionales deben ser aprobadas por '
                    'Concejo/Asamblea o Junta Directiva.'
                )
            })

        return attrs

    @transaction.atomic
    def create(self, validated_data):
        detalles_data = validated_data.pop('detalles')
        request = self.context.get('request')

        # Asignar empresa y solicitante del usuario autenticado
        validated_data['empresa'] = request.user.empresa
        validated_data['solicitante'] = request.user

        autorizacion = AutorizacionVigenciaFutura(**validated_data)
        autorizacion.save()

        # Crear detalles
        for detalle_data in detalles_data:
            DetalleVigenciaFutura.objects.create(
                autorizacion=autorizacion,
                **detalle_data,
            )

        return autorizacion


class AprobarVigenciaFuturaSerializer(serializers.Serializer):
    """Serializer para aprobar una vigencia futura"""
    numero_acto_aprobacion = serializers.CharField(
        max_length=100,
        help_text='Número del acuerdo/resolución de aprobación',
    )
    observaciones = serializers.CharField(
        required=False,
        default='',
        allow_blank=True,
    )


class AnularVigenciaFuturaSerializer(serializers.Serializer):
    """Serializer para anular una vigencia futura"""
    justificacion = serializers.CharField(
        min_length=10,
        help_text='Justificación de la anulación (mínimo 10 caracteres)',
    )
