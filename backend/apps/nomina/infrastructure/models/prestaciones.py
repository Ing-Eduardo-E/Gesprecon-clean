"""
Modelos de Prestaciones Sociales - Nómina
Réplica de: prestacionesSociales, prestaciones, factoresSalariales,
            prestacionFactores, calculosPrestaciones, 
            detallesCalculoPrestaciones, historialFondosCesantias,
            compensacionesVacaciones
"""
from apps.comun.models import Empresa
from django.db import models


class PrestacionesSociales(models.Model):
    """
    Control general de prestaciones sociales por empleado
    """
    
    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='prestaciones_sociales',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='prestaciones_sociales',
    )
    
    # ========================================
    # PERÍODO
    # ========================================
    anio = models.IntegerField()
    
    # ========================================
    # ACUMULADOS CESANTÍAS
    # ========================================
    cesantias_acumuladas = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    intereses_cesantias_acumulados = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # ========================================
    # ACUMULADOS PRIMA
    # ========================================
    prima_junio_acumulada = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    prima_diciembre_acumulada = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # ========================================
    # ACUMULADOS VACACIONES
    # ========================================
    dias_vacaciones_acumulados = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    vacaciones_acumuladas = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # Prima de vacaciones (sector público)
    prima_vacaciones_acumulada = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    # ========================================
    # ACUMULADOS BONIFICACIONES Y PRIMA SERVICIOS
    # ========================================
    bonificacion_servicios_acumulada = models.DecimalField(
        max_digits=18, decimal_places=2, default=0,
        verbose_name='Bonificación por servicios acumulada'
    )
    bonificacion_recreacion_acumulada = models.DecimalField(
        max_digits=18, decimal_places=2, default=0,
        verbose_name='Bonificación especial de recreación acumulada'
    )
    prima_servicios_acumulada = models.DecimalField(
        max_digits=18, decimal_places=2, default=0,
        verbose_name='Prima de servicios acumulada'
    )

    # ========================================
    # FECHAS DE CORTE
    # ========================================
    fecha_ultimo_pago_cesantias = models.DateField(blank=True, null=True)
    fecha_ultimo_pago_prima = models.DateField(blank=True, null=True)
    fecha_ultimo_pago_vacaciones = models.DateField(blank=True, null=True)
    fecha_ultimo_pago_prima_servicios = models.DateField(blank=True, null=True)
    fecha_ultimo_pago_bonificacion_servicios = models.DateField(blank=True, null=True)
    fecha_ultimo_pago_bonificacion_recreacion = models.DateField(blank=True, null=True)
    
    # ========================================
    # AUDITORÍA
    # ========================================
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_prestaciones_sociales'
        verbose_name = 'Prestaciones Sociales'
        verbose_name_plural = 'Prestaciones Sociales'
        unique_together = [['empresa', 'empleado', 'anio']]
        indexes = [
            models.Index(fields=['empresa', 'anio']),
        ]

    def __str__(self):
        return f"{self.empleado.codigo} - {self.anio}"


