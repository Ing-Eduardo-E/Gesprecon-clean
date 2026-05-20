"""
Serializers para Catálogos Presupuestales y Contables
"""
from rest_framework import serializers
from apps.presupuestal.infrastructure.models.catalogos_presupuestales import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)
from apps.presupuestal.infrastructure.models.catalogos_contables import (
    CatalogoContable,
    CatalogoContraloria,
)


class CatalogoPresupuestalSerializer(serializers.Serializer):
    """
    Serializer genérico para catálogos presupuestales.
    Funciona con todos los tipos de catálogo (CCPET/EICE, Ingresos/Gastos).
    """
    
    id = serializers.IntegerField(read_only=True)
    codigo_completo = serializers.CharField(max_length=50)
    nombre_cuenta = serializers.CharField(max_length=500)
    nivel = serializers.IntegerField()
    tipo = serializers.ChoiceField(choices=[('A', 'Auxiliar'), ('C', 'Cuenta Final')])
    
    # Metadatos
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)
    
    class Meta:
        fields = [
            'id', 'codigo_completo', 'nombre_cuenta', 'nivel', 'tipo',
            'created_at', 'updated_at'
        ]


class CatalogoContableSerializer(serializers.ModelSerializer):
    """
    Serializer para catálogos contables del Plan General de Contabilidad (CGN).
    """
    
    class Meta:
        model = CatalogoContable
        fields = [
            'id', 'codigo', 'denominacion', 'tipo_entidad',
            'clase_contable', 'nivel', 'naturaleza', 'descripcion',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CatalogoContraloriaSerializer(serializers.ModelSerializer):
    """
    Serializer para catálogos de contraloría.
    """
    
    class Meta:
        model = CatalogoContraloria
        fields = [
            'id', 'codigo', 'nombre', 'tipo_presupuesto',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class EstadisticasCatalogoSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de catálogos.
    """
    
    tipo_catalogo = serializers.CharField()
    total_rubros = serializers.IntegerField()
    por_nivel = serializers.DictField(child=serializers.IntegerField())
    cuentas_finales = serializers.IntegerField()
    cuentas_auxiliares = serializers.IntegerField()
