"""
Serializers de Licencias - API
Serializers para gestión de licencias de empleados
"""
from apps.comun.serializers.fields import NaiveDateField
from apps.comun.utils.money import m2
from apps.nomina.infrastructure.models.licencia import (
    LicenciaEmpleado,
)
from rest_framework import serializers


class LicenciaEmpleadoListSerializer(serializers.ModelSerializer):
    """
    Serializer para listar licencias
    """
    tipo_licencia_display = serializers.CharField(
        source='get_tipo_licencia_display',
        read_only=True
    )
    fuente_pago_display = serializers.CharField(
        source='get_fuente_pago_display',
        read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display',
        read_only=True
    )
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True
    )
    empleado_identificacion = serializers.CharField(
        source='empleado.numero_identificacion',
        read_only=True
    )
    dias_calculados = serializers.SerializerMethodField()

    class Meta:
        model = LicenciaEmpleado
        fields = [
            'id',
            'empleado',
            'empleado_nombre',
            'empleado_identificacion',
            'tipo_licencia',
            'tipo_licencia_display',
            'fuente_pago',
            'fuente_pago_display',
            'fecha_inicio',
            'fecha_fin',
            'dias_total',
            'dias_calculados',
            'estado',
            'estado_display',
            'es_remunerada',
            'requiere_reembolso',
            'fecha_solicitud',
            'fecha_aprobacion',
            'observaciones',
        ]
        read_only_fields = ['id', 'fecha_solicitud', 'fecha_aprobacion']

    def get_dias_calculados(self, obj):
        """Días calculados de la licencia"""
        return obj.dias_calculados


class LicenciaEmpleadoDetailSerializer(serializers.ModelSerializer):
    """
    Serializer para detalle de licencia
    """
    tipo_licencia_display = serializers.CharField(
        source='get_tipo_licencia_display',
        read_only=True
    )
    fuente_pago_display = serializers.CharField(
        source='get_fuente_pago_display',
        read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display',
        read_only=True
    )
    dias_calculados = serializers.SerializerMethodField()
    esta_activa = serializers.SerializerMethodField()
    esta_aprobada = serializers.SerializerMethodField()
    puede_activarse = serializers.SerializerMethodField()
    impacto_presupuestal = serializers.SerializerMethodField()
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True
    )
    empleado_identificacion = serializers.CharField(
        source='empleado.numero_identificacion',
        read_only=True
    )
    empleado_cargo = serializers.CharField(
        source='empleado.cargo',
        read_only=True
    )
    empleado_salario = serializers.DecimalField(
        source='empleado.salario_base',
        max_digits=18,
        decimal_places=2,
        read_only=True
    )
    reembolso_info = serializers.SerializerMethodField()
    solicitado_por_nombre = serializers.CharField(
        source='solicitado_por.username',
        read_only=True
    )
    aprobado_por_nombre = serializers.CharField(
        source='aprobado_por.username',
        read_only=True
    )

    class Meta:
        model = LicenciaEmpleado
        fields = [
            'id',
            'empresa',
            'vigencia',
            'empleado',
            'empleado_nombre',
            'empleado_identificacion',
            'empleado_cargo',
            'empleado_salario',
            'tipo_licencia',
            'tipo_licencia_display',
            'fuente_pago',
            'fuente_pago_display',
            'fecha_inicio',
            'fecha_fin',
            'dias_total',
            'dias_calculados',
            'estado',
            'estado_display',
            'es_remunerada',
            'porcentaje_pago',
            'requiere_reembolso',
            'documento_reembolso',
            'reembolso_solicitado',
            'reembolso_recibido',
            'observaciones',
            'motivo_rechazo',
            'solicitado_por',
            'solicitado_por_nombre',
            'aprobado_por',
            'aprobado_por_nombre',
            'fecha_solicitud',
            'fecha_aprobacion',
            'fecha_finalizacion',
            'soporte_medico',
            'soporte_eps_arl',
            'esta_activa',
            'esta_aprobada',
            'puede_activarse',
            'impacto_presupuestal',
            'reembolso_info',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'fecha_solicitud', 'fecha_aprobacion', 'created_at', 'updated_at']

    def get_dias_calculados(self, obj):
        return obj.dias_calculados

    def get_esta_activa(self, obj):
        return obj.esta_activa

    def get_esta_aprobada(self, obj):
        return obj.esta_aprobada

    def get_puede_activarse(self, obj):
        return obj.puede_activarse

    def get_impacto_presupuestal(self, obj):
        """Calcula impacto presupuestal de la licencia"""
        if not obj.empleado or not obj.empleado.salario_base:
            return None

        try:
            impacto = obj.calcular_impacto_presupuestal(obj.empleado.salario_base)
            return impacto
        except Exception:
            return None

    def get_reembolso_info(self, obj):
        """Información del reembolso asociado"""
        if not obj.requiere_reembolso or not obj.documento_reembolso:
            return None

        return {
            'documento_id': obj.documento_reembolso.id,
            'codigo': obj.documento_reembolso.codigo_documento,
            'tipo': obj.documento_reembolso.tipo_reembolso,
            'estado': obj.documento_reembolso.estado,
            'valor_solicitado': m2(obj.reembolso_solicitado or 0),
            'valor_recibido': m2(obj.reembolso_recibido or 0),
        }


class LicenciaEmpleadoCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear solicitud de licencia
    """
    class Meta:
        model = LicenciaEmpleado
        fields = [
            'empleado',
            'tipo_licencia',
            'fecha_inicio',
            'fecha_fin',
            'motivo',
            'observaciones',
        ]

    def validate_fecha_inicio(self, value):
        """Valida fecha de inicio"""
        from datetime import date
        if value <= date.today():
            raise serializers.ValidationError(
                'La fecha de inicio debe ser posterior al día de hoy'
            )
        return value

    def validate_fecha_fin(self, value):
        """Valida fecha de fin"""
        return value

    def validate(self, data):
        """Validaciones cruzadas"""
        if data.get('fecha_fin') <= data.get('fecha_inicio'):
            raise serializers.ValidationError({
                'fecha_fin': 'La fecha de fin debe ser posterior a la fecha de inicio'
            })
        return data


class LicenciaTipoSerializer(serializers.Serializer):
    """
    Serializer para listar tipos de licencia
    """
    value = serializers.CharField()
    label = serializers.CharField()
    requiere_reembolso = serializers.BooleanField()
    descripcion = serializers.CharField()


class LicenciasActivasPeriodoSerializer(serializers.Serializer):
    """
    Serializer para licencias activas en un período
    """
    periodo_id = serializers.IntegerField()
    fecha_inicio = NaiveDateField()
    fecha_fin = NaiveDateField()
    licencias = serializers.ListField(child=LicenciaEmpleadoListSerializer())
    numero_licencias = serializers.IntegerField()
    impacto_total = serializers.SerializerMethodField()

    def get_impacto_total(self, obj):
        """Impacto presupuestal total de las licencias"""
        impacto_total = {
            'valor_descuento': 0,
            'valor_empleador': 0,
            'valor_eps': 0,
            'valor_arl': 0,
        }

        if not obj.get('licencias'):
            return impacto_total

        for licencia_data in obj['licencias']:
            if licencia_data.get('impacto_presupuestal'):
                impacto = licencia_data['impacto_presupuestal']
                impacto_total['valor_descuento'] += impacto.get('valor_descuento', 0)
                impacto_total['valor_empleador'] += impacto.get('valor_empleador', 0)
                impacto_total['valor_eps'] += impacto.get('valor_eps', 0)
                impacto_total['valor_arl'] += impacto.get('valor_arl', 0)

        return impacto_total


class AprobarLicenciaSerializer(serializers.Serializer):
    """
    Serializer para aprobar solicitud de licencia
    """
    observaciones = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Observaciones sobre la aprobación'
    )


class RechazarLicenciaSerializer(serializers.Serializer):
    """
    Serializer para rechazar solicitud de licencia
    """
    motivo = serializers.CharField(
        required=True,
        max_length=500,
        help_text='Motivo del rechazo'
    )


class ActivarLicenciaSerializer(serializers.Serializer):
    """
    Serializer para activar licencia
    """
    observaciones = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Observaciones sobre la activación'
    )


class FinalizarLicenciaSerializer(serializers.Serializer):
    """
    Serializer para finalizar licencia
    """
    observaciones = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Observaciones sobre la finalización'
    )
