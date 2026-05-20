"""
Serializers para gestión de usuarios
"""
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone

from apps.autenticacion.models.autenticacion.usuario import Usuario
from apps.autenticacion.models.autenticacion.rol import Rol


class UsuarioCreacionSerializer(serializers.Serializer):
    """
    Serializer para crear nuevos usuarios.
    Si generar_password_automatica=True (default), el backend genera una contraseña
    temporal aleatoria y la envía por email.  Si False, el administrador debe
    proveer password + password_confirm.
    """
    email = serializers.EmailField(
        max_length=254,
        help_text="Email del usuario (debe ser único)"
    )
    first_name = serializers.CharField(
        max_length=150,
        help_text="Nombres del usuario"
    )
    last_name = serializers.CharField(
        max_length=150,
        help_text="Apellidos del usuario"
    )
    telefono = serializers.CharField(
        max_length=15,
        required=False,
        allow_blank=True,
        help_text="Teléfono del usuario"
    )
    rol = serializers.IntegerField(
        help_text="ID del rol a asignar"
    )
    generar_password_automatica = serializers.BooleanField(
        required=False,
        default=True,
        help_text="Si True (default), se genera una contraseña aleatoria y se envía por email."
    )
    password = serializers.CharField(
        required=False,
        allow_blank=True,
        write_only=True,
        min_length=8,
        validators=[validate_password],
        help_text="Contraseña manual (solo si generar_password_automatica=False)"
    )
    password_confirm = serializers.CharField(
        required=False,
        allow_blank=True,
        write_only=True,
        help_text="Confirmación de la contraseña manual"
    )
    
    def validate_email(self, value):
        """Validar que el email no exista"""
        if Usuario.objects.filter(email=value).exists():
            raise serializers.ValidationError("Este email ya está registrado.")
        return value

    def validate_rol(self, value):
        """Validar que el rol exista y sea válido"""
        try:
            rol = Rol.objects.get(id=value, activo=True)
            if rol.codigo == 'SUPERADMIN':
                raise serializers.ValidationError("No se puede asignar el rol SUPERADMIN.")
            return value
        except Rol.DoesNotExist:
            raise serializers.ValidationError("El rol especificado no existe o no está activo.")

    def validate(self, attrs):
        """Validación cruzada de campos de contraseña"""
        generar_auto = attrs.get('generar_password_automatica', True)
        password = attrs.get('password', '')
        password_confirm = attrs.get('password_confirm', '')

        if not generar_auto:
            if not password:
                raise serializers.ValidationError(
                    {'password': 'Debe ingresar una contraseña o marcar generar_password_automatica=true.'}
                )
            if password != password_confirm:
                raise serializers.ValidationError(
                    {'password_confirm': 'Las contraseñas no coinciden.'}
                )
        return attrs


class RolSimpleSerializer(serializers.ModelSerializer):
    """
    Serializer simple para roles
    """
    class Meta:
        model = Rol
        fields = ['id', 'codigo', 'nombre', 'descripcion', 'nivel_jerarquico']


class UsuarioListaSerializer(serializers.ModelSerializer):
    """
    Serializer para listar usuarios de la empresa
    """
    rol = RolSimpleSerializer(read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True, default='Sistema')
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    nombre_completo = serializers.CharField(source='get_full_name', read_only=True)  # Alias para frontend
    fecha_creacion = serializers.DateTimeField(source='created_at', read_only=True)  # Alias para frontend
    ultimo_acceso = serializers.DateTimeField(source='last_login', read_only=True)  # Alias para frontend
    estado_activacion = serializers.SerializerMethodField()
    dias_desde_creacion = serializers.SerializerMethodField()
    
    class Meta:
        model = Usuario
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'full_name',
            'nombre_completo',  # Agregar alias
            'telefono',
            'rol',
            'is_active',
            'is_first_login',
            'created_at',
            'fecha_creacion',  # Alias para frontend
            'ultimo_acceso',  # Alias para frontend
            'created_by_name',
            'estado_activacion',
            'dias_desde_creacion',
            'last_notification_sent',
            'notification_expiry'
        ]
    
    def get_estado_activacion(self, obj):
        """Obtener estado de activación del usuario"""
        if not obj.is_first_login:
            return 'activo'
        elif obj.notification_expiry and obj.notification_expiry < timezone.now():
            return 'expirado'
        else:
            return 'pendiente'
    
    def get_dias_desde_creacion(self, obj):
        """Calcular días desde la creación"""
        return (timezone.now() - obj.created_at).days


