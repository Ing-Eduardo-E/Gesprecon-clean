"""
Serializers para gestión SuperAdmin de Catálogos Maestros
"""
from rest_framework import serializers
from apps.presupuestal.infrastructure.models import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)


class CatalogoMaestroSerializer(serializers.Serializer):
    """
    Serializer genérico para catálogos maestros (lectura)
    """
    id = serializers.IntegerField(read_only=True)
    codigo_completo = serializers.CharField()
    nombre_cuenta = serializers.CharField()
    nivel = serializers.IntegerField()
    tipo = serializers.CharField()
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class CrearRubroMaestroSerializer(serializers.Serializer):
    """
    Serializer para crear un nuevo rubro en catálogo maestro
    """
    tipo_catalogo = serializers.ChoiceField(
        choices=['CCPET_INGRESOS', 'CCPET_GASTOS', 'EICE_INGRESOS', 'EICE_GASTOS'],
        help_text="Tipo de catálogo donde se creará el rubro"
    )
    codigo_completo = serializers.CharField(
        max_length=50,
        help_text="Código presupuestal completo (ej: 1.2.3.4)"
    )
    nombre_cuenta = serializers.CharField(
        max_length=500,
        help_text="Descripción del rubro presupuestal"
    )
    nivel = serializers.IntegerField(
        min_value=1,
        max_value=10,
        help_text="Nivel jerárquico del código"
    )
    tipo = serializers.ChoiceField(
        choices=[('A', 'Auxiliar'), ('C', 'Cuenta Final')],
        help_text="Tipo de cuenta: A=Auxiliar, C=Cuenta Final"
    )

    def validate_codigo_completo(self, value):
        """Validar formato del código"""
        if not value:
            raise serializers.ValidationError("El código es requerido")

        # Validar que el código no esté vacío después de strip
        value = value.strip()
        if not value:
            raise serializers.ValidationError("El código no puede estar vacío")

        return value

    def validate(self, attrs):
        """Validaciones a nivel de objeto"""
        tipo_catalogo = attrs.get('tipo_catalogo')
        codigo = attrs.get('codigo_completo')

        # Validar que no exista el código en el catálogo especificado
        model_map = {
            'CCPET_INGRESOS': CatalogoCCPETIngresos,
            'CCPET_GASTOS': CatalogoCCPETGastos,
            'EICE_INGRESOS': CatalogoEICEIngresos,
            'EICE_GASTOS': CatalogoEICEGastos,
        }

        model = model_map.get(tipo_catalogo)
        if model and model.objects.filter(codigo_completo=codigo).exists():
            raise serializers.ValidationError({
                'codigo_completo': f'El código {codigo} ya existe en {tipo_catalogo}'
            })

        # Validar nivel según la estructura del código
        nivel = attrs.get('nivel')
        partes_codigo = codigo.split('.')
        if len(partes_codigo) != nivel:
            raise serializers.ValidationError({
                'nivel': f'El nivel {nivel} no coincide con la estructura del código {codigo}'
            })

        return attrs


class ActualizarRubroMaestroSerializer(serializers.Serializer):
    """
    Serializer para actualizar rubro existente en catálogo maestro
    """
    nombre_cuenta = serializers.CharField(
        max_length=500,
        required=False,
        help_text="Nueva descripción del rubro"
    )
    tipo = serializers.ChoiceField(
        choices=[('A', 'Auxiliar'), ('C', 'Cuenta Final')],
        required=False,
        help_text="Tipo de cuenta: A=Auxiliar, C=Cuenta Final"
    )


class ImportarCatalogosSerializer(serializers.Serializer):
    """
    Serializer para importación masiva de catálogos desde CSV
    
    Modos disponibles:
    - AGREGAR_NUEVOS: Solo importa rubros que NO existen (comparación por código)
    - AGREGAR: Actualiza rubros existentes y agrega nuevos
    
    Nota: Si desea "empezar de cero", debe eliminar los rubros existentes primero
    y luego importar la plantilla (los IDs comenzarán desde 1)
    """
    tipo_catalogo = serializers.ChoiceField(
        choices=['CCPET_INGRESOS', 'CCPET_GASTOS', 'EICE_INGRESOS', 'EICE_GASTOS'],
        help_text="Tipo de catálogo a importar"
    )
    modo = serializers.ChoiceField(
        choices=[
            ('AGREGAR_NUEVOS', 'Agregar solo rubros nuevos (recomendado)'),
            ('AGREGAR', 'Agregar y actualizar todos los rubros'),
        ],
        default='AGREGAR_NUEVOS',
        help_text="Modo de importación"
    )
    archivo_csv = serializers.FileField(
        help_text="Archivo CSV con estructura: codigo_completo,nombre_cuenta,nivel,tipo"
    )
    validar_solo = serializers.BooleanField(
        default=False,
        help_text="Si es True, solo valida sin guardar"
    )

    def validate_archivo_csv(self, value):
        """Validar que el archivo sea CSV"""
        if not value.name.endswith('.csv'):
            raise serializers.ValidationError("El archivo debe ser CSV")

        # Validar tamaño máximo (10MB)
        if value.size > 10 * 1024 * 1024:
            raise serializers.ValidationError("El archivo no puede exceder 10MB")

        return value


class ResultadoImportacionSerializer(serializers.Serializer):
    """
    Serializer para respuesta de importación masiva
    """
    tipo_catalogo = serializers.CharField()
    modo = serializers.CharField()
    total_filas = serializers.IntegerField()
    exitosos = serializers.IntegerField()
    omitidos = serializers.IntegerField()
    errores = serializers.IntegerField()
    validacion_solo = serializers.BooleanField()
    detalles_errores = serializers.ListField(
        child=serializers.DictField(),
        required=False
    )
    mensaje = serializers.CharField()


class EliminarCatalogoSerializer(serializers.Serializer):
    """
    Serializer para eliminación masiva de catálogo (eliminación física)
    """
    tipo_catalogo = serializers.ChoiceField(
        choices=['CCPET_INGRESOS', 'CCPET_GASTOS', 'EICE_INGRESOS', 'EICE_GASTOS'],
        help_text="Tipo de catálogo a eliminar"
    )
    confirmar = serializers.BooleanField(
        help_text="Confirmación requerida para proceder"
    )

    def validate_confirmar(self, value):
        """Validar confirmación"""
        if not value:
            raise serializers.ValidationError(
                "Debe confirmar la eliminación del catálogo"
            )
        return value


class EstadisticasCatalogoMaestroSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de catálogos maestros
    """
    tipo_catalogo = serializers.CharField()
    total_rubros = serializers.IntegerField()
    por_nivel = serializers.DictField(
        child=serializers.IntegerField()
    )
    cuentas_finales = serializers.IntegerField()
    cuentas_auxiliares = serializers.IntegerField()
