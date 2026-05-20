"""
Serializers para Contrato, Garantía y Modificación
"""
from rest_framework import serializers
from ...infrastructure.models import (
    ContratoModel,
    GarantiaModel,
    ModificacionContratoModel
)
from apps.beneficiarios.models import TIPOS_CONTRATISTA, TIPOS_SUPERVISOR
from apps.comun.serializers.fields import NaiveDateField


class GarantiaSerializer(serializers.ModelSerializer):
    """Serializer para Garantías"""

    tipo_garantia_display = serializers.CharField(source='get_tipo_garantia_display', read_only=True)
    fecha_expedicion = NaiveDateField(required=False, allow_null=True)
    fecha_vencimiento = NaiveDateField(required=False, allow_null=True)

    class Meta:
        model = GarantiaModel
        fields = [
            'id',
            'contrato',
            'tipo_garantia',
            'tipo_garantia_display',
            'numero_poliza',
            'aseguradora',
            'valor_asegurado',
            'porcentaje',
            'fecha_expedicion',
            'fecha_vencimiento',
            'estado',
            'observaciones',
        ]
        read_only_fields = ['id']


class ModificacionContratoSerializer(serializers.ModelSerializer):
    """Serializer para Modificaciones de Contrato"""

    tipo_modificacion_display = serializers.CharField(source='get_tipo_modificacion_display', read_only=True)
    aprobado_por_nombre = serializers.CharField(source='aprobado_por.get_full_name', read_only=True, allow_null=True)
    fecha_modificacion = NaiveDateField(required=False, allow_null=True)

    class Meta:
        model = ModificacionContratoModel
        fields = [
            'id',
            'contrato',
            'numero_modificacion',
            'tipo_modificacion',
            'tipo_modificacion_display',
            'fecha_modificacion',
            'justificacion',
            'valor_adicion',
            'dias_prorroga',
            'estado',
            'aprobado_por',
            'aprobado_por_nombre',
            'fecha_aprobacion',
        ]
        read_only_fields = ['id', 'aprobado_por', 'fecha_aprobacion']


class ContratoSerializer(serializers.ModelSerializer):
    """Serializer básico para Contrato"""

    # Display fields
    tipo_contratacion_display = serializers.CharField(source='get_tipo_contratacion_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)

    # Fechas con NaiveDateField (sin timezone)
    fecha_suscripcion = NaiveDateField(required=False, allow_null=True)
    fecha_inicio = NaiveDateField(required=False, allow_null=True)
    fecha_terminacion = NaiveDateField(required=False, allow_null=True)

    # Relaciones
    contratista_nombre = serializers.CharField(source='contratista.nombre_completo', read_only=True)
    supervisor_nombre = serializers.CharField(source='supervisor.nombre_completo', read_only=True, allow_null=True)
    rp_numero = serializers.CharField(source='registro_presupuestal.numero_rp', read_only=True, allow_null=True)

    # Campos calculados
    valor_final = serializers.SerializerMethodField()
    saldo_por_ejecutar = serializers.SerializerMethodField()

    class Meta:
        model = ContratoModel
        fields = [
            'id',
            'numero_contrato',
            'proceso_contratacion',
            'objeto_contractual',
            'tipo_contratacion',
            'tipo_contratacion_display',
            'estado',
            'estado_display',
            'valor_total',
            'valor_anticipo',
            'valor_adiciones',
            'valor_final',
            'saldo_por_ejecutar',
            'fecha_suscripcion',
            'fecha_inicio',
            'fecha_terminacion',
            'plazo_dias',
            'contratista',
            'contratista_nombre',
            'supervisor',
            'supervisor_nombre',
            'registro_presupuestal',
            'rp_numero',
            'empresa',
            'creado_por',
            'fecha_creacion',
            'fecha_actualizacion',
        ]
        read_only_fields = [
            'id',
            'fecha_creacion',
            'fecha_actualizacion',
            'creado_por',
        ]

    def get_valor_final(self, obj):
        """Valor total + adiciones"""
        return obj.valor_total + obj.valor_adiciones

    def get_saldo_por_ejecutar(self, obj):
        """Placeholder - se calculará con pagos realizados"""
        return obj.valor_total + obj.valor_adiciones

    def validate(self, data):
        """Validaciones de negocio"""
        # Validar fechas
        if data.get('fecha_inicio') and data.get('fecha_terminacion'):
            if data['fecha_inicio'] > data['fecha_terminacion']:
                raise serializers.ValidationError({
                    'fecha_terminacion': 'La fecha de terminación debe ser posterior a la fecha de inicio'
                })

        # Validar anticipo no mayor al valor total
        if data.get('valor_anticipo', 0) > data.get('valor_total', 0):
            raise serializers.ValidationError({
                'valor_anticipo': 'El anticipo no puede ser mayor al valor total del contrato'
            })

        # Validar tipo de beneficiario del contratista
        contratista = data.get('contratista')
        if contratista and contratista.tipo_beneficiario not in TIPOS_CONTRATISTA:
            raise serializers.ValidationError({
                'contratista': (
                    f"El beneficiario '{contratista.nombre_completo}' tiene tipo "
                    f"'{contratista.get_tipo_beneficiario_display()}', que no es válido como contratista. "
                    f"Use un beneficiario de tipo: Contratista, Consorcio/Unión Temporal, ESAL, "
                    f"Interventor, Persona Natural Independiente, Proveedor o Entidad Pública."
                )
            })

        # Validar tipo de beneficiario del supervisor
        supervisor = data.get('supervisor')
        if supervisor and supervisor.tipo_beneficiario not in TIPOS_SUPERVISOR:
            raise serializers.ValidationError({
                'supervisor': (
                    f"El beneficiario '{supervisor.nombre_completo}' tiene tipo "
                    f"'{supervisor.get_tipo_beneficiario_display()}', que no es válido como supervisor. "
                    f"El supervisor debe ser un Empleado de la entidad."
                )
            })

        return data


    def create(self, validated_data):
        """Establecer usuario y empresa del request"""
        request = self.context.get('request')
        if request and request.user:
            validated_data['creado_por'] = request.user
            if hasattr(request.user, 'empresa'):
                validated_data['empresa'] = request.user.empresa
        return super().create(validated_data)


class ContratoDetailSerializer(ContratoSerializer):
    """Serializer detallado para Contrato con relaciones anidadas"""

    garantias = GarantiaSerializer(many=True, read_only=True)
    modificaciones = ModificacionContratoSerializer(many=True, read_only=True)

    class Meta(ContratoSerializer.Meta):
        fields = ContratoSerializer.Meta.fields + [
            'garantias',
            'modificaciones',
        ]
