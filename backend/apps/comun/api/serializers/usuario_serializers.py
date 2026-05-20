"""
Serializers para el modelo Usuario (operaciones de SuperAdmin)
Sistema GESPRECON - Gestión de administradores de empresas
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.core.validators import validate_email as django_validate_email
from django.core.exceptions import ValidationError as DjangoValidationError

from apps.autenticacion.models.autenticacion.rol import Rol
from apps.comun.models.empresa import Empresa

User = get_user_model()


class UsuarioAdminSerializer(serializers.ModelSerializer):
    """
    Serializer básico para usuarios administradores
    Usado por SuperAdmin para listar y visualizar admins
    """

    # Propiedades computadas
    nombre_completo = serializers.SerializerMethodField()
    estado_activacion = serializers.SerializerMethodField()

    # Información relacionada
    empresa_info = serializers.SerializerMethodField()
    rol_info = serializers.SerializerMethodField()
    creado_por_info = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'nombre_completo',
            'telefono', 'is_active', 'is_first_login',
            'date_joined', 'last_login', 'created_at', 'updated_at',
            'estado_activacion', 'empresa_info', 'rol_info', 'creado_por_info'
        ]
        read_only_fields = [
            'id', 'date_joined', 'last_login', 'created_at', 'updated_at'
        ]

    def get_nombre_completo(self, obj) -> str:
        """Obtener nombre completo o email si no hay nombre"""
        return obj.get_full_name() or obj.email

    def get_estado_activacion(self, obj) -> str:
        """Determinar estado de activación del usuario"""
        if not obj.is_first_login:
            return 'activo'

        # Verificar si la notificación expiró
        if hasattr(obj, 'notification_expiry') and obj.notification_expiry:
            from django.utils import timezone
            if obj.notification_expiry < timezone.now():
                return 'expirado'

        return 'pendiente'

    def get_empresa_info(self, obj):
        """Información básica de la empresa"""
        if not obj.empresa:
            return None

        return {
            'id': str(obj.empresa.id),
            'nombre': obj.empresa.nombre,
            'nit': obj.empresa.nit,
            'tipo': obj.empresa.tipo,
            'departamento': obj.empresa.departamento,
            'activa': obj.empresa.activa
        }

    def get_rol_info(self, obj):
        """Información del rol"""
        if not obj.rol:
            return None

        return {
            'id': str(obj.rol.id),
            'codigo': obj.rol.codigo,
            'nombre': obj.rol.nombre
        }

    def get_creado_por_info(self, obj):
        """Información de quién creó el usuario"""
        if not obj.created_by:
            return None

        return {
            'id': str(obj.created_by.id),
            'email': obj.created_by.email,
            'nombre': obj.created_by.get_full_name() or obj.created_by.email
        }


class ToggleEstadoAdminSerializer(serializers.Serializer):
    """
    Serializer para activar/desactivar administrador de empresa
    """
    motivo = serializers.CharField(
        max_length=500,
        required=True,
        help_text="Motivo obligatorio del cambio de estado"
    )

    def validate_motivo(self, value):
        """Validar que el motivo no esté vacío"""
        if not value or not value.strip():
            raise serializers.ValidationError("El motivo es obligatorio y no puede estar vacío")
        return value.strip()


class CambiarEmailAdminSerializer(serializers.Serializer):
    """
    Serializer para cambiar email de un administrador
    """
    nuevo_email = serializers.EmailField(
        max_length=254,
        required=True,
        help_text="Nuevo email del administrador"
    )
    motivo = serializers.CharField(
        max_length=500,
        required=True,
        help_text="Motivo obligatorio del cambio"
    )

    def validate_motivo(self, value):
        """Validar que el motivo no esté vacío"""
        if not value or not value.strip():
            raise serializers.ValidationError("El motivo es obligatorio y no puede estar vacío")
        return value.strip()

    def validate_nuevo_email(self, value):
        """Validar formato y unicidad del email"""
        # Validar formato
        try:
            django_validate_email(value)
        except DjangoValidationError:
            raise serializers.ValidationError("El email no tiene un formato válido")

        # Validar unicidad (se validará el usuario_id en la vista)
        # Aquí solo validamos que el formato sea correcto
        return value.lower().strip()

    def validate(self, attrs):
        """Validaciones cruzadas"""
        # El usuario_id se pasa desde la vista, no desde el request body
        # Aquí solo validamos los campos del body
        return attrs


class FiltrosUsuariosAdminSerializer(serializers.Serializer):
    """
    Serializer para validar filtros de búsqueda de usuarios administradores
    """
    empresa_id = serializers.UUIDField(required=False, help_text="ID de empresa")
    empresa_nombre = serializers.CharField(required=False, max_length=255, help_text="Nombre de empresa (búsqueda parcial)")
    activo = serializers.BooleanField(required=False, allow_null=True, default=None, help_text="Estado activo/inactivo")
    search = serializers.CharField(required=False, max_length=255, help_text="Búsqueda en email o nombre")
    departamento = serializers.CharField(required=False, max_length=100, help_text="Departamento de la empresa")
    tipo_empresa = serializers.ChoiceField(
        choices=['EICE', 'PUBLICA'],
        required=False,
        help_text="Tipo de empresa"
    )
    ordering = serializers.CharField(
        required=False,
        default='-date_joined',
        help_text="Campo de ordenamiento (ej: -date_joined, email, empresa__nombre)"
    )


class EstadisticasAdminsSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de administradores del sistema
    """
    total_admins = serializers.IntegerField()
    admins_activos = serializers.IntegerField()
    admins_inactivos = serializers.IntegerField()
    admins_sin_login = serializers.IntegerField()
    porcentaje_activos = serializers.FloatField()
    admins_por_empresa = serializers.ListField(
        child=serializers.DictField(),
        help_text="Top empresas con más administradores"
    )
    ultimo_admin_creado = serializers.DictField(allow_null=True)
