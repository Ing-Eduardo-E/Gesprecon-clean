"""
Serializers de CDP Anual - API
Serializers para CDPs anuales y propuestas de CDP
"""
from apps.comun.serializers.fields import NaiveDateField
from apps.comun.utils.money import m2
from apps.comun.validators.fecha_habil_validator import FechaHabilValidator
from apps.nomina.infrastructure.models.cdp_anual import (
    CDPNominaAnual,
)
from apps.nomina.infrastructure.models.propuesta_cdp_anual import (
    PropuestaCDPAnual,
)
from rest_framework import serializers


class CDPNominaAnualListSerializer(serializers.ModelSerializer):
    """
    Serializer para listar CDPs anuales
    """
    tipo_apropiacion_display = serializers.CharField(
        source='get_tipo_apropiacion_display',
        read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display',
        read_only=True
    )
    numero_anual = serializers.SerializerMethodField()

    class Meta:
        model = CDPNominaAnual
        fields = [
            'id',
            'empresa',
            'vigencia',
            'anio',
            'tipo_apropiacion',
            'tipo_apropiacion_display',
            'valor_anual',
            'codigo_documento',
            'fecha_expedicion',
            'estado',
            'estado_display',
            'created_at',
            'updated_at',
            'numero_anual',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    fecha_expedicion = NaiveDateField(
        required=False,
        allow_null=True,
        validators=[FechaHabilValidator(
            mensaje="La fecha de expedición del CDP debe ser día hábil"
        )]
    )

    def get_numero_anual(self, obj):
        """Número consecutivo del CDP en el año"""
        return obj.numero_anual


class CDPNominaAnualDetailSerializer(serializers.ModelSerializer):
    """
    Serializer para detalle de CDP anual
    """
    tipo_apropiacion_display = serializers.CharField(
        source='get_tipo_apropiacion_display',
        read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display',
        read_only=True
    )
    saldo_disponible = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        read_only=True
    )
    porcentaje_ejecutado = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        read_only=True
    )
    valor_ejecutado = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        read_only=True
    )
    numero_rps_creados = serializers.SerializerMethodField()
    numero_anual = serializers.SerializerMethodField()

    class Meta:
        model = CDPNominaAnual
        fields = [
            'id',
            'empresa',
            'vigencia',
            'anio',
            'tipo_apropiacion',
            'tipo_apropiacion_display',
            'valor_anual',
            'codigo_documento',
            'fecha_expedicion',
            'fecha_ultimo_ajuste',
            'estado',
            'estado_display',
            'saldo_disponible',
            'porcentaje_ejecutado',
            'valor_ejecutado',
            'observaciones',
            'created_at',
            'updated_at',
            'numero_rps_creados',
            'numero_anual',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    fecha_expedicion = NaiveDateField(
        required=False,
        allow_null=True,
        validators=[FechaHabilValidator(
            mensaje="La fecha de expedición del CDP debe ser día hábil"
        )]
    )

    def get_numero_rps_creados(self, obj):
        """Número de RPs creados contra este CDP"""
        return obj.numero_rps_creados

    def get_numero_anual(self, obj):
        """Número consecutivo del CDP en el año"""
        return obj.numero_anual


class CDPNominaAnualDetalleSerializer(serializers.ModelSerializer):
    """
    Serializer con información detallada del CDP
    """
    tipo_apropiacion_display = serializers.CharField(
        source='get_tipo_apropiacion_display',
        read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display',
        read_only=True
    )
    saldo_disponible = serializers.SerializerMethodField()
    porcentaje_ejecutado = serializers.SerializerMethodField()
    valor_ejecutado = serializers.SerializerMethodField()
    distribucion_centros = serializers.SerializerMethodField()
    rps_creados = serializers.SerializerMethodField()
    numero_anual = serializers.SerializerMethodField()

    class Meta:
        model = CDPNominaAnual
        fields = [
            'id',
            'empresa',
            'vigencia',
            'anio',
            'tipo_apropiacion',
            'tipo_apropiacion_display',
            'valor_anual',
            'codigo_documento',
            'fecha_expedicion',
            'fecha_ultimo_ajuste',
            'estado',
            'estado_display',
            'saldo_disponible',
            'porcentaje_ejecutado',
            'valor_ejecutado',
            'observaciones',
            'created_at',
            'updated_at',
            'distribucion_centros',
            'rps_creados',
            'numero_anual',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    fecha_expedicion = NaiveDateField(
        required=False,
        allow_null=True,
        validators=[FechaHabilValidator(
            mensaje="La fecha de expedición del CDP debe ser día hábil"
        )]
    )

    def get_saldo_disponible(self, obj):
        return obj.saldo_disponible

    def get_porcentaje_ejecutado(self, obj):
        return obj.porcentaje_ejecutado

    def get_valor_ejecutado(self, obj):
        return obj.valor_ejecutado

    def get_numero_anual(self, obj):
        return obj.numero_anual

    def get_distribucion_centros(self, obj):
        """Distribución por centros de costos"""
        from apps.nomina.infrastructure.models.rp_mensual import RPNominaMensual

        rps = RPNominaMensual.objects.filter(cdp_anual=obj)
        distribucion = {}

        for rp in rps:
            centro = rp.periodo_nomina.centro_costo or 'SIN CENTRO'
            if centro not in distribucion:
                distribucion[centro] = {
                    'valor': 0,
                    'numero_rps': 0
                }
            distribucion[centro]['valor'] += float(rp.valor_mensual)
            distribucion[centro]['numero_rps'] += 1

        return distribucion

    def get_rps_creados(self, obj):
        """RPs creados contra este CDP"""
        from apps.nomina.infrastructure.models.rp_mensual import RPNominaMensual

        rps = RPNominaMensual.objects.filter(cdp_anual=obj)
        return [
            {
                'id': rp.id,
                'periodo_nomina_id': rp.periodo_nomina_id,
                'codigo': rp.codigo_documento,
                'valor': m2(rp.valor_mensual),
                'fecha_registro': rp.fecha_registro.isoformat() if rp.fecha_registro else None,
                'estado': rp.estado,
            }
            for rp in rps
        ]


class AjusteCDPSerializer(serializers.Serializer):
    """
    Serializer para solicitar ajuste de CDP
    """
    tipo_ajuste = serializers.ChoiceField(
        choices=['ADICION', 'REDUCCION'],
        required=True,
        help_text='Tipo de ajuste (ADICION o REDUCCION)'
    )
    valor_ajuste = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        required=True,
        help_text='Valor del ajuste (positivo para adición, negativo para reducción)'
    )
    motivo = serializers.CharField(
        required=True,
        max_length=500,
        help_text='Motivo del ajuste'
    )
    archivo_soporte = serializers.FileField(
        required=False,
        help_text='Archivo de soporte del ajuste'
    )


class AjusteCDPListSerializer(serializers.ModelSerializer):
    """
    Serializer para listar ajustes de CDP
    """
    tipo_ajuste_display = serializers.SerializerMethodField()
    valor_ajuste = serializers.SerializerMethodField()
    creado_por_nombre = serializers.CharField(
        source='creado_por.username',
        read_only=True
    )

    class Meta:
        model = CDPNominaAnual  # Este sería un modelo de ajustes si existiera
        fields = [
            'id',
            'cdp_anual',
            'tipo_ajuste',
            'tipo_ajuste_display',
            'valor_ajuste',
            'motivo',
            'creado_por',
            'creado_por_nombre',
            'fecha_creacion',
        ]
        read_only_fields = ['id', 'fecha_creacion']

    def get_tipo_ajuste_display(self, obj):
        """Display del tipo de ajuste"""
        tipos = {
            'ADICION': 'Adición',
            'REDUCCION': 'Reducción',
        }
        return tipos.get(obj.tipo_ajuste, obj.tipo_ajuste)

    def get_valor_ajuste(self, obj):
        """Valor del ajuste con signo"""
        return obj.valor_ajuste


class PropuestaCDPAnualListSerializer(serializers.ModelSerializer):
    """
    Serializer para listar propuestas de CDP
    """
    tipo_cdp_display = serializers.CharField(
        source='get_tipo_cdp_display',
        read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display',
        read_only=True
    )
    esta_completa = serializers.SerializerMethodField()
    puede_aprobarse = serializers.SerializerMethodField()
    cdps_creados = serializers.SerializerMethodField()

    class Meta:
        model = PropuestaCDPAnual
        fields = [
            'id',
            'empresa',
            'vigencia',
            'anio',
            'tipo_cdp',
            'tipo_cdp_display',
            'estado',
            'estado_display',
            'valor_total_propuesto',
            'fecha_propuesta',
            'fecha_aprobacion',
            'num_empleados_considerados',
            'esta_completa',
            'puede_aprobarse',
            'cdps_creados',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_esta_completa(self, obj):
        return obj.esta_completa

    def get_puede_aprobarse(self, obj):
        return obj.puede_aprobarse

    def get_cdps_creados(self, obj):
        return obj.cdps_creados


class PropuestaCDPAnualDetailSerializer(serializers.ModelSerializer):
    """
    Serializer para detalle de propuesta de CDP
    """
    tipo_cdp_display = serializers.CharField(
        source='get_tipo_cdp_display',
        read_only=True
    )
    estado_display = serializers.CharField(
        source='get_estado_display',
        read_only=True
    )
    porcentaje_salarios_jornales = serializers.SerializerMethodField()
    porcentaje_aportes_patronales = serializers.SerializerMethodField()
    porcentaje_parafiscales = serializers.SerializerMethodField()
    esta_completa = serializers.SerializerMethodField()
    puede_aprobarse = serializers.SerializerMethodField()
    distribucion_por_centro = serializers.SerializerMethodField()
    cdps_creados = serializers.SerializerMethodField()
    creado_por_nombre = serializers.CharField(
        source='creado_por.username',
        read_only=True
    )
    aprobado_por_nombre = serializers.CharField(
        source='aprobado_por.username',
        read_only=True
    )

    class Meta:
        model = PropuestaCDPAnual
        fields = [
            'id',
            'empresa',
            'vigencia',
            'anio',
            'tipo_cdp',
            'tipo_cdp_display',
            'estado',
            'estado_display',
            'valor_total_propuesto',
            'valor_salarios_jornales',
            'valor_aportes_patronales',
            'valor_parafiscales',
            'distribucion_centros',
            'fecha_propuesta',
            'fecha_aprobacion',
            'fecha_creacion_cdp',
            'num_empleados_considerados',
            'empleados_ids',
            'observaciones',
            'motivo_rechazo',
            'cdp_oficial_id',
            'esta_completa',
            'puede_aprobarse',
            'porcentaje_salarios_jornales',
            'porcentaje_aportes_patronales',
            'porcentaje_parafiscales',
            'distribucion_por_centro',
            'cdps_creados',
            'creado_por',
            'creado_por_nombre',
            'aprobado_por',
            'aprobado_por_nombre',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_porcentaje_salarios_jornales(self, obj):
        return obj.porcentaje_salarios_jornales

    def get_porcentaje_aportes_patronales(self, obj):
        return obj.porcentaje_aportes_patronales

    def get_porcentaje_parafiscales(self, obj):
        return obj.porcentaje_parafiscales

    def get_esta_completa(self, obj):
        return obj.esta_completa

    def get_puede_aprobarse(self, obj):
        return obj.puede_aprobarse

    def get_distribucion_por_centro(self, obj):
        return obj.obtener_distribucion_por_centro()

    def get_cdps_creados(self, obj):
        return obj.cdps_creados


class PropuestaCDPCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear propuesta de CDP
    """
    class Meta:
        model = PropuestaCDPAnual
        fields = [
            'anio',
            'tipo_cdp',
        ]


class AprobarPropuestaSerializer(serializers.Serializer):
    """
    Serializer para aprobar propuesta de CDP
    """
    observaciones = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=500,
        help_text='Observaciones sobre la aprobación'
    )


class RechazarPropuestaSerializer(serializers.Serializer):
    """
    Serializer para rechazar propuesta de CDP
    """
    motivo = serializers.CharField(
        required=True,
        max_length=500,
        help_text='Motivo del rechazo'
    )