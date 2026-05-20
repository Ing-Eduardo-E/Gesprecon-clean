"""
Serializer para Proceso de Contratación
"""
from rest_framework import serializers
from ...infrastructure.models import ProcesoContratacionModel


class ProcesoContratacionSerializer(serializers.ModelSerializer):
    """Serializer para ProcesoContratacion"""

    # Campos de solo lectura calculados
    tipo_contratacion_display = serializers.CharField(source='get_tipo_contratacion_display', read_only=True)
    modalidad_seleccion_display = serializers.CharField(source='get_modalidad_seleccion_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)

    # Información de usuario
    creado_por_nombre = serializers.CharField(source='creado_por.get_full_name', read_only=True, allow_null=True)
    actualizado_por_nombre = serializers.CharField(source='actualizado_por.get_full_name', read_only=True, allow_null=True)
    
    # CDP asociado (etapa pre-contractual)
    cdp_numero = serializers.CharField(source='cdp.numero_cdp', read_only=True, allow_null=True)
    cdp_objeto = serializers.CharField(source='cdp.objeto_gasto', read_only=True, allow_null=True)
    cdp_valor = serializers.DecimalField(source='cdp.valor_total', max_digits=18, decimal_places=2, read_only=True, allow_null=True)

    class Meta:
        model = ProcesoContratacionModel
        fields = [
            'id',
            'numero_proceso',
            'objeto_contrato',
            'descripcion',
            # CDP (etapa pre-contractual)
            'cdp',
            'cdp_numero',
            'cdp_objeto',
            'cdp_valor',
            # Clasificación
            'tipo_contratacion',
            'tipo_contratacion_display',
            'modalidad_seleccion',
            'modalidad_seleccion_display',
            'estado',
            'estado_display',
            # Fechas
            'fecha_creacion',
            'fecha_publicacion',
            'fecha_adjudicacion',
            # Valores
            'valor_presupuesto',
            # Multi-tenant
            'empresa',
            # SEC
            'publicado_sec',
            'numero_publicacion_sec',
            # Metadatos
            'creado_por',
            'creado_por_nombre',
            'actualizado_por',
            'actualizado_por_nombre',
            'fecha_actualizacion',
        ]
        read_only_fields = [
            'id',
            'fecha_creacion',
            'fecha_actualizacion',
            'creado_por',
            'actualizado_por',
        ]

    def validate_numero_proceso(self, value):
        """Validar que el número de proceso sea único por empresa"""
        empresa = self.context.get('empresa')
        if empresa:
            qs = ProcesoContratacionModel.objects.filter(
                empresa=empresa,
                numero_proceso=value
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "Ya existe un proceso con este número para la empresa."
                )
        return value

    def create(self, validated_data):
        """Establecer empresa y usuario del request"""
        request = self.context.get('request')
        if request and request.user:
            validated_data['creado_por'] = request.user
            if hasattr(request.user, 'empresa'):
                validated_data['empresa'] = request.user.empresa
        return super().create(validated_data)

    def update(self, instance, validated_data):
        """Actualizar usuario que modifica"""
        request = self.context.get('request')
        if request and request.user:
            validated_data['actualizado_por'] = request.user
        return super().update(instance, validated_data)
