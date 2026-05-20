"""
Serializers para Configuración de Viáticos.
"""
from rest_framework import serializers

from ...infrastructure.models.configuracion_viaticos import ConfiguracionViaticos


class ConfiguracionViaticosSerializer(serializers.ModelSerializer):
    rubro_nombre = serializers.CharField(
        source='rubro_viaticos.nombre', read_only=True, default=''
    )
    rubro_codigo = serializers.CharField(
        source='rubro_viaticos.codigo', read_only=True, default=''
    )

    class Meta:
        model = ConfiguracionViaticos
        fields = [
            'id', 'empresa', 'autoridad_comisionante', 'cargo_autoridad',
            'dias_legalizacion', 'departamento_sede', 'municipio_sede',
            'rubro_viaticos', 'rubro_nombre', 'rubro_codigo',
            'fecha_creacion', 'fecha_actualizacion',
        ]
        read_only_fields = ['id', 'empresa', 'fecha_creacion', 'fecha_actualizacion']


class ConfiguracionViaticosUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConfiguracionViaticos
        fields = [
            'autoridad_comisionante', 'cargo_autoridad',
            'dias_legalizacion', 'departamento_sede', 'municipio_sede',
            'rubro_viaticos',
        ]
