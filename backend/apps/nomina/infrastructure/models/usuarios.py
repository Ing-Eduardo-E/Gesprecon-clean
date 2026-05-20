"""
Modelo de Usuarios y Auditoría - Replicado de temp_nomina_repo/drizzle/schema.ts
"""

from django.conf import settings
from django.db import models


class User(models.Model):
    """
    Usuarios del sistema de nómina.
    Replica: users table de schema.ts
    """
    
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Administrador'
        JEFE_NOMINA = 'jefe_nomina', 'Jefe de Nómina'
        AUXILIAR = 'auxiliar', 'Auxiliar'
        CONSULTA = 'consulta', 'Consulta'
    
    open_id = models.CharField(max_length=64, unique=True)
    name = models.TextField(blank=True, null=True)
    email = models.CharField(max_length=320, blank=True, null=True)
    login_method = models.CharField(max_length=64, blank=True, null=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CONSULTA,
    )
    is_active = models.BooleanField(default=True)
    failed_login_attempts = models.IntegerField(default=0)
    locked_until = models.DateTimeField(blank=True, null=True)
    last_signed_in = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'nomina_users'
        verbose_name = 'Usuario Nómina'
        verbose_name_plural = 'Usuarios Nómina'
    
    def __str__(self):
        return f"{self.name or self.email} ({self.get_role_display()})"


class AuditLog(models.Model):
    """
    Registro de auditoría de acciones en el módulo de nómina.
    Replica: audit_logs table de schema.ts
    """
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='nomina_audit_logs',
        db_index=True,
    )
    action = models.CharField(max_length=100)
    module = models.CharField(max_length=50, db_index=True)
    record_id = models.IntegerField(blank=True, null=True)
    previous_values = models.JSONField(blank=True, null=True)
    new_values = models.JSONField(blank=True, null=True)
    ip_address = models.CharField(max_length=45, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        db_table = 'nomina_audit_logs'
        verbose_name = 'Log de Auditoría'
        verbose_name_plural = 'Logs de Auditoría'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user'], name='nomina_audit_user_idx'),
            models.Index(fields=['module'], name='nomina_audit_module_idx'),
            models.Index(fields=['created_at'], name='nomina_audit_created_idx'),
        ]
    
    def __str__(self):
        return f"[{self.module}] {self.action} - {self.user}"
