from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from apps.autenticacion.models.autenticacion.usuario import Usuario
from apps.autenticacion.models.autenticacion.rol import Rol
from apps.comun.models.empresa import Empresa

class UsuarioSerializer(serializers.ModelSerializer):
    """Serializer básico para el modelo Usuario"""

    empresa_info = serializers.SerializerMethodField()
    rol_info = serializers.SerializerMethodField()
    nombre_completo = serializers.SerializerMethodField()
    # CRÍTICO: last_password_change ahora es una propiedad virtual, se define como SerializerMethodField
    last_password_change = serializers.SerializerMethodField()

    class Meta:
        model = Usuario
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'nombre_completo',
            'telefono',
            'empresa',
            'empresa_info',
            'rol',
            'rol_info',
            'is_active',
            'is_first_login',
            'last_password_change',
            'created_at',
            'updated_at',
            'es_superadmin'
        ]
        read_only_fields = [
            'id',
            'created_at',
            'updated_at',
            'es_superadmin',
            'empresa_info',
            'rol_info',
            'nombre_completo',
            'last_password_change'
        ]

    def get_empresa_info(self, obj):
        """Información básica de la empresa"""
        if obj.empresa:
            return {
                'id': obj.empresa.id,
                'nombre': obj.empresa.nombre,
                'nit': obj.empresa.nit,
                'tipo': obj.empresa.tipo
            }
        return None

    def get_rol_info(self, obj):
        """Información básica del rol"""
        if obj.rol:
            return {
                'id': obj.rol.id,
                'codigo': obj.rol.codigo,
                'nombre': obj.rol.nombre,
                'nivel_jerarquico': obj.rol.nivel_jerarquico
            }
        return None

    def get_nombre_completo(self, obj):
        """Nombre completo del usuario"""
        return f"{obj.first_name} {obj.last_name}".strip()

    def get_last_password_change(self, obj):
        """Retorna la fecha del último cambio de contraseña (propiedad virtual)"""
        if hasattr(obj, 'last_password_change') and obj.last_password_change:
            return obj.last_password_change.isoformat() if hasattr(obj.last_password_change, 'isoformat') else obj.last_password_change
        return None


class UsuarioRegistroSerializer(serializers.ModelSerializer):
    """Serializer para registro de nuevos usuarios"""
    
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = Usuario
        fields = [
            'email',
            'first_name',
            'last_name',
            'telefono',
            'empresa',
            'rol',
            'password',
            'password_confirm'
        ]
    
    def validate(self, attrs):
        """Validaciones personalizadas"""
        # Verificar que las contraseñas coincidan
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'Las contraseñas no coinciden.'
            })
        
        # Validar rol y empresa según reglas de negocio
        rol = attrs.get('rol')
        empresa = attrs.get('empresa')
        
        if rol and rol.codigo == 'SUPERADMIN':
            if empresa is not None:
                raise serializers.ValidationError({
                    'empresa': 'El SuperAdministrador no debe estar asociado a ninguna empresa.'
                })
            # Verificar que no exista otro SuperAdmin
            if Usuario.objects.filter(rol__codigo='SUPERADMIN').exists():
                raise serializers.ValidationError({
                    'rol': 'Ya existe un SuperAdministrador en el sistema.'
                })
        elif rol and rol.codigo != 'SUPERADMIN':
            if empresa is None:
                raise serializers.ValidationError({
                    'empresa': 'Los usuarios deben estar asociados a una empresa.'
                })
        
        return attrs
    
    def create(self, validated_data):
        """Crear nuevo usuario"""
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        
        usuario = Usuario.objects.create_user(
            password=password,
            **validated_data
        )
        return usuario


class UsuarioActualizacionSerializer(serializers.ModelSerializer):
    """Serializer para actualización de datos de usuario"""
    
    class Meta:
        model = Usuario
        fields = [
            'first_name',
            'last_name',
            'telefono',
            'is_active'
        ]
    
    def validate(self, attrs):
        """Validaciones de actualización"""
        return attrs


class CambioPasswordSerializer(serializers.Serializer):
    """Serializer para cambio de contraseña"""
    
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        """Validar cambio de contraseña"""
        # Verificar que las nuevas contraseñas coincidan
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({
                'new_password_confirm': 'Las contraseñas no coinciden.'
            })
        
        return attrs


class ResetPasswordSerializer(serializers.Serializer):
    """Serializer para resetear contraseña (admin)"""
    
    new_password = serializers.CharField(
        write_only=True,
        required=False,
        validators=[validate_password],
        help_text='Nueva contraseña. Si se deja vacío, se generará una temporal.'
    )