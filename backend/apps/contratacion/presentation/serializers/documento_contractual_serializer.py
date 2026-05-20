"""
Serializer para Documento Contractual
"""
from rest_framework import serializers
from ...infrastructure.models import DocumentoContractualModel


class DocumentoContractualSerializer(serializers.ModelSerializer):
    """Serializer para DocumentoContractual"""

    # Display fields
    tipo_documento_display = serializers.CharField(source='get_tipo_documento_display', read_only=True)
    estado_display = serializers.CharField(source='get_estado_display', read_only=True)

    # Relaciones
    creado_por_nombre = serializers.CharField(source='creado_por.get_full_name', read_only=True, allow_null=True)
    aprobado_por_nombre = serializers.CharField(source='aprobado_por.get_full_name', read_only=True, allow_null=True)

    # URLs de descarga
    url_descarga = serializers.SerializerMethodField()

    class Meta:
        model = DocumentoContractualModel
        fields = [
            'id',
            'numero_documento',
            'nombre_documento',
            'tipo_documento',
            'tipo_documento_display',
            'proceso_contratacion',
            'estudio_previo',
            'contrato',
            'garantia',
            'ruta_archivo',
            'url_descarga',
            'hash_archivo',
            'tamano_archivo',
            'contenido_json',
            'plantilla_usada',
            'version',
            'documento_original',
            'es_version_actual',
            'estado',
            'estado_display',
            'aprobado_por',
            'aprobado_por_nombre',
            'fecha_aprobacion',
            'publicado_sec',
            'numero_publicacion_sec',
            'url_publicacion_sec',
            'fecha_publicacion_sec',
            'empresa',
            'creado_por',
            'creado_por_nombre',
            'fecha_creacion',
            'fecha_actualizacion',
            'observaciones',
        ]
        read_only_fields = [
            'id',
            'hash_archivo',
            'tamano_archivo',
            'fecha_creacion',
            'fecha_actualizacion',
            'creado_por',
            'aprobado_por',
            'fecha_aprobacion',
        ]

    def get_url_descarga(self, obj):
        """Generar URL de descarga del archivo"""
        if obj.ruta_archivo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.ruta_archivo.url)
        return None

    def validate(self, data):
        """Validar que al menos una asociación esté presente"""
        if not any([
            data.get('proceso_contratacion'),
            data.get('estudio_previo'),
            data.get('contrato'),
            data.get('garantia')
        ]):
            raise serializers.ValidationError({
                'non_field_errors': [
                    'El documento debe estar asociado al menos a un proceso, estudio previo, contrato o garantía'
                ]
            })
        return data

    def validate_numero_documento(self, value):
        """Validar que el número de documento sea único por empresa"""
        empresa = self.context.get('empresa')
        if empresa:
            qs = DocumentoContractualModel.objects.filter(
                empresa=empresa,
                numero_documento=value
            )
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    "Ya existe un documento con este número para la empresa."
                )
        return value

    def create(self, validated_data):
        """Establecer usuario y empresa del request"""
        request = self.context.get('request')
        if request and request.user:
            validated_data['creado_por'] = request.user
            if hasattr(request.user, 'empresa'):
                validated_data['empresa'] = request.user.empresa
        return super().create(validated_data)
