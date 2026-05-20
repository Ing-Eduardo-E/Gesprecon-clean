from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator

class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('El email es obligatorio')
        email = self.normalize_email(email)
        
        # Campos opcionales con valores por defecto
        extra_fields.setdefault('first_name', '')
        extra_fields.setdefault('last_name', '')
        extra_fields.setdefault('telefono', '')
        
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('first_name', 'SuperAdmin')
        extra_fields.setdefault('last_name', 'Sistema')
        extra_fields.setdefault('telefono', '+57-300-0000000')
        return self.create_user(email, password, **extra_fields)

    def create_superadmin_unique(self, email, password=None, **extra_fields):
        from apps.autenticacion.models.autenticacion.rol import Rol
        superadmin_rol = Rol.objects.filter(codigo='SUPERADMIN').first()
        if superadmin_rol and self.filter(rol=superadmin_rol).exists():
            raise ValidationError("Ya existe un SuperAdministrador en el sistema.")
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('empresa', None)
        return self.create_user(email, password, **extra_fields)

class Usuario(AbstractUser):
    username = None
    email = models.EmailField(unique=True, verbose_name='Email')
    first_name = models.CharField(max_length=150, blank=True, verbose_name='Nombres')
    last_name = models.CharField(max_length=150, blank=True, verbose_name='Apellidos')
    telefono = models.CharField(
        max_length=15, 
        blank=True, 
        validators=[RegexValidator(r'^\+?[\d\s\-\(\)]{7,15}$')],
        verbose_name='Teléfono'
    )
    empresa = models.ForeignKey(
        'comun.Empresa', 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='usuarios',
        verbose_name='Empresa'
    )
    rol = models.ForeignKey(
        'autenticacion.Rol',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='usuarios',
        verbose_name='Rol (Organizacional)',
        help_text='Rol organizacional del usuario (opcional - solo para reportes y filtros)'
    )
    permisos = models.ManyToManyField(
        'autenticacion.Permiso',
        related_name='usuarios',
        blank=True,
        verbose_name='Permisos',
        help_text='Permisos específicos asignados al usuario'
    )
    is_first_login = models.BooleanField(default=False, verbose_name='¿Primer login?')
    # CRÍTICO: password_temp eliminado por seguridad - No almacenar contraseñas en texto plano
    # last_password_change = models.DateTimeField(null=True, blank=True, verbose_name='Último cambio contraseña')
    # last_notification_sent = models.DateTimeField(null=True, blank=True, verbose_name='Última notificación enviada')
    # notification_expiry = models.DateTimeField(null=True, blank=True, verbose_name='Vencimiento de notificación')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Fecha actualización')
    created_by = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='usuarios_creados',
        verbose_name='Creado por'
    )
    
    objects = CustomUserManager()
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []  # Solo email + password son obligatorios

    def clean(self):
        super().clean()
        
        # Validaciones solo si hay rol asignado
        if self.rol:
            if self.rol.codigo == 'SUPERADMIN' and self.empresa is not None:
                raise ValidationError({'empresa': 'El SuperAdministrador no debe estar asociado a ninguna empresa.'})
            
            if self.rol.codigo != 'SUPERADMIN' and self.empresa is None:
                # Solo validar empresa si no es superuser del sistema
                if not self.is_superuser:
                    raise ValidationError({'empresa': 'Los usuarios deben estar asociados a una empresa.'})
            
            if self.rol.codigo == 'SUPERADMIN':
                existing_superadmin = Usuario.objects.filter(rol__codigo='SUPERADMIN').exclude(pk=self.pk)
                if existing_superadmin.exists():
                    raise ValidationError({'rol': 'Solo puede existir un SuperAdministrador en el sistema.'})

    def save(self, *args, **kwargs):
        # Solo validar si no se está creando con create_user/create_superuser
        if not kwargs.pop('skip_validation', False):
            self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        full_name = self.get_full_name()
        return f"{full_name} ({self.email})" if full_name else self.email
    
    def get_full_name(self):
        """Devuelve nombre completo o email si no hay nombres"""
        if self.first_name or self.last_name:
            return f"{self.first_name} {self.last_name}".strip()
        return self.email.split('@')[0]  # Usar parte local del email como fallback

    # CRÍTICO: Propiedades virtuales para compatibilidad con código existente
    # Estos campos fueron eliminados por seguridad pero se mantienen como propiedades
    # para no romper el código que los referencia
    @property
    def password_temp(self):
        """Retorna vacío para compatibilidad - campo eliminado por seguridad"""
        return ''

    @password_temp.setter
    def password_temp(self, value):
        """No-op para compatibilidad - campo eliminado por seguridad"""
        pass

    @property
    def last_password_change(self):
        """Retorna la fecha de actualización como fallback"""
        return self.updated_at

    @last_password_change.setter
    def last_password_change(self, value):
        """No-op para compatibilidad - campo eliminado por seguridad (usa updated_at)"""
        pass

    @property
    def last_notification_sent(self):
        """Retorna None para compatibilidad - campo eliminado"""
        return None

    @last_notification_sent.setter
    def last_notification_sent(self, value):
        """No-op para compatibilidad - campo eliminado"""
        pass

    @property
    def notification_expiry(self):
        """Retorna None para compatibilidad - campo eliminado"""
        return None

    @notification_expiry.setter
    def notification_expiry(self, value):
        """No-op para compatibilidad - campo eliminado"""
        pass

    @property
    def es_superadmin(self):
        """Verifica si el usuario es SuperAdministrador del sistema"""
        return self.rol and self.rol.codigo == 'SUPERADMIN'

    @property
    def es_admin_empresa(self):
        """Verifica si el usuario es Administrador de Empresa"""
        return self.rol and self.rol.codigo == 'ADMIN_GENERAL'

    def tiene_permiso(self, codigo_permiso: str) -> bool:
        """
        Verifica si el usuario tiene un permiso específico

        Jerarquía de permisos:
        1. SuperAdmin: Tiene TODOS los permisos (nivel sistema)
        2. Administrador de Empresa: Tiene TODOS los permisos de su empresa
        3. Usuario Regular: Solo permisos asignados específicamente

        Args:
            codigo_permiso: Código del permiso (ej: 'vigencias.crear_futura')

        Returns:
            bool: True si tiene el permiso, False en caso contrario
        """
        # SuperAdmin tiene todos los permisos (nivel sistema)
        if self.es_superadmin:
            return True

        # Administrador de Empresa tiene todos los permisos de su empresa
        if self.es_admin_empresa:
            return True

        # Verificar permisos directos del usuario
        return self.permisos.filter(
            codigo=codigo_permiso,
            activo=True
        ).exists()

    def obtener_permisos_por_modulo(self) -> dict:
        """
        Retorna los permisos del usuario agrupados por módulo

        Jerarquía de permisos:
        1. SuperAdmin: TODOS los permisos del sistema
        2. Administrador de Empresa: TODOS los permisos del sistema
        3. Usuario Regular: Solo permisos asignados

        Returns:
            dict: Diccionario con módulos como keys y lista de permisos como values
        """
        # SuperAdmin y Admin de Empresa tienen todos los permisos
        if self.es_superadmin or self.es_admin_empresa:
            # Import local para evitar circular imports
            from .permiso import Permiso
            permisos = Permiso.objects.filter(activo=True)
        else:
            # Usuario regular: solo permisos asignados
            permisos = self.permisos.filter(activo=True)

        resultado = {}
        for permiso in permisos:
            if permiso.modulo not in resultado:
                resultado[permiso.modulo] = []
            resultado[permiso.modulo].append({
                'codigo': permiso.codigo,
                'nombre': permiso.nombre,
                'descripcion': permiso.descripcion
            })

        return resultado

    # CRÍTICO: Métodos eliminados por seguridad - dependían de campos sensibles
    # Las propiedades virtuales arriba proporcionan compatibilidad
    # def password_temporal_expirada(self):
    #     """Verifica si la contraseña temporal ha expirado"""
    #     from django.utils import timezone
    #
    #     if not self.notification_expiry:
    #         return False
    #
    #     return timezone.now() > self.notification_expiry
    #
    # def dias_restantes_password_temporal(self):
    #     """Retorna los días restantes antes de que expire la contraseña temporal"""
    #     from django.utils import timezone
    #
    #     if not self.notification_expiry:
    #         return None
    #
    #     if self.password_temporal_expirada():
    #         return 0
    #
    #     diferencia = self.notification_expiry - timezone.now()
    #     return diferencia.days

    class Meta:
        db_table = 'usuarios'
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
