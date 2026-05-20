"""
Serializer para Estudio Previo
"""
from rest_framework import serializers
from ...infrastructure.models import EstudioPrevioModel


class EstudioPrevioSerializer(serializers.ModelSerializer):
    """Serializer para EstudioPrevio"""

    # Display fields
    tipo_contratacion_display = serializers.CharField(source='get_tipo_contratacion_display', read_only=True)
    modalidad_seleccion_display = serializers.CharField(source='get_modalidad_seleccion_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)

    # Relaciones
    proceso_numero = serializers.CharField(source='proceso_contratacion.numero_proceso', read_only=True)
    elaborado_por_nombre = serializers.CharField(source='elaborado_por.get_full_name', read_only=True, allow_null=True)
    aprobado_por_nombre = serializers.CharField(source='aprobado_por.get_full_name', read_only=True, allow_null=True)
    
    # CDP asociado (etapa pre-contractual) - Relación principal
    cdp_numero = serializers.CharField(source='cdp.numero_cdp', read_only=True, allow_null=True)
    cdp_objeto = serializers.CharField(source='cdp.objeto_gasto', read_only=True, allow_null=True)
    cdp_valor = serializers.DecimalField(source='cdp.valor_total', max_digits=18, decimal_places=2, read_only=True, allow_null=True)
    
    # RP asociado (etapa contractual) - Se vincula después de adjudicación
    rp_numero = serializers.CharField(source='registro_presupuestal.numero_rp', read_only=True, allow_null=True)

    class Meta:
        model = EstudioPrevioModel
        fields = [
            'id',
            'numero_estudio',
            'proceso_contratacion',
            'proceso_numero',
            'objeto_estudio',
            'justificacion',
            # Justificación dividida
            'justificacion_tecnica',
            'justificacion_legal',
            'justificacion_economica',
            'tipo_contratacion',
            'tipo_contratacion_display',
            'modalidad_seleccion',
            'modalidad_seleccion_display',
            'estado',
            'estado_display',
            'especificaciones_tecnicas',
            'criterios_evaluacion',
            'analisis_sector',
            'analisis_mercado',
            'cronograma_proceso',
            'matriz_riesgos',
            # Condiciones contractuales
            'plazo_dias',
            'justificacion_plazo',
            'forma_pago',
            'obligaciones_contratista',
            'obligaciones_contratante',
            # Requisitos habilitantes
            'requisitos_juridicos',
            'requisitos_tecnicos',
            'requisitos_financieros',
            'valor_estimado',
            # CDP asociado (etapa pre-contractual)
            'cdp',
            'cdp_numero',
            'cdp_objeto',
            'cdp_valor',
            # RP asociado (etapa contractual)
            'registro_presupuestal',
            'rp_numero',
            # Multi-tenant
            'empresa',
            # Metadatos
            'fecha_elaboracion',
            'elaborado_por',
            'elaborado_por_nombre',
            'aprobado_por',
            'aprobado_por_nombre',
            'fecha_aprobacion',
            'fecha_creacion',
            'fecha_actualizacion',
        ]
        read_only_fields = [
            'id',
            'fecha_creacion',
            'fecha_actualizacion',
            'elaborado_por',
            'aprobado_por',
            'fecha_aprobacion',
        ]

    def validate_numero_estudio(self, value):
        """Validar que el número de estudio sea único por empresa"""
        empresa = self.context.get('empresa')
        if empresa:
            qs = EstudioPrevioModel.objects.filter(
                empresa=empresa,
                numero_estudio=value
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "Ya existe un estudio previo con este número para la empresa."
                )
        return value

    def create(self, validated_data):
        """Establecer usuario y empresa del request"""
        request = self.context.get('request')
        if request and request.user:
            validated_data['elaborado_por'] = request.user
            if hasattr(request.user, 'empresa'):
                validated_data['empresa'] = request.user.empresa
        return super().create(validated_data)
