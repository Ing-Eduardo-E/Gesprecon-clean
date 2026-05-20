"""
Modelo de infraestructura para Solicitudes de Modificación Presupuestal
Basado en Django ORM - Capa de persistencia
Decreto 111/1996 y Decreto 115/1996 - Modificaciones Presupuestales
"""
from decimal import Decimal
from django.db import models
from django.core.exceptions import ValidationError

from apps.comun.models.empresa import Empresa
from apps.autenticacion.models.autenticacion.usuario import Usuario
from ...domain.value_objects.estados_modificacion import (
    TipoModificacion,
    EstadoModificacion
)
from .aprobacion_presupuestal import AprobacionPresupuestalInicial


class SolicitudModificacionPresupuestal(models.Model):
    """
    Modelo de persistencia para Solicitudes de Modificación Presupuestal
    
    Según normativa colombiana:
    - Adiciones/Reducciones: Afectan ingresos y gastos simultáneamente
    - Créditos/Contracréditos: Solo afectan gastos (traslados internos)
    
    REGLA CRÍTICA: Solo se pueden crear modificaciones sobre presupuestos APROBADOS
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
        related_name='modificaciones_presupuestales',
        verbose_name="Empresa",
        help_text="Empresa a la que pertenece esta solicitud",
        db_index=True
    )
    
    # === IDENTIFICACIÓN ===
    numero_solicitud = models.CharField(
        max_length=30,
        unique=True,
        verbose_name="Número Solicitud",
        help_text="Número único de la solicitud (formato: MOD-YYYY-NNNN)",
        db_index=True
    )
    
    vigencia_fiscal = models.PositiveIntegerField(
        verbose_name="Vigencia Fiscal",
        help_text="Año fiscal de la solicitud (ej: 2025)",
        db_index=True
    )
    
    # === TIPOLOGÍA ===
    tipo_modificacion = models.CharField(
        max_length=20,
        choices=TipoModificacion.choices,
        verbose_name="Tipo Modificación",
        db_index=True,
        help_text="(Legacy) Tipo único de modificación. Se mantiene para compatibilidad."
    )
    
    # Modificaciones compuestas - Múltiples tipos en un solo acto administrativo
    tipos_modificacion = models.JSONField(
        default=list,
        blank=True,
        verbose_name="Tipos de Modificación",
        help_text="Array de tipos para modificaciones compuestas (Decreto 111/1996 Art. 80)"
    )
    
    # === ESTADOS DEL FLUJO DE APROBACIÓN ===
    estado = models.CharField(
        max_length=20,
        choices=EstadoModificacion.choices,
        default=EstadoModificacion.ELABORACION,
        verbose_name="Estado",
        db_index=True
    )
    
    # === VALORES TOTALES ===
    monto_total_ingresos = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Monto Total Ingresos",
        help_text="Suma total de modificaciones a ingresos"
    )
    
    monto_total_gastos = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name="Monto Total Gastos",
        help_text="Suma total de modificaciones a gastos"
    )
    
    # === JUSTIFICACIÓN ===
    justificacion = models.TextField(
        verbose_name="Justificación",
        help_text="Justificación técnico-económica de la modificación"
    )
    
    # === ACTO ADMINISTRATIVO ===
    acto_administrativo = models.OneToOneField(
        'ActoAdministrativo',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='modificacion_presupuestal',
        verbose_name="Acto Administrativo",
        help_text="Acto administrativo que aprueba la modificación"
    )
    
    # === RESPONSABILIDAD ===
    solicitado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        related_name='modificaciones_solicitadas',
        verbose_name="Solicitado Por"
    )
    
    # === AUDITORÍA ===
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha Creación"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Fecha Última Modificación"
    )
    
    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_modificacion_solicitud'
        verbose_name = 'Solicitud de Modificación Presupuestal'
        verbose_name_plural = 'Solicitudes de Modificaciones Presupuestales'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['empresa', 'vigencia_fiscal']),
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['tipo_modificacion']),
            models.Index(fields=['numero_solicitud']),
        ]
        constraints = [
            models.CheckConstraint(
                check=models.Q(monto_total_ingresos__gte=0),
                name='check_modificacion_ingresos_no_negativos'
            ),
            models.CheckConstraint(
                check=models.Q(monto_total_gastos__gte=0),
                name='check_modificacion_gastos_no_negativos'
            ),
        ]
    
    def __str__(self):
        return f"Solicitud {self.numero_solicitud} - {self.tipo_modificacion} - Vigencia {self.vigencia_fiscal}"
    
    def clean(self):
        """Validaciones adicionales a nivel de modelo"""
        super().clean()
        
        # REGLA CRÍTICA: Validar que el presupuesto esté aprobado ANTES de crear modificación
        # Esta validación aplica solo para nuevas solicitudes (no tiene pk aún)
        if not self.pk:
            # Verificar aprobación de INGRESOS
            if self.tipo_modificacion in [TipoModificacion.ADICION, TipoModificacion.REDUCCION]:
                # Estas modificaciones afectan ingresos y gastos, validar ambos
                ingresos_aprobado = AprobacionPresupuestalInicial.presupuesto_esta_aprobado(
                    empresa=self.empresa,
                    vigencia_fiscal=self.vigencia_fiscal,
                    tipo_presupuesto='INGRESO'
                )
                gastos_aprobado = AprobacionPresupuestalInicial.presupuesto_esta_aprobado(
                    empresa=self.empresa,
                    vigencia_fiscal=self.vigencia_fiscal,
                    tipo_presupuesto='GASTO'
                )
                
                if not ingresos_aprobado:
                    raise ValidationError({
                        'vigencia_fiscal': f'No se pueden crear modificaciones de tipo {self.tipo_modificacion}. '
                                         f'El presupuesto de INGRESOS de la vigencia {self.vigencia_fiscal} NO está aprobado. '
                                         f'Por favor, apruebe el presupuesto primero en el módulo de Aprobaciones.'
                    })
                
                if not gastos_aprobado:
                    raise ValidationError({
                        'vigencia_fiscal': f'No se pueden crear modificaciones de tipo {self.tipo_modificacion}. '
                                         f'El presupuesto de GASTOS de la vigencia {self.vigencia_fiscal} NO está aprobado. '
                                         f'Por favor, apruebe el presupuesto primero en el módulo de Aprobaciones.'
                    })
            
            elif self.tipo_modificacion in [TipoModificacion.CREDITO, TipoModificacion.CONTRACREDITO]:
                # Estas modificaciones solo afectan gastos, validar gastos
                gastos_aprobado = AprobacionPresupuestalInicial.presupuesto_esta_aprobado(
                    empresa=self.empresa,
                    vigencia_fiscal=self.vigencia_fiscal,
                    tipo_presupuesto='GASTO'
                )
                
                if not gastos_aprobado:
                    raise ValidationError({
                        'vigencia_fiscal': f'No se pueden crear modificaciones de tipo {self.tipo_modificacion}. '
                                         f'El presupuesto de GASTOS de la vigencia {self.vigencia_fiscal} NO está aprobado. '
                                         f'Por favor, apruebe el presupuesto primero en el módulo de Aprobaciones.'
                    })
        
        # Validar equilibrio según tipo de modificación
        if self.tipo_modificacion in [TipoModificacion.ADICION, TipoModificacion.REDUCCION]:
            if self.monto_total_ingresos != self.monto_total_gastos:
                raise ValidationError({
                    'monto_total_ingresos': f'Para {self.tipo_modificacion}, los montos de ingresos y gastos deben ser iguales. '
                                         f'Ingresos: {self.monto_total_ingresos}, Gastos: {self.monto_total_gastos}'
                })
        elif self.tipo_modificacion in [TipoModificacion.CREDITO, TipoModificacion.CONTRACREDITO]:
            if self.monto_total_ingresos != 0:
                raise ValidationError({
                    'monto_total_ingresos': f'Para {self.tipo_modificacion}, el monto de ingresos debe ser cero. '
                                         f'Monto ingresos: {self.monto_total_ingresos}'
                })
    
    @property
    def puede_editarse(self) -> bool:
        """Verifica si la solicitud puede ser editada"""
        return self.estado == EstadoModificacion.ELABORACION
    
    @property
    def puede_enviarse_revision(self) -> bool:
        """Verifica si la solicitud puede enviarse a revisión"""
        return (
            self.estado == EstadoModificacion.ELABORACION and
            self.detalles.exists()
        )
    
    @property
    def puede_aprobarse(self) -> bool:
        """Verifica si la solicitud puede ser aprobada"""
        return self.estado in [
            EstadoModificacion.REVISION_TECNICA,
            EstadoModificacion.APROBACION
        ]
    
    @property
    def puede_ejecutarse(self) -> bool:
        """Verifica si la solicitud puede ser ejecutada"""
        return self.estado == EstadoModificacion.APROBACION
