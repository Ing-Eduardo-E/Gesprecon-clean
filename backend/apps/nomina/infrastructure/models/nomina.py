"""
Modelos de Nómina - Períodos y Cálculos
Réplica de: periodosNomina, nominaEmpleados
Incluye todos los campos de cálculo del schema.ts
"""
from apps.comun.models import Empresa
from django.db import models


class PeriodoNomina(models.Model):
    """
    Períodos de nómina: mensuales o quincenales
    """
    
    class TipoPeriodo(models.TextChoices):
        MENSUAL = 'mensual', 'Mensual'
        PRIMERA_QUINCENA = 'primera_quincena', 'Primera Quincena'
        SEGUNDA_QUINCENA = 'segunda_quincena', 'Segunda Quincena'
        PRIMA_SERVICIOS = 'prima_servicios', 'Prima de Servicios'
        PRIMA_NAVIDAD = 'prima_navidad', 'Prima de Navidad'
        CESANTIAS = 'cesantias', 'Cesantías'
        INTERESES_CESANTIAS = 'intereses_cesantias', 'Intereses Cesantías'
        LIQUIDACION = 'liquidacion', 'Liquidación'
        VACACIONES = 'vacaciones', 'Vacaciones'
    
    class EstadoPeriodo(models.TextChoices):
        BORRADOR = 'borrador', 'Borrador'
        CALCULADO = 'calculado', 'Calculado'
        APROBADO = 'aprobado', 'Aprobado'
        PAGADO = 'pagado', 'Pagado'
        CERRADO = 'cerrado', 'Cerrado'
        ANULADO = 'anulado', 'Anulado'
    
    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='periodos_nomina',
    )
    
    # ========================================
    # IDENTIFICACIÓN DEL PERÍODO
    # ========================================
    anio = models.IntegerField()
    mes = models.IntegerField()
    tipo_periodo = models.CharField(
        max_length=25,
        choices=TipoPeriodo.choices,
    )
    
    # Código único del período
    codigo = models.CharField(max_length=30, db_index=True)  # Ej: "2025-01-M", "2025-01-Q1"
    
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    fecha_pago = models.DateField(blank=True, null=True)
    
    # ========================================
    # DÍAS DEL PERÍODO
    # ========================================
    dias_laborados = models.IntegerField(default=30)
    dias_habiles = models.IntegerField(blank=True, null=True)
    
    # ========================================
    # TOTALES DEL PERÍODO
    # ========================================
    total_empleados = models.IntegerField(default=0)
    total_devengados = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_deducciones = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_aportes_patronales = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_provisiones = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    total_neto_pagar = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # ========================================
    # ESTADO Y CONTROL
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoPeriodo.choices,
        default=EstadoPeriodo.BORRADOR,
    )

    documentos_certificados = models.BooleanField(
        default=False,
        verbose_name='Documentos Certificados',
        help_text='Indica si los CDPs han sido certificados y RPs expedidos'
    )

    fecha_calculo = models.DateTimeField(blank=True, null=True)
    fecha_aprobacion = models.DateTimeField(blank=True, null=True)
    fecha_pago_real = models.DateTimeField(blank=True, null=True)
    fecha_cierre = models.DateTimeField(blank=True, null=True)

    # ========================================
    # FECHAS RETROACTIVAS PARA DOCUMENTOS PRESUPUESTALES
    # ========================================
    fecha_op  = models.DateField(null=True, blank=True, verbose_name='Fecha OP')
    fecha_pp  = models.DateField(null=True, blank=True, verbose_name='Fecha Pago PP')

    # ========================================
    # FECHA ÚNICA DE EXPEDICIÓN PARA DOCUMENTOS PRESUPUESTALES
    # ========================================
    fecha_expedicion_documentos = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Expedición de OP',
        help_text='Fecha única que se aplicará a la OP al aprobar la nómina. '
                   'Si se deja vacío, el sistema usará la fecha de aprobación.'
    )

    # ========================================
    # NÚMEROS MANUALES (referencia a documentos físicos retroactivos)
    # ========================================
    numero_rp_nomina = models.CharField(
        max_length=30, null=True, blank=True, verbose_name='N° RP Global',
        help_text='Número manual del RP físico vinculado a esta nómina.'
    )
    numero_op_nomina = models.CharField(
        max_length=30, null=True, blank=True, verbose_name='N° OP',
        help_text='Número manual de la OP física. Si se deja vacío se autogenera.'
    )

    cdp_nomina = models.ForeignKey(
        'presupuestal.CertificadoDisponibilidadPresupuestal',
        null=True, blank=True, on_delete=models.SET_NULL,
        related_name='periodos_nomina_cdp',
        verbose_name='CDP de Nómina',
        help_text='CDP generado automáticamente al calcular la nómina de este período.'
    )
    rp_global = models.ForeignKey(
        'presupuestal.RegistroPresupuestal',
        null=True, blank=True, on_delete=models.SET_NULL,
        related_name='periodos_nomina_global',
        verbose_name='RP de Nómina',
        help_text='RP generado automáticamente al calcular la nómina de este período.'
    )
    op_nomina = models.ForeignKey(
        'presupuestal.ObligacionPresupuestal',
        null=True, blank=True, on_delete=models.SET_NULL,
        related_name='periodos_nomina_op',
        verbose_name='OP de Nómina',
        help_text='Obligación Presupuestal generada al aprobar la nómina de este período.'
    )
    pp_nomina = models.ForeignKey(
        'presupuestal.PagoPresupuestal',
        null=True, blank=True, on_delete=models.SET_NULL,
        related_name='periodos_nomina_pp',
        verbose_name='Pago de Nómina',
        help_text='Pago Presupuestal generado al aprobar la nómina de este período.'
    )
    
    # ========================================
    # PLANILLA SEGURIDAD SOCIAL (PILA) — PAGO DIFERIDO
    # ========================================
    planilla_pago_diferido = models.BooleanField(
        default=False,
        verbose_name='Planilla PILA en fecha diferida',
        help_text=(
            'Si es True, el pago de la planilla de seguridad social (PILA) '
            'se realizará en una fecha diferente al pago de la nómina. '
            'El comprobante PILA se crea en estado LIQUIDADO hasta que el usuario '
            'registre el pago con la acción pagar-planilla.'
        )
    )
    fecha_pago_planilla = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Pago Planilla PILA',
        help_text='Fecha en que se registró el pago efectivo de la planilla PILA.'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    notas = models.TextField(blank=True, null=True)
    notas_cierre = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas de cierre',
        help_text='Observaciones registradas al momento del cierre del período'
    )
    advertencias_cierre = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Advertencias de cierre',
        help_text='Lista de advertencias generadas durante el cierre (ej: fallo en causación contable)'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_periodos'
        verbose_name = 'Período de Nómina'
        verbose_name_plural = 'Períodos de Nómina'
        unique_together = [['empresa', 'codigo']]
        indexes = [
            models.Index(fields=['empresa', 'anio', 'mes']),
            models.Index(fields=['empresa', 'estado']),
        ]

    def __str__(self):
        return f"{self.codigo} - {self.get_estado_display()}"


