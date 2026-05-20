"""
Serializer: DistribucionSerializer

Serializador DRF para DistribucionCentroCostosModel.
"""
from decimal import Decimal
from rest_framework import serializers

from ...infrastructure.models import DistribucionCentroCostosModel
from ...infrastructure.models import HistoricoDistribucionModel
from ...application.dtos.distribucion_dto import (
    ValidacionResultDTO,
    DistribucionItemDTO,
    DistribucionPorVigenciaDTO,
)


class CentroCostoInlineSerializer(serializers.Serializer):
    """Serializer inline para datos de centro de costos"""

    id = serializers.IntegerField()
    codigo = serializers.CharField()
    nombre = serializers.CharField()

    def to_representation(self, instance):
        """Representación simplificada"""
        if hasattr(instance, 'id'):
            return {
                'id': instance.id,
                'codigo': instance.codigo,
                'nombre': instance.nombre,
            }
        return instance


class VigenciaInlineSerializer(serializers.Serializer):
    """Serializer inline para datos de vigencia"""

    id = serializers.IntegerField()
    anio = serializers.IntegerField()

    def to_representation(self, instance):
        """Representación simplificada"""
        if hasattr(instance, 'id'):
            return {
                'id': instance.id,
                'anio': instance.anio,
            }
        return instance


class DistribucionSerializer(serializers.ModelSerializer):
    """
    Serializer para DistribucionCentroCostosModel

    Maneja la serialización y deserialización de distribuciones.
    """

    clave_compuesta = serializers.ReadOnlyField(source='clave_compuesta')
    nombre_centro_costo = serializers.SerializerMethodField()
    codigo_centro_costo = serializers.SerializerMethodField()
    nombre_vigencia = serializers.SerializerMethodField()
    anio_vigencia = serializers.SerializerMethodField()
    centro_costo = CentroCostoInlineSerializer(read_only=True)
    vigencia = VigenciaInlineSerializer(read_only=True)

    class Meta:
        model = DistribucionCentroCostosModel
        fields = [
            'id',
            'empresa',
            'vigencia',
            'centro_costo',
            'porcentaje',
            'activo',
            'created_at',
            'updated_at',
            'clave_compuesta',
            'nombre_centro_costo',
            'codigo_centro_costo',
            'nombre_vigencia',
            'anio_vigencia',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_nombre_centro_costo(self, obj):
        """Obtiene el nombre del centro de costos"""
        if obj.centro_costo:
            return obj.centro_costo.nombre
        return None

    def get_codigo_centro_costo(self, obj):
        """Obtiene el código del centro de costos"""
        if obj.centro_costo:
            return obj.centro_costo.codigo
        return None

    def get_nombre_vigencia(self, obj):
        """Obtiene el nombre de la vigencia"""
        if obj.vigencia:
            return str(obj.vigencia)
        return None

    def get_anio_vigencia(self, obj):
        """Obtiene el año de la vigencia"""
        if obj.vigencia:
            return obj.vigencia.anio
        return None

    def validate_porcentaje(self, value):
        """Valida que el porcentaje esté en rango válido"""
        if value < Decimal('0'):
            raise serializers.ValidationError("El porcentaje no puede ser negativo")
        if value > Decimal('100'):
            raise serializers.ValidationError("El porcentaje no puede superar el 100%")
        return value


class DistribucionCrearSerializer(serializers.Serializer):
    """
    Serializer para crear una nueva Distribucion
    """

    vigencia = serializers.IntegerField()
    centro_costo = serializers.IntegerField()
    porcentaje = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal('0'),
        max_value=Decimal('100')
    )
    activo = serializers.BooleanField(default=True)


class DistribucionActualizarSerializer(serializers.Serializer):
    """
    Serializer para actualizar una Distribucion existente
    """

    porcentaje = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        required=False,
        min_value=Decimal('0'),
        max_value=Decimal('100')
    )
    activo = serializers.BooleanField(required=False)


class DistribucionItemSerializer(serializers.Serializer):
    """Serializer para items de distribución"""

    id = serializers.IntegerField(read_only=True)
    centro_costo_id = serializers.IntegerField(source='centro_costo.id', read_only=True)
    codigo_centro_costo = serializers.CharField(source='centro_costo.codigo', read_only=True)
    nombre_centro_costo = serializers.CharField(source='centro_costo.nombre', read_only=True)
    porcentaje = serializers.DecimalField(max_digits=5, decimal_places=2)
    activo = serializers.BooleanField()