class Prestacion(models.Model):
    """
    Definición de tipos de prestaciones
    """
    
    class TipoPrestacion(models.TextChoices):
        CESANTIAS = 'cesantias', 'Cesantías'
        INTERESES_CESANTIAS = 'intereses_cesantias', 'Intereses sobre Cesantías'
        PRIMA_SERVICIOS = 'prima_servicios', 'Prima de Servicios'
        PRIMA_NAVIDAD = 'prima_navidad', 'Prima de Navidad'
        VACACIONES = 'vacaciones', 'Vacaciones'
        PRIMA_VACACIONES = 'prima_vacaciones', 'Prima de Vacaciones'
        BONIFICACION_RECREACION = 'bonificacion_recreacion', 'Bonificación por Recreación'
        BONIFICACION_SERVICIOS = 'bonificacion_servicios', 'Bonificación por Servicios Prestados'
    
    codigo = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=100)
    tipo = models.CharField(
        max_length=30,
        choices=TipoPrestacion.choices,
    )
    descripcion = models.TextField(blank=True, null=True)
    
    # Parámetros de cálculo
    porcentaje_base = models.DecimalField(max_digits=8, decimal_places=4, default=0)
    dias_base = models.IntegerField(default=0)
    
    # Aplica a sector público o privado
    aplica_sector_publico = models.BooleanField(default=True)
    aplica_sector_privado = models.BooleanField(default=True)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_prestaciones'
        verbose_name = 'Prestación'
        verbose_name_plural = 'Prestaciones'

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class FactorSalarial(models.Model):
    """
    Factores salariales para cálculo de prestaciones
    Decreto 1045 de 1978 para sector público
    """
    codigo = models.CharField(max_length=30, unique=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True, null=True)
    
    # Configuración
    es_factor_salarial = models.BooleanField(default=True)  # Cuenta para prestaciones
    es_base_seguridad_social = models.BooleanField(default=True)  # Cuenta para IBC
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_factores_salariales'
        verbose_name = 'Factor Salarial'
        verbose_name_plural = 'Factores Salariales'

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class PrestacionFactor(models.Model):
    """
    Relación entre prestaciones y factores salariales
    Define qué factores salariales aplican para cada prestación
    """
    prestacion = models.ForeignKey(
        Prestacion,
        on_delete=models.CASCADE,
        related_name='factores',
    )
    factor = models.ForeignKey(
        FactorSalarial,
        on_delete=models.CASCADE,
        related_name='prestaciones',
    )
    
    # Porcentaje de inclusión (usualmente 100%)
    porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=100)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nomina_prestacion_factores'
        verbose_name = 'Prestación Factor'
        verbose_name_plural = 'Prestación Factores'
        unique_together = [['prestacion', 'factor']]

    def __str__(self):
        return f"{self.prestacion.codigo} - {self.factor.codigo}"


class CalculoPrestacion(models.Model):
    """
    Cálculos de prestaciones realizados
    """
    
    class TipoCalculo(models.TextChoices):
        PROVISION = 'provision', 'Provisión Mensual'
        PAGO = 'pago', 'Pago'
        LIQUIDACION = 'liquidacion', 'Liquidación'
    
    class EstadoCalculo(models.TextChoices):
        BORRADOR = 'borrador', 'Borrador'
        CALCULADO = 'calculado', 'Calculado'
        APROBADO = 'aprobado', 'Aprobado'
        PAGADO = 'pagado', 'Pagado'
        ANULADO = 'anulado', 'Anulado'
    
    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='calculos_prestaciones',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='calculos_prestaciones',
    )
    prestacion = models.ForeignKey(
        Prestacion,
        on_delete=models.CASCADE,
        related_name='calculos',
    )
    periodo = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='calculos_prestaciones',
    )
    
    # ========================================
    # TIPO Y PERÍODO
    # ========================================
    tipo_calculo = models.CharField(
        max_length=15,
        choices=TipoCalculo.choices,
    )
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    dias_base = models.IntegerField(default=0)
    
    # ========================================
    # VALORES DE CÁLCULO
    # ========================================
    salario_base = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_factores = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    valor_calculado = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    valor_pagado = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # ========================================
    # ESTADO
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoCalculo.choices,
        default=EstadoCalculo.BORRADOR,
    )
    
    fecha_calculo = models.DateTimeField(blank=True, null=True)
    fecha_pago = models.DateTimeField(blank=True, null=True)
    
    observaciones = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_calculos_prestaciones'
        verbose_name = 'Cálculo de Prestación'
        verbose_name_plural = 'Cálculos de Prestaciones'
        indexes = [
            models.Index(fields=['empresa', 'empleado', 'prestacion']),
            models.Index(fields=['periodo']),
        ]

    def __str__(self):
        return f"{self.empleado.codigo} - {self.prestacion.codigo} - ${self.valor_calculado:,.0f}"


