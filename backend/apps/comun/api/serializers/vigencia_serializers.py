"""
Serializers para VigenciaFiscal
"""
from rest_framework import serializers
from apps.comun.models import VigenciaFiscal
from apps.comun.serializers.fields import NaiveDateField


class VigenciaFiscalSerializer(serializers.ModelSerializer):
    """Serializer completo para VigenciaFiscal"""

    empresa_nombre = serializers.CharField(source='empresa.nombre', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    tipo_periodo_display = serializers.CharField(source='get_tipo_periodo_display', read_only=True)
    esta_abierta = serializers.BooleanField(read_only=True)
    esta_cerrada = serializers.BooleanField(read_only=True)
    es_futura = serializers.BooleanField(read_only=True)
    tiene_rezago = serializers.BooleanField(read_only=True)
    # Alias para compatibilidad con frontend
    es_actual = serializers.BooleanField(source='esta_abierta', read_only=True)
    # Usar NaiveDateField para evitar conversiones de timezone
    fecha_apertura = NaiveDateField(required=False, allow_null=True)
    fecha_cierre = NaiveDateField(required=False, allow_null=True)

    class Meta:
        model = VigenciaFiscal
        fields = [
            'id',
            'empresa',
            'empresa_nombre',
            'anio',
            'estado',
            'estado_display',
            'tipo_periodo',
            'tipo_periodo_display',
            'fecha_apertura',
            'fecha_cierre',
            'tiene_reservas',
            'tiene_cuentas_pagar',
            'notas_cierre',
            'esta_abierta',
            'esta_cerrada',
            'es_futura',
            'es_actual',
            'tiene_rezago',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate(self, attrs):
        """Validaciones adicionales"""
        # No auto-setear fechas en el serializer principal
        # Las fechas se manejan en el modelo y serializadores especializados
        return attrs


class VigenciaFiscalListSerializer(serializers.ModelSerializer):
    """Serializer simplificado para listados"""

    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    esta_abierta = serializers.BooleanField(read_only=True)
    es_actual = serializers.BooleanField(source='esta_abierta', read_only=True)

    class Meta:
        model = VigenciaFiscal
        fields = [
            'id',
            'anio',
            'estado',
            'estado_display',
            'esta_abierta',
            'es_actual',
            'tipo_periodo'
        ]


class VigenciaFiscalCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear nuevas vigencias"""

    empresa = serializers.PrimaryKeyRelatedField(read_only=True)
    anio = serializers.IntegerField(required=True)
    estado = serializers.ChoiceField(
        choices=['ABIERTA', 'CERRADA', 'FUTURA'],
        required=False
    )
    tipo_periodo = serializers.ChoiceField(
        choices=['TRIMESTRAL', 'SEMESTRAL'],
        default='TRIMESTRAL'
    )
    tiene_reservas = serializers.BooleanField(default=False, required=False)
    tiene_cuentas_pagar = serializers.BooleanField(default=False, required=False)
    notas_cierre = serializers.CharField(required=False, allow_blank=True)
    fecha_apertura = NaiveDateField(required=False, allow_null=True)
    fecha_cierre = NaiveDateField(required=False, allow_null=True)

    class Meta:
        model = VigenciaFiscal
        fields = [
            'empresa',
            'anio',
            'estado',
            'tipo_periodo',
            'tiene_reservas',
            'tiene_cuentas_pagar',
            'notas_cierre',
            'fecha_apertura',
            'fecha_cierre'
        ]

    def validate(self, attrs):
        """Validaciones adicionales para creación"""
        from apps.comun.utils.timezone_utils import get_colombia_date_today

        empresa_id = attrs.get('empresa')
        anio = attrs.get('anio')

        # Si empresa_id no esta en attrs (read_only field), validar solo el anio
        if empresa_id:
            # Verificar que no exista ya la vigencia para este año/empresa
            if VigenciaFiscal.objects.filter(
                empresa_id=empresa_id,
                anio=anio
            ).exists():
                raise serializers.ValidationError({
                    'anio': f'Ya existe una vigencia para el año {anio} en esta empresa'
                })

        # Auto-setear fechas según estado si no se proporcionaron
        estado = attrs.get('estado', 'ABIERTA')
        if estado == 'ABIERTA' and not attrs.get('fecha_apertura'):
            attrs['fecha_apertura'] = get_colombia_date_today()
        if estado == 'CERRADA' and not attrs.get('fecha_cierre'):
            attrs['fecha_cierre'] = get_colombia_date_today()

        return attrs


class VigenciaFiscalCerrarSerializer(serializers.ModelSerializer):
    """
    Serializer para cerrar vigencias con constitución automática de reservas/CxP.
    
    El proceso detecta automáticamente RPs y OPs pendientes y constituye
    Reservas Presupuestales y Cuentas por Pagar según Art. 89 D.111/96.
    """

    vigencia_nueva_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        default=None,
        help_text='ID de la vigencia donde se constituirán las reservas/CxP. '
                  'Si no se proporciona, se cierra sin constituir.'
    )
    notas_cierre = serializers.CharField(
        required=False,
        allow_blank=True,
        default='',
        help_text='Notas y observaciones del cierre de vigencia'
    )

    class Meta:
        model = VigenciaFiscal
        fields = [
            'vigencia_nueva_id',
            'notas_cierre',
        ]
