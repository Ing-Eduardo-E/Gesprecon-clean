"""
Serializers para Excedentes Financieros EICE
"""
from rest_framework import serializers
from apps.presupuestal.models import (
    ExcedenteFinancieroEICE,
    DistribucionExcedente,
)


class DistribucionExcedenteSerializer(serializers.ModelSerializer):
    tipo_distribucion_display = serializers.CharField(
        source='get_tipo_distribucion_display', read_only=True,
    )

    class Meta:
        model = DistribucionExcedente
        fields = [
            'id', 'tipo_distribucion', 'tipo_distribucion_display',
            'valor', 'porcentaje', 'beneficiario', 'observaciones',
        ]


class ExcedenteFinancieroListSerializer(serializers.ModelSerializer):
    vigencia_anio = serializers.IntegerField(source='vigencia.anio', read_only=True)
    empresa_nombre = serializers.CharField(source='empresa.razon_social', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)
    total_distribuido = serializers.SerializerMethodField()

    class Meta:
        model = ExcedenteFinancieroEICE
        fields = [
            'id', 'empresa', 'vigencia', 'vigencia_anio', 'empresa_nombre',
            'total_ingresos', 'total_gastos', 'excedente_bruto',
            'provisiones', 'excedente_neto',
            'estado', 'estado_display',
            'fecha_calculo', 'fecha_aprobacion', 'numero_acta_junta',
            'total_distribuido',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['excedente_bruto', 'excedente_neto', 'created_at', 'updated_at']

    def get_total_distribuido(self, obj):
        from django.db.models import Sum
        result = obj.distribuciones.aggregate(total=Sum('valor'))
        return result['total'] or 0


class ExcedenteFinancieroDetailSerializer(ExcedenteFinancieroListSerializer):
    distribuciones = DistribucionExcedenteSerializer(many=True, read_only=True)

    class Meta(ExcedenteFinancieroListSerializer.Meta):
        fields = ExcedenteFinancieroListSerializer.Meta.fields + [
            'observaciones', 'distribuciones',
        ]


class ExcedenteFinancieroCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExcedenteFinancieroEICE
        fields = [
            'vigencia', 'total_ingresos', 'total_gastos',
            'provisiones', 'fecha_calculo', 'observaciones',
        ]

    def validate(self, attrs):
        empresa = self.context['request'].user.empresa
        vigencia = attrs.get('vigencia')

        qs = ExcedenteFinancieroEICE.objects.filter(empresa=empresa, vigencia=vigencia)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                'Ya existe un excedente financiero para esta vigencia.'
            )
        return attrs

    def create(self, validated_data):
        request = self.context['request']
        validated_data['empresa'] = request.user.empresa
        instance = super().create(validated_data)
        instance.calcular()
        return instance

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        instance.calcular()
        return instance


class DistribuirExcedenteSerializer(serializers.Serializer):
    distribuciones = DistribucionExcedenteSerializer(many=True)

    def validate_distribuciones(self, distribuciones):
        if not distribuciones:
            raise serializers.ValidationError('Debe incluir al menos una distribución.')

        total_porcentaje = sum(d['porcentaje'] for d in distribuciones)
        if total_porcentaje > 100:
            raise serializers.ValidationError(
                f'El total de porcentajes ({total_porcentaje}%) excede el 100%.'
            )
        return distribuciones
