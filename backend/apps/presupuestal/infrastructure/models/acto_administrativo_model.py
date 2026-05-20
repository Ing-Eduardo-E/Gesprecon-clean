"""
Modelo de infraestructura para Actos Administrativos
Basado en Django ORM - Capa de persistencia
Decreto 111/1996 y Decreto 115/1996 - Modificaciones Presupuestales
"""
from django.db import models
from django.core.exceptions import ValidationError

from apps.comun.models.empresa import Empresa
from apps.autenticacion.models.autenticacion.usuario import Usuario
from ...domain.value_objects.estados_modificacion import TipoActo


class ActoAdministrativo(models.Model):
    """
    Modelo de persistencia para Actos Administrativos
    
    Características:
    - Documento legal que aprueba la modificación
    - Soporte legal de la operación
    - Requerido para todas las modificaciones ejecutadas
    """
    
    # === PRIMARY KEY ===
    id = models.AutoField(
        primary_key=True,
        verbose_name="ID"
    )
    
    # === RELACIONES MULTI-TENANT ===
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='actos_administrativos',
        verbose_name="Empresa",
        help_text="Empresa a la que pertenece este acto",
        db_index=True
    )
    
    # === IDENTIFICACIÓN ===
    numero_acto = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Número Acto",
        help_text="Número único del acto administrativo",
        db_index=True
    )
    
    # === TIPOLOGÍA ===
    tipo_acto = models.CharField(
        max_length=20,
        choices=TipoActo.choices,
        verbose_name="Tipo Acto",
        db_index=True
    )
    
    # === FECHA ===
    fecha_generacion = models.DateField(
        verbose_name="Fecha Generación",
        help_text="Fecha de generación del acto administrativo",
        db_index=True
    )
    
    # === CONTENIDO ===
    descripcion = models.TextField(
        verbose_name="Descripción",
        help_text="Descripción del acto administrativo"
    )
    
    # === ARCHIVO ADJUNTO ===
    archivo_adjunto = models.FileField(
        upload_to='actos_administrativos/%Y/%m/',
        null=True,
        blank=True,
        verbose_name="Archivo Adjunto",
        help_text="Archivo PDF del acto administrativo"
    )
    
    # === RESPONSABILIDAD ===
    generado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        related_name='actos_generados',
        verbose_name="Generado Por"
    )
    
    # === AUDITORÍA ===
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha Creación"
    )
    
    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_modificacion_acto_administrativo'
        verbose_name = 'Acto Administrativo'
        verbose_name_plural = 'Actos Administrativos'
        ordering = ['-fecha_generacion']
        indexes = [
            models.Index(fields=['empresa', 'tipo_acto']),
            models.Index(fields=['empresa', 'fecha_generacion']),
            models.Index(fields=['numero_acto']),
        ]
    
    def __str__(self):
        return f"{self.tipo_acto} {self.numero_acto} - {self.fecha_generacion.strftime('%Y-%m-%d')}"
    
    def clean(self):
        """Validaciones adicionales a nivel de modelo"""
        super().clean()
        
        # Validar número de acto
        if not self.numero_acto or len(self.numero_acto.strip()) < 3:
            raise ValidationError({
                'numero_acto': 'El número del acto administrativo debe tener al menos 3 caracteres'
            })
        
        # Validar descripción
        if not self.descripcion or len(self.descripcion.strip()) < 10:
            raise ValidationError({
                'descripcion': 'La descripción del acto administrativo debe tener al menos 10 caracteres'
            })
    
    @property
    def es_resolucion(self) -> bool:
        """Determina si es una resolución"""
        return self.tipo_acto == TipoActo.RESOLUCION
    
    @property
    def es_acuerdo(self) -> bool:
        """Determina si es un acuerdo"""
        return self.tipo_acto == TipoActo.ACUERDO
    
    @property
    def es_decreto(self) -> bool:
        """Determina si es un decreto"""
        return self.tipo_acto == TipoActo.DECRETO
    
    @property
    def tiene_archivo_adjunto(self) -> bool:
        """Determina si tiene archivo adjunto"""
        return bool(self.archivo_adjunto) and self.archivo_adjunto.name != ""
