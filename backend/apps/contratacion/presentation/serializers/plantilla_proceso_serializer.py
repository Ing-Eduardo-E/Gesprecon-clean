"""
Serializer para Plantilla de Proceso de Contratación
"""
from rest_framework import serializers

from ...infrastructure.models.plantilla_proceso_model import PlantillaProcesoModel


class PlantillaProcesoSerializer(serializers.ModelSerializer):
    """
    Serializer para PlantillaProcesoModel.

    Campos empresa y creado_por son asignados automáticamente en el ViewSet
    (no se envían en el payload de creación).
    """

    tipo_contratacion_display = serializers.CharField(
        source='get_tipo_contratacion_display', read_only=True
    )
    modalidad_seleccion_display = serializers.CharField(
        source='get_modalidad_seleccion_display', read_only=True
    )
    creado_por_nombre = serializers.SerializerMethodField()
    plazo_meses_aproximado = serializers.FloatField(read_only=True, allow_null=True)

    class Meta:
        model = PlantillaProcesoModel
        fields = [
            'id',
            'nombre',
            'descripcion',
            # Clasificación
            'tipo_contratacion',
            'tipo_contratacion_display',
            'modalidad_seleccion',
            'modalidad_seleccion_display',
            # Contenido
            'objeto_template',
            'justificacion_template',
            'justificacion_tecnica_template',
            'justificacion_legal_template',
            'justificacion_economica_template',
            'obligaciones_contratista',
            'obligaciones_contratante',
            # Condiciones
            'plazo_dias',
            'plazo_meses_aproximado',
            'forma_pago',
            # Control
            'activa',
            # Multi-tenant (read-only: se asigna desde el usuario)
            'empresa',
            # Auditoría
            'creado_por',
            'creado_por_nombre',
            'fecha_creacion',
            'fecha_actualizacion',
        ]
        read_only_fields = [
            'id',
            'empresa',
            'creado_por',
            'fecha_creacion',
            'fecha_actualizacion',
            'tipo_contratacion_display',
            'modalidad_seleccion_display',
            'plazo_meses_aproximado',
        ]

    def get_creado_por_nombre(self, obj):
        """Retorna el nombre completo del creador."""
        if not obj.creado_por:
            return None
        if hasattr(obj.creado_por, 'get_full_name'):
            return obj.creado_por.get_full_name() or obj.creado_por.username
        return str(obj.creado_por)