class DetalleCalculoPrestacion(models.Model):
    """
    Detalle de factores incluidos en un cálculo de prestación
    """
    calculo = models.ForeignKey(
        CalculoPrestacion,
        on_delete=models.CASCADE,
        related_name='detalles',
    )
    factor = models.ForeignKey(
        FactorSalarial,
        on_delete=models.CASCADE,
        related_name='detalles_calculo',
    )
    
    valor = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    porcentaje_aplicado = models.DecimalField(max_digits=5, decimal_places=2, default=100)
    valor_aplicado = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nomina_detalles_calculo_prestaciones'
        verbose_name = 'Detalle Cálculo Prestación'
        verbose_name_plural = 'Detalles Cálculo Prestaciones'

    def __str__(self):
        return f"{self.calculo.id} - {self.factor.codigo} - ${self.valor_aplicado:,.0f}"


class HistorialFondoCesantias(models.Model):
    """
    Historial de consignación de cesantías a fondos
    """
    
    class TipoMovimiento(models.TextChoices):
        CONSIGNACION = 'consignacion', 'Consignación'
        RETIRO_PARCIAL = 'retiro_parcial', 'Retiro Parcial'
        RETIRO_TOTAL = 'retiro_total', 'Retiro Total'
        TRASLADO = 'traslado', 'Traslado'
    
    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='historial_fondos_cesantias',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='historial_fondos_cesantias',
    )
    fondo = models.ForeignKey(
        'nomina.FondoCesantias',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='historial',
    )
    
    # ========================================
    # DATOS DEL MOVIMIENTO
    # ========================================
    tipo_movimiento = models.CharField(
        max_length=20,
        choices=TipoMovimiento.choices,
    )
    fecha_movimiento = models.DateField()
    anio = models.IntegerField()
    
    valor_cesantias = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    valor_intereses = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    valor_total = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Documento de soporte
    numero_comprobante = models.CharField(max_length=50, blank=True, null=True)
    
    observaciones = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nomina_historial_fondos_cesantias'
        verbose_name = 'Historial Fondo Cesantías'
        verbose_name_plural = 'Historial Fondos Cesantías'
        indexes = [
            models.Index(fields=['empresa', 'empleado']),
            models.Index(fields=['anio']),
        ]

    def __str__(self):
        return f"{self.empleado.codigo} - {self.anio} - ${self.valor_total:,.0f}"


class CompensacionVacaciones(models.Model):
    """
    Compensación de vacaciones en dinero
    """
    
    class TipoCompensacion(models.TextChoices):
        PARCIAL = 'parcial', 'Compensación Parcial'
        TOTAL = 'total', 'Compensación Total'
        LIQUIDACION = 'liquidacion', 'En Liquidación'
    
    class EstadoCompensacion(models.TextChoices):
        SOLICITADA = 'solicitada', 'Solicitada'
        APROBADA = 'aprobada', 'Aprobada'
        PAGADA = 'pagada', 'Pagada'
        RECHAZADA = 'rechazada', 'Rechazada'
    
    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='compensaciones_vacaciones',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='compensaciones_vacaciones',
    )
    periodo = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='compensaciones_vacaciones',
    )
    
    # ========================================
    # DATOS DE LA COMPENSACIÓN
    # ========================================
    tipo = models.CharField(
        max_length=15,
        choices=TipoCompensacion.choices,
    )
    
    # Días
    dias_compensados = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    
    # Período que cubre
    fecha_inicio_periodo = models.DateField()
    fecha_fin_periodo = models.DateField()
    
    # Valores
    salario_base = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    valor_dia = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    valor_total = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Prima de vacaciones (sector público)
    incluye_prima_vacaciones = models.BooleanField(default=False)
    valor_prima_vacaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # ========================================
    # ESTADO
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoCompensacion.choices,
        default=EstadoCompensacion.SOLICITADA,
    )
    
    fecha_solicitud = models.DateField(blank=True, null=True)
    fecha_aprobacion = models.DateField(blank=True, null=True)
    fecha_pago = models.DateField(blank=True, null=True)
    
    observaciones = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_compensaciones_vacaciones'
        verbose_name = 'Compensación de Vacaciones'
        verbose_name_plural = 'Compensaciones de Vacaciones'
        indexes = [
            models.Index(fields=['empresa', 'empleado']),
            models.Index(fields=['estado']),
        ]

    def __str__(self):
        return f"{self.empleado.codigo} - {self.dias_compensados} días - ${self.valor_total:,.0f}"


