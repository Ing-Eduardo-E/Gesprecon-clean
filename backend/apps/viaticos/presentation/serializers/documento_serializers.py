"""
Serializers para Documento de Viáticos.
"""
from rest_framework import serializers

from ...infrastructure.models.documento_viatico import DocumentoViatico


class DocumentoViaticoSerializer(serializers.ModelSerializer):
    tipo_documento_display = serializers.CharField(
        source='get_tipo_documento_display', read_only=True,
    )
    estado_display = serializers.CharField(
        source='get_estado_display', read_only=True,
    )

    class Meta:
        model = DocumentoViatico
        fields = [
            'id', 'comision', 'tipo_documento', 'tipo_documento_display',
            'numero_documento', 'plantilla_usada',
            'hash_archivo', 'estado', 'estado_display',
            'version', 'creado_por', 'fecha_creacion',
        ]
        read_only_fields = ['id', 'fecha_creacion']
