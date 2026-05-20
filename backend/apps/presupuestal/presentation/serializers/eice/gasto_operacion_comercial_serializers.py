"""
Serializers para Gastos de Operación Comercial EICE
"""
from rest_framework import serializers
from apps.presupuestal.models import GastoOperacionComercialEICE


class GastoOperacionComercialListSerializer(serializers.ModelSerializer):
    vigencia_anio = serializers.IntegerField(source='vigencia.anio', read_only=True)
    empresa_nombre = serializers.CharField(source='empresa.razon_social', read_only=True)
    categoria_display = serializers.CharField(source='get_categoria_display', read_only=True)
    rubro_codigo = serializers.CharField(source='rubro.codigo', read_only=True)
    rubro_nombre = serializers.CharField(source='rubro.nombre', read_only=True)
    saldo_disponible = serializers.DecimalField(
        max_digits=20, decimal_places=2, read_only=True,
    )

    class Meta:
        model = GastoOperacionComercialEICE
        fields = [
            'id', 'empresa', 'vigencia', 'vigencia_anio', 'empresa_nombre',
            'rubro', 'rubro_codigo', 'rubro_nombre',
            'categoria', 'categoria_display',
            'valor_apropiado', 'valor_comprometido',
            'valor_obligado', 'valor_pagado',
            'saldo_disponible',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']


class GastoOperacionComercialDetailSerializer(GastoOperacionComercialListSerializer):
    class Meta(GastoOperacionComercialListSerializer.Meta):
        fields = GastoOperacionComercialListSerializer.Meta.fields + ['observaciones']


class GastoOperacionComercialCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = GastoOperacionComercialEICE
        fields = [
            'vigencia', 'rubro', 'categoria',
            'valor_apropiado', 'observaciones',
        ]

    def validate(self, attrs):
        empresa = self.context['request'].user.empresa
        vigencia = attrs.get('vigencia')
        rubro = attrs.get('rubro')

        qs = GastoOperacionComercialEICE.objects.filter(
            empresa=empresa, vigencia=vigencia, rubro=rubro,
        )
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError(
                'Ya existe un gasto de operación comercial para este rubro y vigencia.'
            )
        return attrs

    def create(self, validated_data):
        request = self.context['request']
        validated_data['empresa'] = request.user.empresa
        return super().create(validated_data)
