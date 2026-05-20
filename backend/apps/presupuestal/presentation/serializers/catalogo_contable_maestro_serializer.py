"""
Serializers para gestión SuperAdmin de Catálogos Contables
"""
from rest_framework import serializers
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class CatalogoContableSerializer(serializers.ModelSerializer):
    """Serializer para lectura de catálogos contables"""
    class Meta:
        model = CatalogoContable
        fields = [
            'id', 'codigo', 'denominacion', 'tipo_entidad',
            'clase_contable', 'nivel', 'naturaleza',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CrearCuentaContableSerializer(serializers.Serializer):
    """Serializer para crear cuenta contable individual"""
    tipo_entidad = serializers.ChoiceField(
        choices=[('PUBLICA', 'Entidades Públicas'), ('EICE', 'Empresas EICE')]
    )
    codigo = serializers.CharField(
        max_length=20,
        help_text="Código de la cuenta contable"
    )
    denominacion = serializers.CharField(
        max_length=500,
        help_text="Denominación de la cuenta"
    )
    naturaleza = serializers.ChoiceField(
        choices=[('DEBITO', 'Débito'), ('CREDITO', 'Crédito')],
        required=False,
        allow_null=True,
        help_text="Naturaleza contable (se calcula automáticamente si no se especifica)"
    )
    descripcion = serializers.CharField(
        max_length=1000,
        required=False,
        allow_blank=True,
        help_text="Descripción adicional de la cuenta"
    )

    def validate_codigo(self, value):
        # Validar formato de código
        if not value.replace('.', '').replace('-', '').isdigit():
            raise serializers.ValidationError("El código debe contener solo números, puntos y guiones")
        return value


class ActualizarCuentaContableSerializer(serializers.Serializer):
    """Serializer para actualizar cuenta contable"""
    codigo = serializers.CharField(
        max_length=20,
        required=False,
        help_text="Código de la cuenta contable"
    )
    denominacion = serializers.CharField(
        max_length=500,
        required=False,
        help_text="Denominación de la cuenta"
    )

    def validate_codigo(self, value):
        if not value.replace('.', '').replace('-', '').isdigit():
            raise serializers.ValidationError("El código debe contener solo números, puntos y guiones")
        return value


class CatalogoContableMaestroSerializer(serializers.Serializer):
    """Serializer legacy - mantener por compatibilidad"""
    id = serializers.IntegerField(read_only=True)
    codigo = serializers.CharField()
    denominacion = serializers.CharField()
    tipo_entidad = serializers.CharField()
    clase_contable = serializers.IntegerField()
    nivel = serializers.IntegerField()
    naturaleza = serializers.CharField()
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class ImportarCatalogosContablesSerializer(serializers.Serializer):
    tipo_entidad = serializers.ChoiceField(
        choices=[('PUBLICA', 'Entidades Públicas'), ('EICE', 'Empresas EICE')],
        help_text="Tipo de entidad del catálogo"
    )
    modo = serializers.ChoiceField(
        choices=[
            ('AGREGAR_NUEVOS', 'Agregar solo cuentas nuevas (recomendado)'),
            ('AGREGAR', 'Agregar y actualizar todas las cuentas'),
        ],
        default='AGREGAR_NUEVOS',
        help_text="Modo de importación"
    )
    archivo_csv = serializers.FileField(
        help_text="Archivo CSV con estructura: CÓDIGO,DENOMINACIÓN"
    )
    validar_solo = serializers.BooleanField(
        default=False,
        help_text="Si es True, solo valida sin guardar"
    )

    def validate_archivo_csv(self, value):
        if not value.name.endswith('.csv'):
            raise serializers.ValidationError("El archivo debe ser CSV")
        if value.size > 10 * 1024 * 1024:
            raise serializers.ValidationError("El archivo no puede exceder 10MB")
        return value


class ResultadoImportacionContableSerializer(serializers.Serializer):
    tipo_entidad = serializers.CharField()
    modo = serializers.CharField()
    total_filas = serializers.IntegerField()
    exitosos = serializers.IntegerField()
    omitidos = serializers.IntegerField()
    errores = serializers.IntegerField()
    validacion_solo = serializers.BooleanField()
    detalles_errores = serializers.ListField(child=serializers.DictField(), required=False)
    mensaje = serializers.CharField()


class EliminarCatalogoContableSerializer(serializers.Serializer):
    tipo_entidad = serializers.ChoiceField(
        choices=[('PUBLICA', 'Entidades Públicas'), ('EICE', 'Empresas EICE')],
        help_text="Tipo de catálogo a eliminar"
    )
    confirmar = serializers.BooleanField(help_text="Confirmación requerida")

    def validate_confirmar(self, value):
        if not value:
            raise serializers.ValidationError("Debe confirmar la eliminación")
        return value


class EstadisticasCatalogoContableSerializer(serializers.Serializer):
    tipo_entidad = serializers.CharField()
    total_cuentas = serializers.IntegerField()
    por_clase = serializers.DictField(child=serializers.IntegerField())
    cuentas_debito = serializers.IntegerField()
    cuentas_credito = serializers.IntegerField()
