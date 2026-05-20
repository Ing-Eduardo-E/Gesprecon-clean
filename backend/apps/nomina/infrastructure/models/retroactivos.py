"""
Modelos de Retroactivos - Nómina
Réplica de: retroactivos
"""
from apps.comun.models import Empresa
from django.db import models


class Retroactivo(models.Model):
    """
    Retroactivos de nómina: ajustes salariales retroactivos,
    bonificaciones retroactivas, etc.
    """
    
    class TipoRetroactivo(models.TextChoices):
        SALARIO = 'salario', 'Retroactivo de Salario'
        AUXILIO = 'auxilio', 'Retroactivo de Auxilio'
        BONIFICACION = 'bonificacion', 'Retroactivo de Bonificación'
        PRIMA = 'prima', 'Retroactivo de Prima'
        HORA_EXTRA = 'hora_extra', 'Retroactivo de Hora Extra'
        OTRO = 'otro', 'Otro Retroactivo'
    
    class EstadoRetroactivo(models.TextChoices):
        PENDIENTE = 'pendiente', 'Pendiente'
        CALCULADO = 'calculado', 'Calculado'
        APLICADO = 'aplicado', 'Aplicado'
        CANCELADO = 'cancelado', 'Cancelado'
    
    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='retroactivos_nomina',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='retroactivos',
    )
    
    # Período donde se aplica el retroactivo
    periodo_aplicacion = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='retroactivos_aplicados',
    )
    
    # Período origen del ajuste (desde cuándo se debe)
    periodo_origen = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='retroactivos_originados',
    )
    
    # ========================================
    # DATOS DEL RETROACTIVO
    # ========================================
    tipo = models.CharField(
        max_length=20,
        choices=TipoRetroactivo.choices,
    )
    descripcion = models.CharField(max_length=255)
    
    # Rango de fechas que cubre el retroactivo
    fecha_desde = models.DateField()
    fecha_hasta = models.DateField()
    
    # Valores
    valor_anterior = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    valor_nuevo = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    diferencia = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Meses afectados
    meses_afectados = models.IntegerField(default=0)
    
    # Total del retroactivo
    total_retroactivo = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # ========================================
    # ESTADO Y CONTROL
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoRetroactivo.choices,
        default=EstadoRetroactivo.PENDIENTE,
    )
    
    fecha_calculo = models.DateTimeField(blank=True, null=True)
    fecha_aplicacion = models.DateTimeField(blank=True, null=True)
    
    # ========================================
    # OBSERVACIONES Y AUDITORÍA
    # ========================================
    observaciones = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_retroactivos'
        verbose_name = 'Retroactivo'
        verbose_name_plural = 'Retroactivos'
        indexes = [
            models.Index(fields=['empresa', 'empleado']),
            models.Index(fields=['empresa', 'estado']),
        ]

    def __str__(self):
        return f"{self.empleado.codigo} - {self.get_tipo_display()} - ${self.total_retroactivo:,.0f}"


