"""
Serializers para Escala de Viáticos y sus rangos.
"""
from rest_framework import serializers

from ...infrastructure.models.escala_viaticos import EscalaViaticos, RangoEscalaViaticos


class RangoEscalaViaticosSerializer(serializers.ModelSerializer):
    class Meta:
        model = RangoEscalaViaticos
        fields = [
            'id', 'numero', 'salario_desde', 'salario_hasta',
            'valor_diario_dentro_depto', 'valor_diario_fuera_depto',
        ]
        read_only_fields = ['id']


class EscalaViaticosSerializer(serializers.ModelSerializer):
    rangos = RangoEscalaViaticosSerializer(many=True, read_only=True)

    class Meta:
        model = EscalaViaticos
        fields = [
            'id', 'empresa', 'vigencia', 'numero_resolucion',
            'fecha_resolucion', 'activa', 'rangos',
            'fecha_creacion', 'fecha_actualizacion',
        ]
        read_only_fields = ['id', 'empresa', 'fecha_creacion', 'fecha_actualizacion']


class EscalaViaticosCreateSerializer(serializers.ModelSerializer):
    rangos = RangoEscalaViaticosSerializer(many=True)

    class Meta:
        model = EscalaViaticos
        fields = [
            'vigencia', 'numero_resolucion', 'fecha_resolucion', 'activa', 'rangos',
        ]

    def validate_rangos(self, value):
        if not value:
            raise serializers.ValidationError("Debe incluir al menos un rango de escala.")
        numeros = [r['numero'] for r in value]
        if len(numeros) != len(set(numeros)):
            raise serializers.ValidationError("Los números de rango no pueden repetirse.")
        return value

    def create(self, validated_data):
        rangos_data = validated_data.pop('rangos')
        empresa = self.context['request'].user.empresa
        validated_data['empresa'] = empresa
        escala = EscalaViaticos.objects.create(**validated_data)
        for rango_data in rangos_data:
            RangoEscalaViaticos.objects.create(escala=escala, **rango_data)
        return escala

    def update(self, instance, validated_data):
        rangos_data = validated_data.pop('rangos', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if rangos_data is not None:
            instance.rangos.all().delete()
            for rango_data in rangos_data:
                RangoEscalaViaticos.objects.create(escala=instance, **rango_data)

        return instance
