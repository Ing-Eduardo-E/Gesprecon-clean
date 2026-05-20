from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from apps.autenticacion.models.autenticacion.token_recuperacion import TokenRecuperacion
from apps.autenticacion.models.autenticacion.usuario import Usuario

class TokenRecuperacionSerializer(serializers.ModelSerializer):
    """Serializer básico para TokenRecuperacion"""
    
    usuario_email = serializers.EmailField(source='usuario.email', read_only=True)
    
    class Meta:
        model = TokenRecuperacion
        fields = [
            'id',
            'usuario',
            'usuario_email',
            'codigo_verificacion',
            'fecha_creacion',
            'fecha_expiracion',
            'usado',
            'esta_vigente'
        ]
        read_only_fields = [
            'id',
            'token',
            'fecha_creacion',
            'fecha_expiracion',
            'esta_vigente'
        ]


class SolicitudRecuperacionSerializer(serializers.Serializer):
    """Serializer para solicitar recuperación de contraseña"""
    
    email = serializers.EmailField()
    
    def validate_email(self, value):
        """Validar que el email exista"""
        try:
            usuario = Usuario.objects.get(email=value, is_active=True)
            return value
        except Usuario.DoesNotExist:
            raise serializers.ValidationError(
                'No se encontró un usuario activo con este email.'
            )
    
    def get_usuario(self):
        """Obtener el usuario por email"""
        email = self.validated_data['email']
        return Usuario.objects.get(email=email, is_active=True)


class ValidarCodigoSerializer(serializers.Serializer):
    """Serializer para validar código de recuperación"""
    
    email = serializers.EmailField()
    codigo = serializers.CharField(max_length=6, min_length=6)
    
    def validate(self, attrs):
        """Validar el código de recuperación"""
        email = attrs['email']
        codigo = attrs['codigo']
        
        try:
            usuario = Usuario.objects.get(email=email, is_active=True)
        except Usuario.DoesNotExist:
            raise serializers.ValidationError({
                'email': 'Usuario no encontrado.'
            })
        
        # Buscar token vigente para este usuario y código
        try:
            token = TokenRecuperacion.objects.get(
                usuario=usuario,
                codigo_verificacion=codigo,
                usado=False
            )
            
            if not token.esta_vigente:
                raise serializers.ValidationError({
                    'codigo': 'El código ha expirado. Solicita uno nuevo.'
                })
            
            attrs['token'] = token
            attrs['usuario'] = usuario
            
        except TokenRecuperacion.DoesNotExist:
            raise serializers.ValidationError({
                'codigo': 'Código de verificación inválido.'
            })
        
        return attrs


class RestaurarPasswordSerializer(serializers.Serializer):
    """Serializer para restaurar contraseña con código"""
    
    email = serializers.EmailField()
    codigo = serializers.CharField(max_length=6, min_length=6)
    new_password = serializers.CharField(write_only=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        """Validar restauración de contraseña"""
        # Primero validar el código (reutilizar lógica)
        codigo_validator = ValidarCodigoSerializer(data={
            'email': attrs['email'],
            'codigo': attrs['codigo']
        })
        
        if not codigo_validator.is_valid():
            raise serializers.ValidationError(codigo_validator.errors)
        
        # Agregar usuario y token validados
        attrs.update(codigo_validator.validated_data)
        
        # Verificar que las contraseñas coincidan
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({
                'new_password_confirm': 'Las contraseñas no coinciden.'
            })
        
        return attrs
    
    def save(self):
        """Restaurar la contraseña"""
        usuario = self.validated_data['usuario']
        token = self.validated_data['token']
        nueva_password = self.validated_data['new_password']
        
        # Cambiar la contraseña
        usuario.set_password(nueva_password)
        usuario.is_first_login = False
        
        # Actualizar fecha de último cambio
        from django.utils import timezone
        usuario.last_password_change = timezone.now()
        
        usuario.save(update_fields=['password', 'is_first_login', 'updated_at'])
        
        # Marcar token como usado
        token.marcar_como_usado()
        
        return usuario