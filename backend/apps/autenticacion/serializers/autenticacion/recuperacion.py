from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password

class SolicitudRecuperacionSerializer(serializers.Serializer):
    """Serializer para solicitar recuperación de contraseña"""
    email = serializers.EmailField(
        required=True,
        error_messages={
            'required': 'El email es requerido.',
            'invalid': 'Formato de email inválido.'
        }
    )

class ValidacionCodigoSerializer(serializers.Serializer):
    """Serializer para validar código de recuperación"""
    email = serializers.EmailField(
        required=True,
        error_messages={
            'required': 'El email es requerido.',
            'invalid': 'Formato de email inválido.'
        }
    )
    codigo = serializers.CharField(
        required=True,
        min_length=6,
        max_length=6,
        error_messages={
            'required': 'El código es requerido.',
            'min_length': 'El código debe tener 6 dígitos.',
            'max_length': 'El código debe tener 6 dígitos.'
        }
    )
    
    def validate_codigo(self, value):
        """Validar que el código sean solo dígitos"""
        if not value.isdigit():
            raise serializers.ValidationError('El código debe contener solo números.')
        return value

class RestablecerPasswordSerializer(serializers.Serializer):
    """Serializer para restablecer contraseña con código"""
    email = serializers.EmailField(
        required=True,
        error_messages={
            'required': 'El email es requerido.',
            'invalid': 'Formato de email inválido.'
        }
    )
    codigo = serializers.CharField(
        required=True,
        min_length=6,
        max_length=6,
        error_messages={
            'required': 'El código es requerido.',
            'min_length': 'El código debe tener 6 dígitos.',
            'max_length': 'El código debe tener 6 dígitos.'
        }
    )
    nueva_password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'},
        error_messages={
            'required': 'La nueva contraseña es requerida.'
        }
    )
    confirmar_password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'},
        error_messages={
            'required': 'La confirmación de contraseña es requerida.'
        }
    )
    
    def validate_codigo(self, value):
        """Validar que el código sean solo dígitos"""
        if not value.isdigit():
            raise serializers.ValidationError('El código debe contener solo números.')
        return value
    
    def validate_nueva_password(self, value):
        """Validar fortaleza de la nueva contraseña"""
        try:
            validate_password(value)
        except Exception as e:
            raise serializers.ValidationError(e.messages)
        return value
    
    def validate(self, attrs):
        """Validar que las contraseñas coincidan"""
        nueva_password = attrs.get('nueva_password')
        confirmar_password = attrs.get('confirmar_password')
        
        if nueva_password != confirmar_password:
            raise serializers.ValidationError({
                'confirmar_password': 'Las contraseñas no coinciden.'
            })
        
        return attrs