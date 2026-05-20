"""
SERIALIZERS: Retroactivos
Serializers para la gestión de simulaciones y liquidaciones de retroactivos salariales.
"""
from datetime import date

from apps.comun.serializers.fields import NaiveDateField
from apps.nomina.infrastructure.models.retroactivos import (
    DetalleRetroactivo,
    LiquidacionRetroactivo,
    SimulacionRetroactivo,
)
from rest_framework import serializers

# ============================================
# SERIALIZERS: Detalle Simulación
# ============================================

class DetalleSimulacionRetroactivoSerializer(serializers.ModelSerializer):
    """Serializer para detalle de simulación de retroactivo por empleado"""
    empleado_codigo = serializers.CharField(source='empleado.codigo', read_only=True)
    empleado_nombre = serializers.CharField(source='empleado.nombre_completo', read_only=True)

    class Meta:
        model = DetalleRetroactivo
        fields = [
            'id', 'empleado_id', 'empleado_codigo', 'empleado_nombre',
            'salario_anterior', 'salario_nuevo', 'diferencia_mensual',
            'meses_afectados', 'meses_retroactivo', 'total_retroactivo',
            'diferencia_seguridad_social', 'diferencia_provisiones',
            'diferencia_auxilio_transporte', 'diferencia_subsidio_alimentacion',
            'diferencia_auxilio_conectividad',
            # Deducciones empleado (desglosadas)
            'deduccion_salud', 'deduccion_pension',
            'fsp_solidaridad', 'fsp_subsistencia',
            # Aportes patronales
            'aporte_salud_patronal', 'aporte_pension_patronal', 'aporte_arl',
            'aporte_caja', 'aporte_icbf', 'aporte_sena', 'aporte_esap', 'aporte_men',
            'total_aportes_patronales',
            # Totales
            'total_bruto', 'total_deducciones', 'total_neto',
            'aplicado', 'fecha_aplicacion',
        ]


# ============================================
# SERIALIZERS: Simulación Retroactivo
# ============================================

class SimulacionRetroactivoListSerializer(serializers.ModelSerializer):
    """Serializer para listar simulaciones de retroactivos"""
    cdp_numero = serializers.CharField(source='cdp_retroactivo.numero_cdp', read_only=True, default=None)
    rp_numero = serializers.CharField(source='rp_retroactivo.numero_rp', read_only=True, default=None)
    ce_numero = serializers.IntegerField(source='ce_retroactivo.numero', read_only=True, default=None)
    ce_id = serializers.IntegerField(source='ce_retroactivo.id', read_only=True, default=None)

    class Meta:
        model = SimulacionRetroactivo
        fields = [
            'id', 'nombre', 'descripcion',
            'tipo_aumento', 'porcentaje_aumento', 'numero_decreto',
            'fecha_desde', 'fecha_hasta', 'fecha_vigencia',
            'total_empleados', 'cantidad_empleados',
            'meses_retroactivo',
            'total_diferencia', 'total_aportes', 'total_retroactivo',
            'estado', 'fecha_simulacion',
            'fecha_ejecucion', 'fecha_aprobacion', 'fecha_aplicacion',
            'cdp_numero', 'rp_numero', 'ce_numero', 'ce_id',
            'created_at',
        ]


