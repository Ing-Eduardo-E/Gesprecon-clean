from rest_framework import serializers
from datetime import date
from apps.comun.serializers.fields import NaiveDateField
from .models import CentroCostoCatalogo, DistribucionCentroCostoVigencia, FestivoEmpresa, TipoFestivo, ConfigEstampilla, ConfigRetencionTributaria
from apps.comun.utils import festivos_colombianos, dias_laborales


class CentroCostoCatalogoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CentroCostoCatalogo
        fields = ['id', 'codigo', 'nombre', 'descripcion', 'es_servicio_publico', 'orden', 'activo']
        read_only_fields = ['id']


class DistribucionCentroCostoVigenciaSerializer(serializers.ModelSerializer):
    centro_costo = CentroCostoCatalogoSerializer(read_only=True)
    centro_costo_id = serializers.PrimaryKeyRelatedField(
        queryset=CentroCostoCatalogo.objects.filter(es_servicio_publico=True),
        source='centro_costo',
        write_only=True
    )
    codigo = serializers.CharField(source='centro_costo.codigo', read_only=True)
    nombre_centro = serializers.CharField(source='centro_costo.nombre', read_only=True)

    class Meta:
        model = DistribucionCentroCostoVigencia
        fields = [
            'id', 'empresa', 'vigencia', 'centro_costo', 'centro_costo_id',
            'codigo', 'nombre_centro', 'activo', 'porcentaje_aporte'
        ]
        read_only_fields = ['id']


class DistribucionResumenSerializer(serializers.Serializer):
    vigencia_id = serializers.IntegerField()
    vigencia_anio = serializers.IntegerField()
    empresa_id = serializers.IntegerField()
    distribucion = serializers.ListField(child=serializers.DictField())
    total_porcentaje = serializers.DecimalField(max_digits=6, decimal_places=2)
    es_valido = serializers.BooleanField()


class GuardarDistribucionSerializer(serializers.Serializer):
    vigencia_id = serializers.IntegerField()
    centros = serializers.ListField(
        child=serializers.DictField(),
        min_length=1
    )

    def validate_centros(self, centros):
        total = sum(
            float(c.get('porcentaje_aporte', 0))
            for c in centros
            if c.get('activo', True)
        )
        if round(total, 2) != 100.00:
            raise serializers.ValidationError(
                f'La suma de porcentajes de servicios activos debe ser 100%. Actualmente: {total:.2f}%'
            )
        return centros


# ==========================================
# SERIALIZERS DE DÍAS HÁBILES
# ==========================================

class FestivoNacionalSerializer(serializers.Serializer):
    """Serializer para festivos nacionales (solo lectura)"""
    fecha = NaiveDateField()
    nombre = serializers.CharField()
    tipo = serializers.ChoiceField(choices=TipoFestivo.choices)
    es_ley_emiliani = serializers.BooleanField()


class FestivoEmpresaSerializer(serializers.ModelSerializer):
    """Serializer para festivos de empresa (CRUD)"""

    class Meta:
        model = FestivoEmpresa
        fields = [
            'id', 'empresa', 'fecha', 'nombre', 'descripcion',
            'es_recurrente', 'activo', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'empresa', 'created_at', 'updated_at']


class ValidarFechaResponseSerializer(serializers.Serializer):
    """Response de validación de fecha"""
    fecha = NaiveDateField()
    dia_semana = serializers.CharField()
    es_fin_de_semana = serializers.BooleanField()
    es_festivo = serializers.BooleanField()
    nombre_festivo = serializers.CharField(allow_null=True)
    es_dia_habil = serializers.BooleanField()
    fecha_sugerida = NaiveDateField(allow_null=True, required=False)


class CalcularDiasHabilesSerializer(serializers.Serializer):
    """Serializer para calcular días hábiles"""
    fecha_inicio = NaiveDateField()
    dias = serializers.IntegerField(min_value=-365, max_value=365)


class CalcularDiasHabilesResponseSerializer(serializers.Serializer):
    """Response para cálculo de días hábiles"""
    fecha_inicio = NaiveDateField()
    dias_habiles = serializers.IntegerField()
    fecha_resultado = NaiveDateField()
    info_resultado = ValidarFechaResponseSerializer()


class ContarDiasHabilesSerializer(serializers.Serializer):
    """Serializer para contar días hábiles entre fechas"""
    fecha_inicio = NaiveDateField()
    fecha_fin = NaiveDateField()

    def validate(self, data):
        if data['fecha_inicio'] >= data['fecha_fin']:
            raise serializers.ValidationError(
                "La fecha de inicio debe ser anterior a la fecha de fin."
            )
        return data


class ContarDiasHabilesResponseSerializer(serializers.Serializer):
    """Response para conteo de días hábiles"""
    fecha_inicio = NaiveDateField()
    fecha_fin = NaiveDateField()
    dias_habiles = serializers.IntegerField()
    dias_calendario = serializers.IntegerField()


class CalendarioMesSerializer(serializers.Serializer):
    """Serializer para calendario mensual"""
    año = serializers.IntegerField()
    mes = serializers.IntegerField()
    total_dias = serializers.IntegerField()
    dias_habiles = serializers.IntegerField()
    dias_no_habiles = serializers.IntegerField()
    calendario = ValidarFechaResponseSerializer(many=True)


class ConfigEstampillaSerializer(serializers.ModelSerializer):
    """Serializer para estampillas fiscales configurables por entidad."""
    cuenta_codigo  = serializers.CharField(source='cuenta_contable.codigo',      read_only=True)
    cuenta_nombre  = serializers.CharField(source='cuenta_contable.denominacion', read_only=True)
    base_aplicacion_display = serializers.CharField(source='get_base_aplicacion_display', read_only=True)

    class Meta:
        model  = ConfigEstampilla
        fields = [
            'id',
            'nombre',
            'descripcion',
            'tasa',
            'base_aplicacion',
            'base_aplicacion_display',
            'cuenta_contable',
            'cuenta_codigo',
            'cuenta_nombre',
            'activa',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class ConfigRetencionTributariaSerializer(serializers.ModelSerializer):
    """Serializer para retenciones tributarias configurables por entidad."""
    cuenta_codigo  = serializers.CharField(source='cuenta_contable.codigo',      read_only=True)
    cuenta_nombre  = serializers.CharField(source='cuenta_contable.denominacion', read_only=True)
    tipo_display             = serializers.CharField(source='get_tipo_display',             read_only=True)
    base_aplicacion_display  = serializers.CharField(source='get_base_aplicacion_display',  read_only=True)

    class Meta:
        model  = ConfigRetencionTributaria
        fields = [
            'id',
            'nombre',
            'tipo',
            'tipo_display',
            'descripcion',
            'tasa',
            'base_aplicacion',
            'base_aplicacion_display',
            'cuenta_contable',
            'cuenta_codigo',
            'cuenta_nombre',
            'activa',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