class LiquidacionPrestaciones(models.Model):
    """
    Liquidación de prestaciones sociales (cesantías, intereses, prima, vacaciones)
    """
    
    class TipoLiquidacion(models.TextChoices):
        PARCIAL = 'parcial', 'Liquidación Parcial'
        DEFINITIVA = 'definitiva', 'Liquidación Definitiva'
        RETIRO = 'retiro', 'Liquidación por Retiro'
        POR_PERIODO_ACTIVO = 'por_periodo_activo', 'Pago por Periodo (Activo)'
    
    class EstadoLiquidacion(models.TextChoices):
        BORRADOR = 'borrador', 'Borrador'
        APROBADA = 'aprobada', 'Aprobada'
        EN_PAGO = 'en_pago', 'En Pago (documentos generados, pendiente tesorería)'
        PAGADA = 'pagada', 'Pagada'
        ANULADA = 'anulada', 'Anulada'

    class TipoAjuste(models.TextChoices):
        INICIAL = 'inicial', 'Liquidación Inicial'
        COMPLEMENTO = 'complemento', 'Complemento (pago parcial pendiente)'
        RETROACTIVO = 'retroactivo', 'Ajuste por Retroactivo Salarial'
        ANULACION_PARCIAL = 'anulacion_parcial', 'Anulación Parcial'
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='liquidaciones_prestaciones',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='liquidaciones_prestaciones',
    )
    tipo = models.CharField(
        max_length=25,
        choices=TipoLiquidacion.choices,
        default=TipoLiquidacion.PARCIAL,
    )

    # Período que cubre
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    fecha_liquidacion = models.DateField()
    fecha_procesamiento = models.DateField(
        blank=True, null=True,
        help_text='Fecha real del trámite/pago (puede diferir de fecha_liquidacion que es fin del período)',
    )
    motivo_retiro = models.CharField(max_length=50, blank=True, null=True)

    # Trazabilidad de ajustes y complementos
    tipo_ajuste = models.CharField(
        max_length=20,
        choices=TipoAjuste.choices,
        default=TipoAjuste.INICIAL,
        help_text='Indica si es liquidación original, complemento o ajuste por retroactivo',
    )
    liquidacion_origen = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ajustes',
        help_text='Liquidación original que este ajuste/complemento corrige',
    )
    
    # Valores liquidados
    cesantias = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    intereses_cesantias = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    prima_servicios = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    prima_vacaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    vacaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    bonificacion_recreacion = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    prima_navidad = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    bonificacion_servicios = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # Total
    total_bruto = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    deducciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    total_neto = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # Estado
    estado = models.CharField(
        max_length=15,
        choices=EstadoLiquidacion.choices,
        default=EstadoLiquidacion.BORRADOR,
    )
    
    observaciones = models.TextField(blank=True, null=True)

    # Snapshot del desglose de cálculo (generado por simular() al crear la liquidación).
    # Permite regenerar la resolución sin recalcular y garantiza integridad documental.
    desglose_calculo = models.JSONField(
        null=True, blank=True,
        help_text='Desglose detallado del cálculo por prestación (snapshot inmutable)',
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_liquidaciones_prestaciones'
        verbose_name = 'Liquidación de Prestaciones'
        verbose_name_plural = 'Liquidaciones de Prestaciones'
        indexes = [
            models.Index(fields=['empresa', 'empleado']),
            models.Index(fields=['estado']),
        ]

    def __str__(self):
        return f"{self.empleado.codigo} - {self.get_tipo_display()} - ${self.total_neto:,.0f}"


class SolicitudVacaciones(models.Model):
    """
    Solicitudes de vacaciones de empleados
    """
    
    class EstadoSolicitud(models.TextChoices):
        PENDIENTE = 'pendiente', 'Pendiente'
        APROBADA = 'aprobada', 'Aprobada'
        RECHAZADA = 'rechazada', 'Rechazada'
        CANCELADA = 'cancelada', 'Cancelada'
        DISFRUTADA = 'disfrutada', 'Disfrutada'

    class TipoLiquidacion(models.TextChoices):
        DESCANSO = 'descanso', 'Descanso Remunerado'
        COMPENSACION = 'compensacion', 'Compensación en Dinero'
        INDEMNIZACION = 'indemnizacion', 'Indemnización (Sector Público)'
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='solicitudes_vacaciones',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='solicitudes_vacaciones',
    )
    
    # Fechas
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    dias_solicitados = models.IntegerField()
    dias_habiles = models.IntegerField()

    # Tipo de liquidación y datos para indemnización (sector público)
    tipo_liquidacion = models.CharField(
        max_length=20,
        choices=TipoLiquidacion.choices,
        default=TipoLiquidacion.DESCANSO,
        help_text="Modalidad de liquidación de vacaciones",
    )
    dias_calendario = models.IntegerField(
        blank=True, null=True,
        help_text="Días calendario reconocidos (solo para indemnización sector público)",
    )
    fecha_aniversario = models.DateField(
        blank=True, null=True,
        help_text="Fecha de aniversario del empleado (ingreso + N años) usada en indemnización",
    )
    
    # Período que cubre
    periodo_inicio = models.DateField(help_text="Inicio del período de vacaciones causadas")
    periodo_fin = models.DateField(help_text="Fin del período de vacaciones causadas")
    
    # Estado
    estado = models.CharField(
        max_length=15,
        choices=EstadoSolicitud.choices,
        default=EstadoSolicitud.PENDIENTE,
    )
    
    # Aprobación
    fecha_solicitud = models.DateField(auto_now_add=True)
    fecha_aprobacion = models.DateField(blank=True, null=True)
    aprobado_por = models.CharField(max_length=255, blank=True, null=True)
    
    observaciones = models.TextField(blank=True, null=True)
    motivo_rechazo = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_solicitudes_vacaciones'
        verbose_name = 'Solicitud de Vacaciones'
        verbose_name_plural = 'Solicitudes de Vacaciones'
        indexes = [
            models.Index(fields=['empresa', 'empleado']),
            models.Index(fields=['estado']),
        ]

    def __str__(self):
        return f"{self.empleado.codigo} - {self.fecha_inicio} a {self.fecha_fin} ({self.dias_habiles} días)"


class ControlVacaciones(models.Model):
    """
    Control y seguimiento de vacaciones por empleado
    """
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='control_vacaciones',
    )
    empleado = models.OneToOneField(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='control_vacaciones',
    )
    
    # Días acumulados
    dias_causados = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    dias_disfrutados = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    dias_compensados = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    dias_pendientes = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    
    # Último período procesado
    ultimo_periodo_causado = models.DateField(blank=True, null=True)
    ultimo_periodo_disfrutado = models.DateField(blank=True, null=True)
    
    # Año actual
    dias_causados_anio = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    dias_disfrutados_anio = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_control_vacaciones'
        verbose_name = 'Control de Vacaciones'
        verbose_name_plural = 'Control de Vacaciones'

    def __str__(self):
        return f"{self.empleado.codigo} - Pendientes: {self.dias_pendientes} días"