from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from apps.autenticacion.models import Usuario

class LoginSerializer(serializers.Serializer):
    """Serializer para login de usuario"""
    email = serializers.EmailField(
        required=True,
        error_messages={
            'required': 'El email es requerido.',
            'invalid': 'Formato de email inválido.'
        }
    )
    password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'},
        error_messages={
            'required': 'La contraseña es requerida.'
        }
    )
    remember_me = serializers.BooleanField(
        required=False,
        default=False,
        help_text='Si es True, el refresh token tendrá una vida útil de 7 días; si es False, 8 horas.'
    )

class RefreshTokenSerializer(serializers.Serializer):
    """Serializer para renovar token"""
    refresh = serializers.CharField(
        required=True,
        error_messages={
            'required': 'El refresh token es requerido.'
        }
    )

class LogoutSerializer(serializers.Serializer):
    """Serializer para logout"""
    refresh = serializers.CharField(
        required=True,
        error_messages={
            'required': 'El refresh token es requerido.'
        }
    )

class RegisterSerializer(serializers.ModelSerializer):
    """Serializer para registro simplificado - Solo email y password"""
    password = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'},
        help_text='Contraseña (mínimo 8 caracteres)'
    )
    password_confirm = serializers.CharField(
        write_only=True,
        style={'input_type': 'password'},
        help_text='Confirmar contraseña'
    )
    
    class Meta:
        model = Usuario
        fields = ['email', 'password', 'password_confirm', 'first_name', 'last_name', 'telefono']
        extra_kwargs = {
            'first_name': {'required': False, 'allow_blank': True},
            'last_name': {'required': False, 'allow_blank': True}, 
            'telefono': {'required': False, 'allow_blank': True}
        }
    
    def validate_email(self, value):
        """Validar que el email sea único"""
        if Usuario.objects.filter(email=value).exists():
            raise serializers.ValidationError("Ya existe un usuario con este email.")
        return value
    
    def validate_password(self, value):
        """Validar fortaleza de contraseña"""
        try:
            validate_password(value)
        except Exception as e:
            raise serializers.ValidationError(e.messages)
        return value
    
    def validate(self, attrs):
        """Validar que las contraseñas coincidan"""
        password = attrs.get('password')
        password_confirm = attrs.get('password_confirm')
        
        if password != password_confirm:
            raise serializers.ValidationError({
                'password_confirm': 'Las contraseñas no coinciden.'
            })
        
        attrs.pop('password_confirm')  # Remover del diccionario
        return attrs
    
    def create(self, validated_data):
        """Crear usuario con contraseña hasheada"""
        password = validated_data.pop('password')
        user = Usuario.objects.create_user(
            password=password,
            **validated_data
        )
        return user

class PasswordStrengthSerializer(serializers.Serializer):
    """Serializer para validar fortaleza de contraseña"""
    password = serializers.CharField(
        required=True,
        write_only=True,
        style={'input_type': 'password'},
        error_messages={
            'required': 'La contraseña es requerida.'
        }
    )
    
    def validate_password(self, value):
        """Validar fortaleza de contraseña usando validadores de Django"""
        try:
            validate_password(value)
        except Exception as e:
            raise serializers.ValidationError(e.messages)
        return value