class UsuarioDetalleSerializer(serializers.ModelSerializer):
    """
    Serializer detallado para un usuario específico
    """
    rol = RolSimpleSerializer(read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True, default='Sistema')
    empresa_nombre = serializers.CharField(source='empresa.nombre', read_only=True)
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    
    class Meta:
        model = Usuario
        fields = [
            'id',
            'email',
            'first_name',
            'last_name',
            'full_name',
            'telefono',
            'rol',
            'empresa_nombre',
            'is_active',
            'is_staff',
            'is_first_login',
            'created_at',
            'updated_at',
            'last_login',
            'last_password_change',
            'last_notification_sent',
            'notification_expiry',
            'created_by_name'
        ]


class ReenviarNotificacionSerializer(serializers.Serializer):
    """
    Serializer para reenviar notificación a usuario
    """
    usuario_id = serializers.IntegerField(
        help_text="ID del usuario al que reenviar la notificación"
    )

    def validate_usuario_id(self, value):
        """Validar que el usuario existe y puede recibir notificación.

        SEGURIDAD (IDOR): se filtra por la empresa del usuario autenticado para
        evitar enumeración de IDs entre tenants. SUPERADMIN puede consultar
        cualquier empresa. Si no se encuentra dentro del scope autorizado se
        responde con un error genérico para no revelar la existencia del ID.
        """
        request = self.context.get('request') if hasattr(self, 'context') else None
        usuario_qs = Usuario.objects.all()

        if request is not None and request.user.is_authenticated:
            if getattr(getattr(request.user, 'rol', None), 'codigo', '') != 'SUPERADMIN':
                empresa = getattr(request.user, 'empresa', None)
                if empresa is None:
                    raise serializers.ValidationError("Usuario no encontrado.")
                usuario_qs = usuario_qs.filter(empresa=empresa)

        try:
            usuario = usuario_qs.get(id=value)
        except Usuario.DoesNotExist:
            raise serializers.ValidationError("Usuario no encontrado.")

        if not usuario.is_first_login:
            raise serializers.ValidationError("El usuario ya ha activado su cuenta.")
        return value


class UsuarioActivacionSerializer(serializers.Serializer):
    """
    Serializer para activar cuenta de usuario con contraseña temporal
    """
    email = serializers.EmailField()
    password_temporal = serializers.CharField(
        min_length=8,
        help_text="Contraseña temporal recibida por email"
    )
    nueva_password = serializers.CharField(
        min_length=8,
        validators=[validate_password],
        help_text="Nueva contraseña del usuario"
    )
    confirmar_password = serializers.CharField(
        min_length=8,
        help_text="Confirmación de la nueva contraseña"
    )
    
    def validate(self, attrs):
        """Validación cruzada"""
        if attrs['nueva_password'] != attrs['confirmar_password']:
            raise serializers.ValidationError({
                'confirmar_password': 'Las contraseñas no coinciden.'
            })
        
        # Validar que el usuario existe y está pendiente de activación
        try:
            usuario = Usuario.objects.get(email=attrs['email'], is_first_login=True)
        except Usuario.DoesNotExist:
            raise serializers.ValidationError({
                'email': 'Usuario no encontrado o ya activado.'
            })
        
        attrs['usuario'] = usuario
        return attrs


class UsuarioEdicionSerializer(serializers.Serializer):
    """
    Serializer para editar información de usuario
    """
    first_name = serializers.CharField(
        max_length=150,
        required=False,
        help_text="Nombres del usuario"
    )
    last_name = serializers.CharField(
        max_length=150,
        required=False,
        help_text="Apellidos del usuario"
    )
    telefono = serializers.CharField(
        max_length=15,
        required=False,
        allow_blank=True,
        help_text="Teléfono del usuario"
    )
    rol = serializers.IntegerField(
        required=False,
        help_text="ID del rol a asignar"
    )
    
    def validate_rol(self, value):
        """Validar que el rol exista y sea válido"""
        try:
            rol = Rol.objects.get(id=value, activo=True)
            if rol.codigo == 'SUPERADMIN':
                raise serializers.ValidationError("No se puede asignar el rol SUPERADMIN.")
            return value
        except Rol.DoesNotExist:
            raise serializers.ValidationError("El rol especificado no existe o no está activo.")


class CambiarEmailSerializer(serializers.Serializer):
    """
    Serializer para cambiar el email de un usuario
    """
    nuevo_email = serializers.EmailField(
        max_length=254,
        help_text="Nuevo email del usuario"
    )
    
    def validate_nuevo_email(self, value):
        """Validar que el nuevo email no exista"""
        if Usuario.objects.filter(email=value).exists():
            raise serializers.ValidationError("Este email ya está registrado en el sistema.")
        return value