class SimulacionRetroactivo(models.Model):
    """
    Simulación de retroactivos antes de aplicarlos.
    Soporta diferentes tipos de aumento (porcentaje, SMLMV, nivelación).
    """

    class EstadoSimulacion(models.TextChoices):
        BORRADOR = 'borrador', 'Borrador'
        SIMULANDO = 'simulando', 'Simulando'
        SIMULADO = 'simulado', 'Simulado'
        REVISION = 'revision', 'En Revisión'
        APROBADO = 'aprobado', 'Aprobado'
        APLICANDO = 'aplicando', 'Aplicando'
        APLICADO = 'aplicado', 'Aplicado'
        CANCELADO = 'cancelado', 'Cancelado'
        ERROR = 'error', 'Error'

    class TipoAumento(models.TextChoices):
        PORCENTAJE_UNIFORME = 'porcentaje_uniforme', 'Porcentaje Uniforme'
        AUMENTO_SMLMV = 'aumento_smlmv', 'Aumento por SMLMV'
        NIVELACION = 'nivelacion', 'Nivelación Salarial'
        ESCALA_GRADO = 'escala_grado', 'Escala por Grado'
        TABLA_SALARIAL = 'tabla_salarial', 'Tabla Salarial'

    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='simulaciones_retroactivo',
    )

    # Datos de la simulación
    nombre = models.CharField(max_length=255)
    descripcion = models.TextField(blank=True, null=True)

    # Tipo y configuración del aumento
    tipo_aumento = models.CharField(
        max_length=30,
        choices=TipoAumento.choices,
        default=TipoAumento.PORCENTAJE_UNIFORME,
    )
    porcentaje_aumento = models.DecimalField(
        max_digits=7, decimal_places=4, null=True, blank=True,
        help_text='Porcentaje de aumento (ej: 0.0912 para 9.12%)',
    )
    nuevo_smlmv = models.IntegerField(null=True, blank=True, help_text='Nuevo SMLMV en pesos')
    nuevo_auxilio_transporte = models.IntegerField(null=True, blank=True)

    # Porcentajes de ajuste para auxilios (null = no ajustar ese componente)
    porcentaje_auxilio_transporte = models.DecimalField(
        max_digits=7, decimal_places=4, null=True, blank=True,
        help_text='% de incremento para auxilio de transporte (ej: 0.0912 = 9.12%). '
                  'null = no ajustar. Solo aplica a empleados con subsidio_transporte=True.',
    )
    porcentaje_subsidio_alimentacion = models.DecimalField(
        max_digits=7, decimal_places=4, null=True, blank=True,
        help_text='% de incremento para subsidio de alimentación. '
                  'null = no ajustar. Solo aplica a empleados con subsidio_alimentacion=True.',
    )
    porcentaje_auxilio_conectividad = models.DecimalField(
        max_digits=7, decimal_places=4, null=True, blank=True,
        help_text='% de incremento para auxilio de conectividad digital. '
                  'null = no ajustar. Solo aplica a empleados con auxilio_conectividad=True.',
    )

    # Decreto que respalda el retroactivo
    numero_decreto = models.CharField(max_length=50, blank=True, null=True)
    fecha_decreto = models.DateField(null=True, blank=True)

    # Rango de fechas que cubre el retroactivo
    fecha_desde = models.DateField(help_text='Desde cuándo aplica el aumento')
    fecha_hasta = models.DateField(help_text='Hasta cuándo se calcula el retroactivo')
    fecha_vigencia = models.DateField(
        null=True, blank=True,
        help_text='Fecha de vigencia del aumento salarial',
    )

    # Valores anteriores y nuevos (resumen global)
    valor_anterior = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    valor_nuevo = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Opciones
    incluir_retirados = models.BooleanField(default=False)

    # Empleados incluidos (JSON con lista de IDs)
    empleados_ids = models.JSONField(default=list)
    cantidad_empleados = models.IntegerField(default=0)
    total_empleados = models.IntegerField(default=0)
    meses_retroactivo = models.IntegerField(default=0)

    # Totales calculados
    total_diferencia = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_aportes = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_retroactivo = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_deducciones_empleado = models.DecimalField(
        max_digits=15, decimal_places=2, default=0,
        help_text='Suma de deducciones del empleado (salud+pensión+FSP) de todos los detalles',
    )

    # Detalle por empleado (JSON)
    detalle_empleados = models.JSONField(default=list)

    # Estado
    estado = models.CharField(
        max_length=15,
        choices=EstadoSimulacion.choices,
        default=EstadoSimulacion.BORRADOR,
    )

    # Período donde se aplica el retroactivo
    periodo_aplicacion = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='simulaciones_retroactivo',
    )

    # Documentos presupuestales generados
    cdp_retroactivo = models.ForeignKey(
        'presupuestal.CertificadoDisponibilidadPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='simulaciones_retroactivo',
    )
    rp_retroactivo = models.ForeignKey(
        'presupuestal.RegistroPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='simulaciones_retroactivo',
    )
    op_retroactivo = models.ForeignKey(
        'presupuestal.ObligacionPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='simulaciones_retroactivo',
    )
    pp_retroactivo = models.ForeignKey(
        'presupuestal.PagoPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='simulaciones_retroactivo',
    )

    # Documentos TP2 — Aportes Patronales y Parafiscales
    cdp_patronal = models.ForeignKey(
        'presupuestal.CertificadoDisponibilidadPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='simulaciones_retroactivo_patronal',
    )
    rp_patronal = models.ForeignKey(
        'presupuestal.RegistroPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='simulaciones_retroactivo_patronal',
    )
    op_patronal = models.ForeignKey(
        'presupuestal.ObligacionPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='simulaciones_retroactivo_patronal',
    )
    pp_patronal = models.ForeignKey(
        'presupuestal.PagoPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='simulaciones_retroactivo_patronal',
    )

    # Comprobante de Egreso
    ce_retroactivo = models.ForeignKey(
        'contabilidad.ComprobanteEgresoNomina',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='simulaciones_retroactivo',
    )

    # Notas y auditoría
    notas = models.TextField(blank=True, null=True)
    observaciones_aprobacion = models.TextField(
        blank=True,
        default='',
        verbose_name='Observaciones de aprobación',
    )

    fecha_simulacion = models.DateTimeField(auto_now_add=True)
    fecha_ejecucion = models.DateTimeField(null=True, blank=True)
    fecha_aprobacion = models.DateTimeField(null=True, blank=True)
    fecha_aplicacion = models.DateTimeField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_simulaciones_retroactivo'
        verbose_name = 'Simulación de Retroactivo'
        verbose_name_plural = 'Simulaciones de Retroactivo'
        indexes = [
            models.Index(fields=['empresa', 'estado']),
        ]

    def __str__(self):
        return f"{self.nombre} - {self.total_empleados} empleados - ${self.total_retroactivo:,.0f}"