class SimulacionRetroactivoDetailSerializer(serializers.ModelSerializer):
    """Serializer para detalle de simulación de retroactivo"""
    detalles = DetalleSimulacionRetroactivoSerializer(many=True, read_only=True)
    cdp_numero = serializers.CharField(source='cdp_retroactivo.numero_cdp', read_only=True, default=None)
    rp_numero = serializers.CharField(source='rp_retroactivo.numero_rp', read_only=True, default=None)
    op_numero = serializers.CharField(source='op_retroactivo.numero_op', read_only=True, default=None)
    pp_numero = serializers.CharField(source='pp_retroactivo.numero_pp', read_only=True, default=None)
    cdp_patronal_numero = serializers.CharField(source='cdp_patronal.numero_cdp', read_only=True, default=None)
    rp_patronal_numero = serializers.CharField(source='rp_patronal.numero_rp', read_only=True, default=None)
    op_patronal_numero = serializers.CharField(source='op_patronal.numero_op', read_only=True, default=None)
    pp_patronal_numero = serializers.CharField(source='pp_patronal.numero_pp', read_only=True, default=None)
    ce_numero = serializers.IntegerField(source='ce_retroactivo.numero', read_only=True, default=None)
    ce_id = serializers.IntegerField(source='ce_retroactivo.id', read_only=True, default=None)

    class Meta:
        model = SimulacionRetroactivo
        fields = [
            'id', 'empresa_id', 'nombre', 'descripcion',
            'tipo_aumento', 'porcentaje_aumento',
            'nuevo_smlmv', 'nuevo_auxilio_transporte',
            'porcentaje_auxilio_transporte', 'porcentaje_subsidio_alimentacion',
            'porcentaje_auxilio_conectividad',
            'numero_decreto', 'fecha_decreto',
            'fecha_desde', 'fecha_hasta', 'fecha_vigencia',
            'valor_anterior', 'valor_nuevo',
            'incluir_retirados',
            'empleados_ids', 'cantidad_empleados', 'total_empleados',
            'meses_retroactivo',
            'total_diferencia', 'total_aportes', 'total_retroactivo',
            'detalles',
            'estado', 'notas',
            'periodo_aplicacion_id',
            'cdp_numero', 'rp_numero', 'op_numero', 'pp_numero',
            'cdp_patronal_numero', 'rp_patronal_numero', 'op_patronal_numero', 'pp_patronal_numero',
            'ce_numero', 'ce_id',
            'total_deducciones_empleado',
            'fecha_simulacion', 'fecha_ejecucion',
            'fecha_aprobacion', 'fecha_aplicacion',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class SimulacionRetroactivoCreateSerializer(serializers.Serializer):
    """Serializer para crear simulación de retroactivo"""
    nombre = serializers.CharField(max_length=255)
    descripcion = serializers.CharField(required=False, allow_blank=True, default='')
    tipo_aumento = serializers.ChoiceField(
        choices=[
            ('porcentaje_uniforme', 'Porcentaje Uniforme'),
            ('aumento_smlmv', 'Aumento por SMLMV'),
            ('nivelacion', 'Nivelación Salarial'),
        ],
        default='porcentaje_uniforme',
    )
    porcentaje_aumento = serializers.DecimalField(
        max_digits=7, decimal_places=4, required=False, allow_null=True,
    )
    nuevo_smlmv = serializers.IntegerField(required=False, allow_null=True)
    nuevo_auxilio_transporte = serializers.IntegerField(required=False, allow_null=True)
    porcentaje_auxilio_transporte = serializers.DecimalField(
        max_digits=7, decimal_places=4, required=False, allow_null=True,
        help_text='% de incremento para auxilio de transporte (ej: 0.0912 = 9.12%). null = no ajustar.',
    )
    porcentaje_subsidio_alimentacion = serializers.DecimalField(
        max_digits=7, decimal_places=4, required=False, allow_null=True,
        help_text='% de incremento para subsidio de alimentación. null = no ajustar.',
    )
    porcentaje_auxilio_conectividad = serializers.DecimalField(
        max_digits=7, decimal_places=4, required=False, allow_null=True,
        help_text='% de incremento para auxilio de conectividad digital. null = no ajustar.',
    )
    numero_decreto = serializers.CharField(max_length=50, required=False, allow_blank=True)
    fecha_decreto = NaiveDateField(required=False, allow_null=True)
    fecha_desde = NaiveDateField()
    fecha_hasta = NaiveDateField(required=False)
    incluir_retirados = serializers.BooleanField(default=False)
    empleado_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        help_text='IDs específicos. Si no se envía, aplica a todos los activos.',
    )

    def validate_empleado_ids(self, value):
        if isinstance(value, list) and len(value) == 0:
            raise serializers.ValidationError(
                'Si especifica empleados, la lista no puede estar vacía. '
                'Omita el campo para aplicar a todos los empleados activos.'
            )
        return value

    def validate(self, data):
        tipo = data.get('tipo_aumento', 'porcentaje_uniforme')
        if tipo == 'porcentaje_uniforme' and not data.get('porcentaje_aumento'):
            raise serializers.ValidationError({
                'porcentaje_aumento': 'Requerido para tipo porcentaje_uniforme',
            })
        if tipo == 'aumento_smlmv' and not data.get('nuevo_smlmv'):
            raise serializers.ValidationError({
                'nuevo_smlmv': 'Requerido para tipo aumento_smlmv',
            })

        fecha_desde = data.get('fecha_desde')
        fecha_hasta = data.get('fecha_hasta')

        # Validar que fecha_desde no sea futura (los retroactivos son por definición pasados)
        if fecha_desde and fecha_desde > date.today():
            raise serializers.ValidationError({
                'fecha_desde': 'La fecha de inicio no puede ser futura. '
                               'Los retroactivos aplican a períodos ya transcurridos.',
            })

        if not fecha_hasta:
            data['fecha_hasta'] = date.today()
        elif fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
            raise serializers.ValidationError({
                'fecha_hasta': 'Debe ser posterior a fecha_desde',
            })
        return data


class SimulacionRetroactivoMasivaSerializer(serializers.Serializer):
    """Serializer para simulación masiva de retroactivos"""
    porcentaje_incremento = serializers.DecimalField(
        max_digits=5, decimal_places=2,
        help_text='Porcentaje de incremento salarial',
    )
    fecha_desde = NaiveDateField()
    fecha_hasta = NaiveDateField(required=False)
    empleado_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
    )

    def validate_porcentaje_incremento(self, value):
        if value <= 0:
            raise serializers.ValidationError('El porcentaje debe ser mayor a cero')
        if value > 100:
            raise serializers.ValidationError('El porcentaje no puede exceder 100%')
        return value


# ============================================
# SERIALIZERS: Liquidación Retroactivo
# ============================================

class LiquidacionRetroactivoSerializer(serializers.ModelSerializer):
    """Serializer para liquidación de retroactivo"""
    empleado_nombre = serializers.CharField(
        source='empleado.nombre_completo',
        read_only=True,
    )

    class Meta:
        model = LiquidacionRetroactivo
        fields = [
            'id', 'empresa_id', 'empleado_id', 'empleado_nombre',
            'simulacion_id', 'periodo_id',
            'fecha_desde', 'fecha_hasta',
            'valor_anterior', 'valor_nuevo',
            'diferencia_mensual', 'meses_afectados',
            'retroactivo_salarial',
            'retroactivo_aportes_salud', 'retroactivo_aportes_pension',
            'retroactivo_arl',
            'total_bruto', 'total_deducciones', 'total_neto',
            'estado', 'fecha_liquidacion', 'fecha_pago',
            'observaciones', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AprobarSimulacionSerializer(serializers.Serializer):
    """Serializer para aprobar simulación"""
    observaciones = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True,
    )


class LiquidarRetroactivoSerializer(serializers.Serializer):
    """Serializer para liquidar retroactivo aprobado"""
    periodo_id = serializers.IntegerField(
        required=False,
        help_text='Período de nómina donde se incluirá el pago',
    )
    fecha_expedicion = NaiveDateField(
        required=False,
        help_text='Fecha de expedición para documentos presupuestales',
    )
    observaciones = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True,
    )
