"""
Modelos de Auditoría - Nómina
Réplica de: auditLogs
"""
from apps.comun.models import Empresa
from django.contrib.auth import get_user_model
from django.db import models


class AuditLog(models.Model):
    """
    Registro de auditoría para todas las acciones en el módulo de nómina
    """
    
    class TipoAccion(models.TextChoices):
        CREAR = 'crear', 'Crear'
        ACTUALIZAR = 'actualizar', 'Actualizar'
        ELIMINAR = 'eliminar', 'Eliminar'
        CONSULTAR = 'consultar', 'Consultar'
        CALCULAR = 'calcular', 'Calcular'
        APROBAR = 'aprobar', 'Aprobar'
        RECHAZAR = 'rechazar', 'Rechazar'
        PAGAR = 'pagar', 'Pagar'
        CERRAR = 'cerrar', 'Cerrar'
        ANULAR = 'anular', 'Anular'
        REVERTIR = 'revertir', 'Revertir'
        ENVIAR = 'enviar', 'Enviar'
        EXPORTAR = 'exportar', 'Exportar'
        IMPORTAR = 'importar', 'Importar'
        LOGIN = 'login', 'Inicio de Sesión'
        LOGOUT = 'logout', 'Cierre de Sesión'
    
    class ModuloAfectado(models.TextChoices):
        EMPLEADO = 'empleado', 'Empleado'
        NOVEDAD = 'novedad', 'Novedad'
        PERIODO = 'periodo', 'Período'
        NOMINA = 'nomina', 'Nómina'
        LIQUIDACION = 'liquidacion', 'Liquidación'
        PRESTACION = 'prestacion', 'Prestación'
        RETROACTIVO = 'retroactivo', 'Retroactivo'
        CONFIGURACION = 'configuracion', 'Configuración'
        CATALOGO = 'catalogo', 'Catálogo'
        NOMINA_ELECTRONICA = 'nomina_electronica', 'Nómina Electrónica'
        REPORTE = 'reporte', 'Reporte'
        SISTEMA = 'sistema', 'Sistema'
    
    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='audit_logs_nomina',
    )
    usuario = models.ForeignKey(
        get_user_model(),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs_nomina',
    )
    
    # ========================================
    # DATOS DE LA ACCIÓN
    # ========================================
    accion = models.CharField(
        max_length=15,
        choices=TipoAccion.choices,
    )
    modulo = models.CharField(
        max_length=20,
        choices=ModuloAfectado.choices,
    )
    descripcion = models.TextField()
    
    # Entidad afectada
    entidad_tipo = models.CharField(max_length=50)  # Nombre del modelo
    entidad_id = models.IntegerField(blank=True, null=True)
    entidad_descripcion = models.CharField(max_length=255, blank=True, null=True)
    
    # ========================================
    # DATOS ANTES Y DESPUÉS
    # ========================================
    datos_anteriores = models.JSONField(blank=True, null=True)
    datos_nuevos = models.JSONField(blank=True, null=True)
    
    # ========================================
    # INFORMACIÓN TÉCNICA
    # ========================================
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)
    
    # ========================================
    # TIMESTAMP
    # ========================================
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nomina_audit_logs'
        verbose_name = 'Log de Auditoría'
        verbose_name_plural = 'Logs de Auditoría'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['empresa', 'created_at']),
            models.Index(fields=['empresa', 'accion']),
            models.Index(fields=['empresa', 'modulo']),
            models.Index(fields=['usuario', 'created_at']),
            models.Index(fields=['entidad_tipo', 'entidad_id']),
        ]

    def __str__(self):
        return f"{self.created_at.strftime('%Y-%m-%d %H:%M')} - {self.get_accion_display()} - {self.modulo}"
