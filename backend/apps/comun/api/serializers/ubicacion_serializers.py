"""
Serializers para Departamento y Municipio.
"""
from rest_framework import serializers
from apps.comun.models import Departamento, Municipio


class MunicipioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Municipio
        fields = ['id', 'codigo_dane', 'nombre', 'departamento', 'activo']
        read_only_fields = ['id']


class DepartamentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Departamento
        fields = ['id', 'codigo_dane', 'nombre', 'activo']
        read_only_fields = ['id']


class DepartamentoConMunicipiosSerializer(serializers.ModelSerializer):
    """Departamento con lista anidada de municipios activos."""
    municipios = MunicipioSerializer(many=True, read_only=True)

    class Meta:
        model = Departamento
        fields = ['id', 'codigo_dane', 'nombre', 'activo', 'municipios']
        read_only_fields = ['id']