class NominaEmpleado(models.Model):
    """
    Cálculo de nómina por empleado para cada período.
    Incluye TODOS los campos de cálculo del schema.ts (líneas 398-476)
    """
    
    class EstadoNomina(models.TextChoices):
        PENDIENTE = 'pendiente', 'Pendiente'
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
        related_name='nominas_empleados',
    )
    periodo = models.ForeignKey(
        PeriodoNomina,
        on_delete=models.CASCADE,
        related_name='nominas',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='nominas',
    )
    
    # ========================================
    # DATOS BASE DEL CÁLCULO
    # ========================================
    dias_trabajados = models.IntegerField(default=30)
    salario_base = models.DecimalField(max_digits=15, decimal_places=2)
    
    # ========================================
    # DEVENGADOS - SALARIALES
    # ========================================
    sueldo = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    auxilio_transporte = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    auxilio_alimentacion = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # HORAS EXTRAS
    horas_extras_diurnas = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    horas_extras_nocturnas = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    horas_extras_diurnas_festivas = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    horas_extras_nocturnas_festivas = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # RECARGOS
    recargo_nocturno = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    recargo_nocturno_festivo = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    recargo_dominical_festivo = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # BONIFICACIONES Y OTROS
    bonificaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    comisiones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    viaticos = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    otros_devengados = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # INCAPACIDADES Y LICENCIAS PAGADAS
    incapacidades = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    licencias_remuneradas = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    vacaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # PRESTACIONES SOCIALES (sector público)
    prima_servicios = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    prima_navidad = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    prima_tecnica = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    prima_vacaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    cesantias = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    intereses_cesantias = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # ========================================
    # TOTAL DEVENGADOS
    # ========================================
    total_devengados = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # ========================================
    # DEDUCCIONES - APORTES OBLIGATORIOS
    # ========================================
    deduccion_salud = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 4%
    deduccion_pension = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 4%
    deduccion_fsp_solidaridad = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # >4 SMLV
    deduccion_fsp_subsistencia = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # >16 SMLV
    
    # RETENCIÓN EN LA FUENTE
    retencion_fuente = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # APORTES VOLUNTARIOS
    aporte_voluntario_pension = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    aporte_afc = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # LIBRANZAS Y PRÉSTAMOS
    libranzas = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    prestamos = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    anticipos = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # EMBARGOS
    embargos = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # SINDICATO Y COOPERATIVAS
    sindicato = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    cooperativa = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    fondo_empleados = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # OTROS
    otros_descuentos = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # ========================================
    # TOTAL DEDUCCIONES
    # ========================================
    total_deducciones = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # ========================================
    # NETO A PAGAR
    # ========================================
    neto_pagar = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # ========================================
    # IBC (Ingreso Base de Cotización)
    # ========================================
    ibc_salud = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    ibc_pension = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    ibc_arl = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    ibc_parafiscales = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    
    # ========================================
    # APORTES PATRONALES
    # ========================================
    aporte_salud_patronal = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 8.5%
    aporte_pension_patronal = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 12%
    aporte_arl = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # según clase
    
    # PARAFISCALES (NO EXENTO para sector público)
    aporte_caja_compensacion = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 4%
    aporte_icbf = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 3%
    aporte_sena = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 0.5%
    aporte_esap = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 0.5% - ESAP
    aporte_men = models.DecimalField(max_digits=15, decimal_places=2, default=0)   # 1% - Ministerio Educación
    
    total_aportes_patronales = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # ========================================
    # PROVISIONES MENSUALES
    # ========================================
    provision_cesantias = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 8.33%
    provision_intereses_cesantias = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 1% anual
    provision_prima_servicios = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 8.33%
    provision_vacaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 4.17%
    provision_prima_navidad = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 8.33% (sector público)
    provision_prima_vacaciones = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # Dec. Ley 1045/1978
    provision_bonificacion_servicios = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 50% asig. básica (Dec. 1042/1978)
    provision_bonificacion_recreacion = models.DecimalField(max_digits=15, decimal_places=2, default=0)  # 2 días asig. básica (Dec. 1045/1978)

    total_provisiones = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # ========================================
    # COSTO TOTAL DEL EMPLEADO
    # ========================================
    costo_total_empleado = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    
    # ========================================
    # ESTADO Y CONTROL
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoNomina.choices,
        default=EstadoNomina.PENDIENTE,
    )
    
    fecha_calculo = models.DateTimeField(blank=True, null=True)
    fecha_pago = models.DateTimeField(blank=True, null=True)
    
    # ========================================
    # OBSERVACIONES Y AUDITORÍA
    # ========================================
    notas = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_nominas_empleados'
        verbose_name = 'Nómina de Empleado'
        verbose_name_plural = 'Nóminas de Empleados'
        unique_together = [['periodo', 'empleado']]
        indexes = [
            models.Index(fields=['empresa', 'periodo']),
            models.Index(fields=['empleado', 'estado']),
        ]

    def __str__(self):
        return f"{self.periodo.codigo} - {self.empleado.codigo} - ${self.neto_pagar:,.0f}"
