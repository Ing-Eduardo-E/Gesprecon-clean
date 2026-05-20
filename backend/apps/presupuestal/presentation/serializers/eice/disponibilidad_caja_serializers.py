"""
Serializers para Disponibilidad de Caja EICE
"""
from rest_framework import serializers
from apps.presupuestal.models import DisponibilidadCajaEICE


class DisponibilidadCajaListSerializer(serializers.ModelSerializer):
    vigencia_anio = serializers.IntegerField(source='vigencia.anio', read_only=True)
    empresa_nombre = serializers.CharField(source='empresa.razon_social', read_only=True)
    created_by_nombre = serializers.CharField(source='created_by.get_full_name', read_only=True)

    class Meta:
        model = DisponibilidadCajaEICE
        fields = [
            'id', 'empresa', 'vigencia', 'vigencia_anio', 'empresa_nombre',
            'saldo_bancos', 'saldo_caja', 'inversiones_temporales',
            'otros_recursos', 'total_disponibilidad_inicial',
            'disponibilidad_final_proyectada', 'disponibilidad_final_real',
            'fecha_corte', 'aprobado', 'certificado_por',
            'created_by_nombre', 'created_at', 'updated_at',
        ]
        read_only_fields = ['total_disponibilidad_inicial', 'created_at', 'updated_at']


class DisponibilidadCajaDetailSerializer(DisponibilidadCajaListSerializer):
    class Meta(DisponibilidadCajaListSerializer.Meta):
        fields = DisponibilidadCajaListSerializer.Meta.fields + ['observaciones']


class DisponibilidadCajaCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = DisponibilidadCajaEICE
        fields = [
            'vigencia', 'saldo_bancos', 'saldo_caja',
            'inversiones_temporales', 'otros_recursos',
            'disponibilidad_final_proyectada', 'fecha_corte',
            'certificado_por', 'observaciones',
        ]

    def validate(self, attrs):
        empresa = self.context['request'].user.empresa
        vigencia = attrs.get('vigencia')

        # Validar unicidad empresa + vigencia
        qs = DisponibilidadCajaEICE.objects.filter(empresa=empresa, vigencia=vigencia)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                'Ya existe una disponibilidad de caja para esta vigencia.'
            )
        return attrs

    def create(self, validated_data):
        request = self.context['request']
        validated_data['empresa'] = request.user.empresa
        validated_data['created_by'] = request.user
        return super().create(validated_data)