class DetalleRetroactivo(models.Model):
    """
    Detalle por empleado de una simulación de retroactivo.
    Almacena el cálculo individual antes de aplicar.
    """
    simulacion = models.ForeignKey(
        SimulacionRetroactivo,
        on_delete=models.CASCADE,
        related_name='detalles',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='detalles_retroactivo',
    )

    salario_anterior = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    salario_nuevo = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    diferencia_mensual = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    meses_afectados = models.IntegerField(default=0)
    meses_retroactivo = models.IntegerField(default=0)
    total_retroactivo = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Diferencias en seguridad social y provisiones
    diferencia_seguridad_social = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    diferencia_provisiones = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Desglose de diferencia por componente (default 0 = componente no aplica o no ajustado)
    diferencia_auxilio_transporte = models.DecimalField(
        max_digits=15, decimal_places=2, default=0,
        help_text='Retroactivo total del auxilio de transporte para este empleado.',
    )
    diferencia_subsidio_alimentacion = models.DecimalField(
        max_digits=15, decimal_places=2, default=0,
        help_text='Retroactivo total del subsidio de alimentación para este empleado.',
    )
    diferencia_auxilio_conectividad = models.DecimalField(
        max_digits=15, decimal_places=2, default=0,
        help_text='Retroactivo total del auxilio de conectividad para este empleado.',
    )

    # Deducciones del empleado (desglosadas)
    deduccion_salud = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='4% del IBC retroactivo — aporte empleado a salud')
    deduccion_pension = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='4% del IBC retroactivo — aporte empleado a pensión')
    fsp_solidaridad = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='1% FSP solidaridad (si salario_nuevo > 4 SMLMV)')
    fsp_subsistencia = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='FSP subsistencia escalonado (si salario_nuevo > 16 SMLMV)')

    # Aportes patronales sobre la diferencia (sector público)
    aporte_salud_patronal = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='8.5% IBC — aporte empleador a salud')
    aporte_pension_patronal = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='12% IBC — aporte empleador a pensión')
    aporte_arl = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='Tasa por clase de riesgo ARL')
    aporte_caja = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='4% IBC — Caja de Compensación Familiar')
    aporte_icbf = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='3% IBC — ICBF (sector público no exonerado)')
    aporte_sena = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='0.5% IBC — SENA tarifa sector público')
    aporte_esap = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='0.5% IBC — ESAP')
    aporte_men = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='1% IBC — Ministerio de Educación Nacional')
    total_aportes_patronales = models.DecimalField(max_digits=15, decimal_places=2, default=0,
        help_text='Suma de todos los aportes patronales sobre la diferencia')

    total_bruto = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_deducciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_neto = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Estado de aplicación
    aplicado = models.BooleanField(default=False)
    fecha_aplicacion = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nomina_detalle_retroactivo'
        verbose_name = 'Detalle de Retroactivo'
        verbose_name_plural = 'Detalles de Retroactivo'
        unique_together = [['simulacion', 'empleado']]

    def __str__(self):
        return f"Detalle Retro: {self.empleado_id} - ${self.total_neto:,.0f}"