class DistribucionPorVigenciaSerializer(serializers.Serializer):
    """
    Serializer para distribución por vigencia

    Representa todas las distribuciones de una empresa y vigencia.
    """

    empresa_id = serializers.IntegerField()
    vigencia_id = serializers.IntegerField()
    vigencia_anio = serializers.IntegerField(allow_null=True)
    distribuciones = DistribucionItemSerializer(many=True)
    total_porcentaje = serializers.DecimalField(max_digits=6, decimal_places=2)
    total_centros = serializers.IntegerField()
    centros_activos = serializers.IntegerField()
    es_completa = serializers.BooleanField()
    es_valida = serializers.BooleanField()
    porcentaje_faltante = serializers.DecimalField(max_digits=6, decimal_places=2)
    porcentaje_excedente = serializers.DecimalField(max_digits=6, decimal_places=2)


class DistribucionConfigurarSerializer(serializers.Serializer):
    """
    Serializer para configurar distribuciones completas

    Permite enviar todas las distribuciones para una vigencia
    en una sola petición.
    """

    vigencia = serializers.IntegerField()
    centros = serializers.ListField(
        child=serializers.DictField(),
        min_length=1
    )

    def validate_centros(self, value):
        """Valida la estructura de distribuciones"""
        if not value:
            raise serializers.ValidationError("Debe haber al menos una distribución")

        for dist in value:
            if 'centro_costo_id' not in dist:
                raise serializers.ValidationError(
                    "Cada distribución debe tener 'centro_costo_id'"
                )
            if 'porcentaje' not in dist:
                raise serializers.ValidationError(
                    "Cada distribución debe tener 'porcentaje'"
                )

            # Validar rango de porcentaje
            porcentaje = Decimal(str(dist['porcentaje']))
            if porcentaje < 0 or porcentaje > 100:
                raise serializers.ValidationError(
                    f"Porcentaje inválido para centro '{dist['centro_costo_id']}': "
                    f"debe estar entre 0 y 100"
                )

        # Validar que la suma sea 100%
        total = sum(Decimal(str(d.get('porcentaje', 0))) for d in value)
        if abs(total - Decimal('100')) > Decimal('0.01'):
            raise serializers.ValidationError(
                f"La suma de porcentajes debe ser 100%. Total actual: {total}%"
            )

        return value


class ValidacionDistribucionSerializer(serializers.Serializer):
    """Serializer para resultados de validación"""

    es_valida = serializers.BooleanField()
    errores = serializers.ListField(child=serializers.CharField(), required=False)
    total_porcentaje = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        default=Decimal('0')
    )
    porcentaje_faltante = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        default=Decimal('0')
    )
    porcentaje_excedente = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        default=Decimal('0')
    )
    sugerencias = serializers.DictField(
        child=serializers.DecimalField(max_digits=6, decimal_places=2),
        required=False
    )

    @classmethod
    def from_dto(cls, dto: ValidacionResultDTO):
        """Crea el serializer desde un DTO"""
        return cls(data={
            'es_valida': dto.es_valida,
            'errores': dto.errores,
            'total_porcentaje': dto.total_porcentaje,
            'porcentaje_faltante': dto.porcentaje_faltante,
            'porcentaje_excedente': dto.porcentaje_excedente,
            'sugerencias': dto.sugerencias if hasattr(dto, 'sugerencias') else None,
        })


class HistoricoDistribucionSerializer(serializers.ModelSerializer):
    """Serializer para histórico de distribuciones"""

    vigencia_origen_anio = serializers.IntegerField(source='vigencia_origen.anio', read_only=True)
    vigencia_destino_anio = serializers.IntegerField(source='vigencia_destino.anio', read_only=True)

    class Meta:
        model = HistoricoDistribucionModel
        fields = [
            'id',
            'empresa',
            'vigencia_origen',
            'vigencia_destino',
            'numero_registros',
            'suma_porcentajes',
            'motivo',
            'usuario',
            'fecha_creacion',
            'vigencia_origen_anio',
            'vigencia_destino_anio',
        ]
        read_only_fields = ['id', 'fecha_creacion']


class CopiarDistribucionSerializer(serializers.Serializer):
    """Serializer para solicitud de copiar distribución"""

    vigencia_origen = serializers.IntegerField()
    vigencia_destino = serializers.IntegerField()
    centros = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        help_text="Si se omite, copia todos los centros"
    )
    motivo = serializers.CharField(required=False, allow_blank=True)
