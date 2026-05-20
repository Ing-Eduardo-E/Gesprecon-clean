"""
Modelos de Liquidación de Contrato - Nómina
Réplica de: liquidacionesContrato
"""
from apps.comun.models import Empresa
from django.db import models


class LiquidacionContrato(models.Model):
    """
    Liquidación de contrato de trabajo
    Incluye cálculo de todos los conceptos de liquidación
    """
    
    class MotivoRetiro(models.TextChoices):
        # Terminación por iniciativa del empleador
        DESPIDO_JUSTA_CAUSA = 'despido_justa_causa', 'Despido con Justa Causa'
        DESPIDO_SIN_JUSTA_CAUSA = 'despido_sin_justa_causa', 'Despido sin Justa Causa'
        TERMINACION_PERIODO_PRUEBA = 'terminacion_periodo_prueba', 'Terminación en Período de Prueba'
        TERMINACION_OBRA_LABOR = 'terminacion_obra_labor', 'Terminación de Obra o Labor'
        TERMINACION_PLAZO_FIJO = 'terminacion_plazo_fijo', 'Terminación de Contrato a Término Fijo'
        NO_RENOVACION_CONTRATO = 'no_renovacion_contrato', 'No Renovación de Contrato'
        
        # Terminación por iniciativa del trabajador
        RENUNCIA_VOLUNTARIA = 'renuncia_voluntaria', 'Renuncia Voluntaria'
        RENUNCIA_JUSTA_CAUSA = 'renuncia_justa_causa', 'Renuncia con Justa Causa'
        
        # Terminación por mutuo acuerdo
        MUTUO_ACUERDO = 'mutuo_acuerdo', 'Mutuo Acuerdo'
        
        # Otras causas
        FALLECIMIENTO = 'fallecimiento', 'Fallecimiento'
        PENSION = 'pension', 'Pensión'
        INCAPACIDAD_PERMANENTE = 'incapacidad_permanente', 'Incapacidad Permanente'
        
        # Sector público específico
        DECLARATORIA_INSUBSISTENCIA = 'declaratoria_insubsistencia', 'Declaratoria de Insubsistencia'
        SUPRESION_CARGO = 'supresion_cargo', 'Supresión del Cargo'
        RETIRO_FORZOSO = 'retiro_forzoso', 'Retiro Forzoso'
    
    class EstadoLiquidacion(models.TextChoices):
        BORRADOR = 'borrador', 'Borrador'
        CALCULADO = 'calculado', 'Calculado'
        REVISADO = 'revisado', 'Revisado'
        APROBADO = 'aprobado', 'Aprobado'
        PAGADO = 'pagado', 'Pagado'
        ANULADO = 'anulado', 'Anulado'
    
    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='liquidaciones_contrato',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='liquidaciones',
    )
    
    # ========================================
    # DATOS DEL RETIRO
    # ========================================
    fecha_ingreso = models.DateField()
    fecha_retiro = models.DateField()
    motivo_retiro = models.CharField(
        max_length=30,
        choices=MotivoRetiro.choices,
    )
    
    dias_laborados_anio = models.IntegerField(default=0)
    dias_laborados_total = models.IntegerField(default=0)
    anios_servicio = models.IntegerField(default=0)
    
    # ========================================
    # DATOS SALARIALES BASE
    # ========================================
    salario_base = models.DecimalField(max_digits=15, decimal_places=2)
    salario_promedio = models.DecimalField(max_digits=15, decimal_places=2)  # Promedio últimos 3 o 12 meses
    
    # ========================================
    # DEVENGADOS - SALARIOS Y AUXILIOS
    # ========================================
    salarios_pendientes = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    auxilio_transporte_pendiente = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    otros_devengados = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # ========================================
    # PRESTACIONES SOCIALES
    # ========================================
    # Cesantías
    cesantias = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    intereses_cesantias = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Prima
    prima_servicios = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    prima_navidad = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # Sector público
    
    # Vacaciones
    vacaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    vacaciones_proporcionales = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Prima de vacaciones (sector público)
    prima_vacaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # ========================================
    # INDEMNIZACIÓN
    # ========================================
    indemnizacion = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # ========================================
    # BONIFICACIÓN POR RETIRO (sector público)
    # ========================================
    bonificacion_retiro = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # ========================================
    # DEDUCCIONES
    # ========================================
    deduccion_salud = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    deduccion_pension = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    retencion_fuente = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Deducciones previas pendientes
    libranzas_pendientes = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    prestamos_pendientes = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    anticipos_pendientes = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    otros_descuentos = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # ========================================
    # TOTALES
    # ========================================
    total_devengados = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_deducciones = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    neto_pagar = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # ========================================
    # ESTADO Y CONTROL
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoLiquidacion.choices,
        default=EstadoLiquidacion.BORRADOR,
    )
    
    fecha_calculo = models.DateTimeField(blank=True, null=True)
    fecha_aprobacion = models.DateTimeField(blank=True, null=True)
    fecha_pago = models.DateTimeField(blank=True, null=True)
    
    # ========================================
    # OBSERVACIONES Y AUDITORÍA
    # ========================================
    carta_renuncia_url = models.TextField(blank=True, null=True)
    paz_salvo_url = models.TextField(blank=True, null=True)
    
    observaciones = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_liquidaciones_contrato'
        verbose_name = 'Liquidación de Contrato'
        verbose_name_plural = 'Liquidaciones de Contrato'
        indexes = [
            models.Index(fields=['empresa', 'empleado']),
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['fecha_retiro']),
        ]

    def __str__(self):
        return f"{self.empleado.codigo} - {self.fecha_retiro} - ${self.neto_pagar:,.0f}"
