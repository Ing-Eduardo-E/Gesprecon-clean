"""
Serializer: CentroCostoSerializer

Serializador DRF para CentroCostoModel.
"""
from rest_framework import serializers

from ...infrastructure.models import CentroCostoModel
from ...domain.value_objects.tipo_entidad import TipoEntidad
from ...domain.value_objects.codigo_centro_costo import CodigoCentroCosto


class CentroCostoSerializer(serializers.ModelSerializer):
    """
    Serializer para CentroCostoModel

    Maneja la serialización y deserialización de centros de costos.
    """

    nombre_completo = serializers.ReadOnlyField(source='nombre_completo')
    nombre_tipo_entidad = serializers.SerializerMethodField()
    es_eice = serializers.SerializerMethodField()
    es_sgp = serializers.SerializerMethodField()
    es_sgr = serializers.SerializerMethodField()
    es_autonomo = serializers.SerializerMethodField()
    es_servicio_publico = serializers.SerializerMethodField()
    codigo_grupo = serializers.SerializerMethodField()

    class Meta:
        model = CentroCostoModel
        fields = [
            'id',
            'codigo',
            'nombre',
            'tipo_entidad',
            'descripcion',
            'orden',
            'activo',
            'created_at',
            'updated_at',
            'nombre_completo',
            'nombre_tipo_entidad',
            'es_eice',
            'es_sgp',
            'es_sgr',
            'es_autonomo',
            'es_servicio_publico',
            'codigo_grupo',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_nombre_tipo_entidad(self, obj):
        """Obtiene el nombre legible del tipo de entidad"""
        try:
            return TipoEntidad(obj.tipo_entidad).label
        except (ValueError, KeyError):
            return obj.tipo_entidad

    def get_es_eice(self, obj):
        """Verifica si el centro es de EICE"""
        return CodigoCentroCosto.es_eice(obj.codigo)

    def get_es_sgp(self, obj):
        """Verifica si el centro es de SGP"""
        return CodigoCentroCosto.es_sgp(obj.codigo)

    def get_es_sgr(self, obj):
        """Verifica si el centro es de SGR"""
        return CodigoCentroCosto.es_sgr(obj.codigo)

    def get_es_autonomo(self, obj):
        """Verifica si el centro es autónomo"""
        return CodigoCentroCosto.es_autonomo(obj.codigo)

    def get_es_servicio_publico(self, obj):
        """Verifica si el centro es servicio público"""
        return CodigoCentroCosto.es_servicio_publico(obj.codigo)

    def get_codigo_grupo(self, obj):
        """Obtiene el grupo del código"""
        return CodigoCentroCosto.obtener_grupo(obj.codigo)

    def validate_codigo(self, value):
        """Valida que el código sea válido"""
        if value not in CodigoCentroCosto.values:
            raise serializers.ValidationError(
                f"Código de centro de costos inválido: {value}. "
                f"Valores válidos: {list(CodigoCentroCosto.values)}"
            )
        return value

    def validate_tipo_entidad(self, value):
        """Valida que el tipo de entidad sea válido"""
        if value not in TipoEntidad.values:
            raise serializers.ValidationError(
                f"Tipo de entidad inválido: {value}. "
                f"Valores válidos: {list(TipoEntidad.values)}"
            )
        return value

    def validate(self, attrs):
        """Valida compatibilidad entre código y tipo de entidad"""
        codigo = attrs.get('codigo')
        tipo_entidad = attrs.get('tipo_entidad')

        if codigo and tipo_entidad:
            # Validar que el código sea compatible con el tipo de entidad
            codigos_permitidos = CodigoCentroCosto.obtener_por_tipo_entidad(tipo_entidad)
            if codigo not in codigos_permitidos:
                raise serializers.ValidationError({
                    'codigo': f"El código '{codigo}' no es válido para el tipo de entidad '{tipo_entidad}'"
                })

        return attrs


class CentroCostoCrearSerializer(serializers.Serializer):
    """
    Serializer para crear un nuevo CentroCosto

    No usa ModelSerializer porque requiere validación especial.
    """

    codigo = serializers.CharField(max_length=10)
    nombre = serializers.CharField(max_length=200)
    tipo_entidad = serializers.CharField(max_length=20)
    descripcion = serializers.CharField(required=False, allow_blank=True)
    orden = serializers.IntegerField(default=0)
    activo = serializers.BooleanField(default=True)

    def validate_codigo(self, value):
        """Valida el código"""
        if value not in CodigoCentroCosto.values:
            raise serializers.ValidationError(
                f"Código de centro de costos inválido: {value}"
            )
        return value

    def validate_tipo_entidad(self, value):
        """Valida el tipo de entidad"""
        if value not in TipoEntidad.values:
            raise serializers.ValidationError(
                f"Tipo de entidad inválido: {value}"
            )
        return value

    def validate(self, attrs):
        """Valida compatibilidad"""
        codigo = attrs.get('codigo')
        tipo_entidad = attrs.get('tipo_entidad')

        codigos_permitidos = CodigoCentroCosto.obtener_por_tipo_entidad(tipo_entidad)
        if codigo not in codigos_permitidos:
            raise serializers.ValidationError(
                f"El código '{codigo}' no es válido para el tipo de entidad '{tipo_entidad}'"
            )

        # Validar unicidad
        if CentroCostoModel.objects.filter(
            codigo=codigo,
            tipo_entidad=tipo_entidad
        ).exists():
            raise serializers.ValidationError({
                'codigo': f"Ya existe un centro de costos con código '{codigo}' "
                          f"para el tipo de entidad '{tipo_entidad}'"
            })

        return attrs


class CentroCostoActualizarSerializer(serializers.Serializer):
    """
    Serializer para actualizar un CentroCosto existente
    """

    nombre = serializers.CharField(max_length=200, required=False)
    descripcion = serializers.CharField(required=False, allow_blank=True)
    orden = serializers.IntegerField(required=False)
    activo = serializers.BooleanField(required=False)


class TipoEntidadSerializer(serializers.Serializer):
    """Serializer para lista de tipos de entidad"""

    valor = serializers.CharField()
    nombre = serializers.CharField()
    descripcion = serializers.CharField(required=False)

    def to_representation(self, instance):
        """Convierte TipoEntidad a representación"""
        if isinstance(instance, tuple):
            valor, nombre = instance
            return {
                'valor': valor,
                'nombre': nombre,
            }
        return super().to_representation(instance)


class CodigoCentroCostoSerializer(serializers.Serializer):
    """Serializer para lista de códigos de centro de costos"""

    valor = serializers.CharField()
    nombre = serializers.CharField()
    grupo = serializers.CharField()

    def to_representation(self, instance):
        """Convierte CodigoCentroCosto a representación"""
        if isinstance(instance, tuple):
            valor, nombre = instance
            return {
                'valor': valor,
                'nombre': nombre,
                'grupo': CodigoCentroCosto.obtener_grupo(valor),
            }
        return super().to_representation(instance)
