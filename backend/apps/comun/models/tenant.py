"""
Modelo Tenant para Multi-Tenancy por Base de Datos

Cada Tenant representa una empresa/organización que tiene su propia
base de datos aislada.
"""
from django.db import models
from django.core.validators import RegexValidator


class TenantStatus(models.TextChoices):
    """Estados posibles de un tenant"""
    ACTIVO = 'ACTIVO', 'Activo'
    SUSPENDIDO = 'SUSPENDIDO', 'Suspendido'
    PENDIENTE = 'PENDIENTE', 'Pendiente activación'


class Tenant(models.Model):
    """
    Modelo que representa un Tenant (empresa/organización) en el sistema.
    
    Cada Tenant tiene:
    - Su propia base de datos
    - Su propio subdominio
    - Configuración independiente
    """
    
    nombre = models.CharField(
        max_length=100,
        verbose_name='Nombre del Tenant',
        help_text='Nombre comercial de la organización'
    )
    
    # Subdominio para acceso (ej: empresa1.gesprecon.com)
    subdomain = models.CharField(
        max_length=50,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[a-z0-9-]+$',
                message='Solo letras minúsculas, números y guiones'
            )
        ],
        verbose_name='Subdominio',
        help_text='Identificador único para acceso (ej: municipio-pasto)'
    )
    
    # Nombre de la base de datos para este tenant
    db_name = models.CharField(
        max_length=100,
        unique=True,
        editable=False,
        verbose_name='Nombre de Base de Datos',
        help_text='Se genera automáticamente: gesprecon_{subdomain}'
    )
    
    # Esquema/schema dentro de la BD (para futura expansión)
    schema_name = models.CharField(
        max_length=100,
        default='public',
        verbose_name='Schema PostgreSQL'
    )
    
    # Estado del tenant
    estado = models.CharField(
        max_length=20,
        choices=TenantStatus.choices,
        default=TenantStatus.PENDIENTE,
        verbose_name='Estado'
    )
    
    # Límites y configuración
    max_usuarios = models.PositiveIntegerField(
        default=10,
        verbose_name='Máximo de usuarios permitidos'
    )
    
    # Información de contacto
    email_admin = models.EmailField(
        verbose_name='Email del administrador'
    )
    
    telefono = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Teléfono de contacto'
    )
    
    # Fechas de control
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_activacion = models.DateTimeField(null=True, blank=True)
    fecha_suspension = models.DateTimeField(null=True, blank=True)
    
    # Configuración de BD
    db_host = models.CharField(
        max_length=255,
        default='localhost',
        verbose_name='Host de BD',
        help_text='Servidor donde está la BD del tenant'
    )
    
    db_port = models.CharField(
        max_length=10,
        default='5432',
        verbose_name='Puerto de BD'
    )
    
    class Meta:
        db_table = 'core_tenant'
        verbose_name = 'Tenant'
        verbose_name_plural = 'Tenants'
        ordering = ['nombre']
    
    def __str__(self):
        return f"{self.nombre} ({self.subdomain})"
    
    def save(self, *args, **kwargs):
        # Generar nombre de BD automáticamente
        if not self.db_name:
            self.db_name = f"gesprecon_{self.subdomain.replace('-', '_')}"
        super().save(*args, **kwargs)
    
    @property
    def is_active(self):
        return self.estado == TenantStatus.ACTIVO
    
    def get_db_config(self):
        """Retorna la configuración de conexión a la BD del tenant"""
        import os
        return {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': self.db_name,
            'USER': os.environ.get('DB_USER', 'postgres'),
            'PASSWORD': os.environ.get('DB_PASSWORD', 'root123'),
            'HOST': self.db_host,
            'PORT': self.db_port,
        }
