from rest_framework import serializers
from apps.autenticacion.models.autenticacion.rol import Rol

class RolSerializer(serializers.ModelSerializer):
    """Serializer básico para el modelo Rol"""
    
    class Meta:
        model = Rol
        fields = [
            'id',
            'codigo',
            'nombre',
            'descripcion',
            'nivel_jerarquico',
            'rol_padre',
            'activo',
            'es_sistema',
            'es_superadmin'
        ]
        read_only_fields = ['id', 'es_superadmin']
    
    def to_representation(self, instance):
        """Personalizar la representación del rol"""
        data = super().to_representation(instance)
        
        # Agregar información del rol padre si existe
        if instance.rol_padre:
            data['rol_padre_info'] = {
                'codigo': instance.rol_padre.codigo,
                'nombre': instance.rol_padre.nombre
            }
        
        return data