class ReajustePrestaciones(models.Model):
    """
    Reajuste de prestaciones sociales ya pagadas cuando se aplica un retroactivo salarial.
    Sector público colombiano — DAFP Concepto 241371/2023.

    Cuando un decreto de aumento salarial se expide con retroactividad, las prestaciones
    sociales liquidadas con el salario anterior deben reliquidarse con el nuevo salario
    (último devengado — CST Arts. 249, 253).

    Este modelo registra el cálculo de la diferencia y la liquidación resultante.
    """

    class EstadoReajuste(models.TextChoices):
        CALCULADO = 'calculado', 'Calculado (pendiente liquidar)'
        LIQUIDADO = 'liquidado', 'Liquidado (liquidaciones generadas)'
        CANCELADO = 'cancelado', 'Cancelado'

    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='reajustes_prestaciones',
    )
    simulacion = models.OneToOneField(
        SimulacionRetroactivo,
        on_delete=models.CASCADE,
        related_name='reajuste_prestaciones',
    )

    estado = models.CharField(
        max_length=15,
        choices=EstadoReajuste.choices,
        default=EstadoReajuste.CALCULADO,
    )

    # Totales
    total_reajuste = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_empleados = models.IntegerField(default=0)

    # Detalle por empleado (JSON)
    # Estructura: [{
    #   "empleado_id": int, "empleado_nombre": str,
    #   "salario_anterior": str, "salario_nuevo": str,
    #   "liquidaciones": [{
    #       "liquidacion_id": int, "tipo": str, "fecha_inicio": str, "fecha_fin": str,
    #       "reajuste_cesantias": str, "reajuste_intereses_cesantias": str,
    #       "reajuste_prima_servicios": str, "reajuste_prima_navidad": str,
    #       "reajuste_vacaciones": str, "reajuste_prima_vacaciones": str,
    #       "reajuste_bonificacion_recreacion": str, "reajuste_bonificacion_servicios": str,
    #       "reajuste_total": str
    #   }],
    #   "reajuste_total_empleado": str
    # }]
    detalle_empleados = models.JSONField(default=list)

    # IDs de las liquidaciones de reajuste generadas (estado=LIQUIDADO)
    liquidaciones_generadas_ids = models.JSONField(
        default=list,
        help_text='IDs de LiquidacionPrestaciones creadas como reajuste',
    )

    fecha_calculo = models.DateTimeField(auto_now_add=True)
    fecha_liquidacion = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_reajuste_prestaciones'
        verbose_name = 'Reajuste de Prestaciones Sociales'
        verbose_name_plural = 'Reajustes de Prestaciones Sociales'

    def __str__(self):
        return f"Reajuste {self.simulacion.nombre} — ${self.total_reajuste:,.0f} ({self.total_empleados} empleados)"


class LiquidacionRetroactivo(models.Model):
    """
    Liquidación final de retroactivos aplicados
    """
    
    class EstadoLiquidacion(models.TextChoices):
        PENDIENTE = 'pendiente', 'Pendiente'
        LIQUIDADO = 'liquidado', 'Liquidado'
        PAGADO = 'pagado', 'Pagado'
        ANULADO = 'anulado', 'Anulado'
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='liquidaciones_retroactivo',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='liquidaciones_retroactivo',
    )
    simulacion = models.ForeignKey(
        SimulacionRetroactivo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='liquidaciones',
    )
    periodo = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='liquidaciones_retroactivo',
    )
    
    # Rango de fechas
    fecha_desde = models.DateField()
    fecha_hasta = models.DateField()
    
    # Valores
    valor_anterior = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    valor_nuevo = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    diferencia_mensual = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    meses_afectados = models.IntegerField(default=0)
    
    # Desglose del retroactivo
    retroactivo_salarial = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    retroactivo_aportes_salud = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    retroactivo_aportes_pension = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    retroactivo_arl = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Totales
    total_bruto = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_deducciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_neto = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Estado
    estado = models.CharField(
        max_length=15,
        choices=EstadoLiquidacion.choices,
        default=EstadoLiquidacion.PENDIENTE,
    )
    
    fecha_liquidacion = models.DateField()
    fecha_pago = models.DateField(blank=True, null=True)
    
    observaciones = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_liquidaciones_retroactivo'
        verbose_name = 'Liquidación de Retroactivo'
        verbose_name_plural = 'Liquidaciones de Retroactivo'
        indexes = [
            models.Index(fields=['empresa', 'empleado']),
            models.Index(fields=['estado']),
        ]

    def __str__(self):
        return f"{self.empleado.codigo} - ${self.total_neto:,.0f}"