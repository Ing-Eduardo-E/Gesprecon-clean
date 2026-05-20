"""
Modelos de Novedades - Nómina
Réplica de: novedades
Incluye todos los tipos de novedad del schema.ts
"""
from apps.comun.models import Empresa
from django.db import models


class Novedad(models.Model):
    """
    Novedades de nómina: horas extras, incapacidades, vacaciones, 
    bonificaciones, deducciones, etc.
    """
    
    # ========================================
    # TIPOS DE NOVEDAD (TipoNovedad del schema.ts)
    # ========================================
    class TipoNovedad(models.TextChoices):
        # === DEVENGADOS - HORAS EXTRAS Y RECARGOS ===
        HORAS_EXTRAS_DIURNAS = 'horas_extras_diurnas', 'Horas Extras Diurnas (25%)'
        HORAS_EXTRAS_NOCTURNAS = 'horas_extras_nocturnas', 'Horas Extras Nocturnas (75%)'
        HORAS_EXTRAS_DIURNAS_FESTIVAS = 'horas_extras_diurnas_festivas', 'H.E. Diurnas Dominicales/Festivas (100%)'
        HORAS_EXTRAS_NOCTURNAS_FESTIVAS = 'horas_extras_nocturnas_festivas', 'H.E. Nocturnas Dominicales/Festivas (150%)'
        RECARGO_NOCTURNO = 'recargo_nocturno', 'Recargo Nocturno (35%)'
        RECARGO_NOCTURNO_FESTIVO = 'recargo_nocturno_festivo', 'Recargo Nocturno Festivo (110%)'
        RECARGO_DOMINICAL_FESTIVO = 'recargo_dominical_festivo', 'Recargo Dominical/Festivo (75%)'
        
        # === DEVENGADOS - BONIFICACIONES ===
        BONIFICACION = 'bonificacion', 'Bonificación'
        BONIFICACION_OCASIONAL = 'bonificacion_ocasional', 'Bonificación Ocasional'
        BONIFICACION_SERVICIOS = 'bonificacion_servicios', 'Bonificación por Servicios'
        # Art. 10 Ley 4/1992 — alcaldes 5ª/6ª categoría. Devengado pero NO factor salarial
        # (excluido de cesantías, prima, bonificación servicios y demás prestaciones).
        BONIFICACION_DIRECCION = 'bonificacion_direccion', 'Bonificación de Dirección (no factor salarial)'
        PRIMA_SERVICIOS = 'prima_servicios', 'Prima de Servicios'
        PRIMA_NAVIDAD = 'prima_navidad', 'Prima de Navidad'
        PRIMA_VACACIONES = 'prima_vacaciones', 'Prima de Vacaciones'
        PRIMA_TECNICA = 'prima_tecnica', 'Prima Técnica'
        
        # === DEVENGADOS - AUXILIOS ===
        AUXILIO_ALIMENTACION = 'auxilio_alimentacion', 'Auxilio de Alimentación'
        AUXILIO_TRANSPORTE = 'auxilio_transporte', 'Auxilio de Transporte'
        AUXILIO_EDUCACION = 'auxilio_educacion', 'Auxilio de Educación'
        AUXILIO_VIVIENDA = 'auxilio_vivienda', 'Auxilio de Vivienda'
        AUXILIO_CONECTIVIDAD = 'auxilio_conectividad', 'Auxilio de Conectividad'
        AUXILIO_RODAMIENTO = 'auxilio_rodamiento', 'Auxilio de Rodamiento'
        AUXILIO_COMUNICACIONES = 'auxilio_comunicaciones', 'Auxilio de Comunicaciones'
        
        # === DEVENGADOS - COMISIONES Y OTROS ===
        COMISION = 'comision', 'Comisión'
        VIATICOS = 'viaticos', 'Viáticos'
        GASTOS_REPRESENTACION = 'gastos_representacion', 'Gastos de Representación'
        
        # === DEVENGADOS - PAGOS POR AUSENCIAS ===
        VACACIONES = 'vacaciones', 'Vacaciones'
        VACACIONES_COMPENSADAS = 'vacaciones_compensadas', 'Vacaciones Compensadas'
        LICENCIA_REMUNERADA = 'licencia_remunerada', 'Licencia Remunerada'
        
        # === INCAPACIDADES ===
        INCAPACIDAD_ENFERMEDAD_GENERAL = 'incapacidad_enfermedad_general', 'Incapacidad Enfermedad General'
        INCAPACIDAD_ACCIDENTE_TRABAJO = 'incapacidad_accidente_trabajo', 'Incapacidad Accidente de Trabajo'
        INCAPACIDAD_ENFERMEDAD_LABORAL = 'incapacidad_enfermedad_laboral', 'Incapacidad Enfermedad Laboral'
        INCAPACIDAD_MATERNIDAD = 'incapacidad_maternidad', 'Licencia de Maternidad'
        INCAPACIDAD_PATERNIDAD = 'incapacidad_paternidad', 'Licencia de Paternidad'
        
        # === LICENCIAS NO REMUNERADAS ===
        LICENCIA_NO_REMUNERADA = 'licencia_no_remunerada', 'Licencia No Remunerada'
        LICENCIA_LUTO = 'licencia_luto', 'Licencia de Luto'
        LICENCIA_MATERNIDAD = 'licencia_maternidad', 'Licencia de Maternidad'
        LICENCIA_PATERNIDAD = 'licencia_paternidad', 'Licencia de Paternidad'
        SUSPENSION = 'suspension', 'Suspensión'
        
        # === DEDUCCIONES - SALUD Y PENSIÓN ===
        DEDUCCION_SALUD = 'deduccion_salud', 'Deducción Salud (4%)'
        DEDUCCION_PENSION = 'deduccion_pension', 'Deducción Pensión (4%)'
        DEDUCCION_FSP_SOLIDARIDAD = 'deduccion_fsp_solidaridad', 'Deducción Fondo Solidaridad Pensional'
        DEDUCCION_FSP_SUBSISTENCIA = 'deduccion_fsp_subsistencia', 'Deducción Fondo Subsistencia Pensional'
        
        # === DEDUCCIONES - RETENCIÓN EN LA FUENTE ===
        RETENCION_FUENTE = 'retencion_fuente', 'Retención en la Fuente'
        
        # === DEDUCCIONES - LIBRANZAS Y PRÉSTAMOS ===
        LIBRANZA = 'libranza', 'Libranza'
        PRESTAMO_EMPRESA = 'prestamo_empresa', 'Préstamo de Empresa'
        ANTICIPO_NOMINA = 'anticipo_nomina', 'Anticipo de Nómina'
        
        # === DEDUCCIONES - APORTES VOLUNTARIOS ===
        APORTE_AFC = 'aporte_afc', 'Aporte AFC (Ahorro para Fomento Construcción)'
        APORTE_VOLUNTARIO_PENSION = 'aporte_voluntario_pension', 'Aporte Voluntario a Pensión'
        APORTE_COOPERATIVA = 'aporte_cooperativa', 'Aporte Cooperativa'
        FONDO_EMPLEADOS = 'fondo_empleados', 'Fondo de Empleados'
        
        # === DEDUCCIONES - EMBARGOS ===
        EMBARGO_JUDICIAL = 'embargo_judicial', 'Embargo Judicial'
        EMBARGO_ALIMENTOS = 'embargo_alimentos', 'Embargo de Alimentos'
        EMBARGO_CONYUGAL = 'embargo_conyugal', 'Embargo Conyugal'
        
        # === DEDUCCIONES - SINDICATO Y OTROS ===
        SINDICATO = 'sindicato', 'Cuota Sindical'
        DESCUENTO_SALUD_PREPAGADA = 'descuento_salud_prepagada', 'Descuento Salud Prepagada'
        DESCUENTO_PLAN_COMPLEMENTARIO = 'descuento_plan_complementario', 'Descuento Plan Complementario'
        
        # === DEDUCCIONES - OTROS ===
        OTRO_DEVENGADO = 'otro_devengado', 'Otro Devengado'
        OTRO_DESCUENTO = 'otro_descuento', 'Otro Descuento'
        
        # === RETROACTIVOS ===
        RETROACTIVO_SALARIO = 'retroactivo_salario', 'Retroactivo de Salario'
        RETROACTIVO_AUXILIO = 'retroactivo_auxilio', 'Retroactivo de Auxilio'
        RETROACTIVO_OTRO = 'retroactivo_otro', 'Retroactivo Otro'
    
    class CategoriaNovedad(models.TextChoices):
        DEVENGADO = 'devengado', 'Devengado'
        DEDUCCION = 'deduccion', 'Deducción'
        AUSENCIA = 'ausencia', 'Ausencia'
        OTRO = 'otro', 'Otro'
    
    class ClasificacionOperativa(models.TextChoices):
        HORA_EXTRA = 'hora_extra', 'Hora Extra'
        RECARGO = 'recargo', 'Recargo'
        BONIFICACION = 'bonificacion', 'Bonificación'
        AUXILIO = 'auxilio', 'Auxilio'
        COMISION = 'comision', 'Comisión'
        VACACION = 'vacacion', 'Vacación'
        INCAPACIDAD = 'incapacidad', 'Incapacidad'
        LICENCIA = 'licencia', 'Licencia'
        DEDUCCION_LEGAL = 'deduccion_legal', 'Deducción Legal'
        DEDUCCION_VOLUNTARIA = 'deduccion_voluntaria', 'Deducción Voluntaria'
        EMBARGO = 'embargo', 'Embargo'
        LIBRANZA = 'libranza', 'Libranza'
        OTRO = 'otro', 'Otro'
    
    class FrecuenciaNovedad(models.TextChoices):
        UNICA = 'unica', 'Única (un solo pago)'
        PERIODICA = 'periodica', 'Periódica (se repite cada periodo)'
        PERMANENTE = 'permanente', 'Permanente (hasta retiro)'
    
    class EstadoNovedad(models.TextChoices):
        ACTIVA = 'activa', 'Activa'
        APLICADA = 'aplicada', 'Aplicada'
        CANCELADA = 'cancelada', 'Cancelada'
        PENDIENTE = 'pendiente', 'Pendiente'
    
    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='novedades_nomina',
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='novedades',
    )
    periodo = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='novedades',
    )
    
    # ========================================
    # DATOS DE LA NOVEDAD
    # ========================================
    tipo = models.CharField(
        max_length=50,
        choices=TipoNovedad.choices,
    )
    categoria = models.CharField(
        max_length=15,
        choices=CategoriaNovedad.choices,
    )
    clasificacion_operativa = models.CharField(
        max_length=25,
        choices=ClasificacionOperativa.choices,
        blank=True,
        null=True,
    )
    
    # Descripción adicional
    descripcion = models.CharField(max_length=255, blank=True, null=True)
    
    # ========================================
    # VALORES MONETARIOS Y CANTIDADES
    # ========================================
    valor = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # Horas, días, etc.
    porcentaje = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # Para descuentos porcentuales
    
    # ========================================
    # FECHAS Y FRECUENCIA
    # ========================================
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(blank=True, null=True)
    
    frecuencia = models.CharField(
        max_length=15,
        choices=FrecuenciaNovedad.choices,
        default=FrecuenciaNovedad.UNICA,
    )
    numero_cuotas = models.IntegerField(default=1)
    cuota_actual = models.IntegerField(default=0)
    
    # ========================================
    # ESTADO Y CONTROL
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoNovedad.choices,
        default=EstadoNovedad.ACTIVA,
    )
    
    # Para novedades que afectan otros cálculos
    afecta_ibc = models.BooleanField(default=True)
    afecta_provision = models.BooleanField(default=True)
    
    # ========================================
    # DATOS ADICIONALES PARA INCAPACIDADES
    # ========================================
    diagnostico = models.CharField(max_length=255, blank=True, null=True)
    codigo_diagnostico = models.CharField(max_length=20, blank=True, null=True)
    entidad_pago = models.CharField(max_length=100, blank=True, null=True)  # EPS, ARL, etc.

    # ========================================
    # RECOBRO EPS / ARL
    # Novedades por incapacidad/licencia de maternidad/paternidad generan
    # un derecho a recobro: la empresa paga el salario completo y luego
    # recupera esos recursos de la EPS o la ARL.
    # ========================================
    genera_recobro = models.BooleanField(
        default=False,
        help_text="Indica si esta novedad genera recobro a EPS o ARL",
    )
    tipo_entidad_recobro = models.CharField(
        max_length=5,
        choices=[('eps', 'EPS (Salud)'), ('arl', 'ARL (Riesgos Laborales)')],
        blank=True,
        null=True,
        help_text="Entidad a la que se le cobra: EPS o ARL",
    )
    valor_recobro_esperado = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Valor esperado a recuperar de la EPS/ARL",
    )
    recobro_cobrado = models.BooleanField(
        default=False,
        help_text="True cuando se ha recibido el reembolso de la EPS/ARL",
    )

    # ========================================
    # DATOS ADICIONALES PARA EMBARGOS
    # ========================================
    numero_proceso = models.CharField(max_length=50, blank=True, null=True)
    juzgado = models.CharField(max_length=255, blank=True, null=True)
    beneficiario_embargo = models.CharField(max_length=255, blank=True, null=True)
    
    # ========================================
    # DATOS ADICIONALES PARA LIBRANZAS
    # ========================================
    entidad_financiera = models.CharField(max_length=255, blank=True, null=True)
    numero_obligacion = models.CharField(max_length=50, blank=True, null=True)
    
    # ========================================
    # OBSERVACIONES Y AUDITORÍA
    # ========================================
    observaciones = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_novedades'
        verbose_name = 'Novedad'
        verbose_name_plural = 'Novedades'
        indexes = [
            models.Index(fields=['empresa', 'empleado', 'tipo']),
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['periodo']),
            models.Index(fields=['fecha_inicio', 'fecha_fin']),
        ]

    def __str__(self):
        return f"{self.empleado.codigo} - {self.get_tipo_display()} - ${self.valor:,.0f}"


class DeduccionFija(models.Model):
    """
    Deducciones fijas mensuales (aplican automáticamente cada periodo)
    Ej: Aportes a cooperativas, seguros, otros descuentos permanentes
    """
    
    class TipoDeduccion(models.TextChoices):
        COOPERATIVA = 'cooperativa', 'Cooperativa'
        SEGURO = 'seguro', 'Seguro de Vida'
        FONDO_EMPLEADOS = 'fondo_empleados', 'Fondo de Empleados'
        SINDICATO = 'sindicato', 'Cuota Sindical'
        APORTE_VOLUNTARIO_PENSION = 'aporte_vol_pension', 'Aporte Voluntario Pensión'
        APORTE_VOLUNTARIO_AFC = 'aporte_vol_afc', 'Aporte Voluntario AFC'
        MEDICINA_PREPAGADA = 'medicina_prepagada', 'Medicina Prepagada'
        PLAN_COMPLEMENTARIO = 'plan_complementario', 'Plan Complementario de Salud'
        EDUCACION = 'educacion', 'Cuota Educación'
        ALIMENTACION = 'alimentacion', 'Descuento Alimentación'
        OTRO = 'otro', 'Otra Deducción'
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='deducciones_fijas_nomina'
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='deducciones_fijas'
    )
    tipo = models.CharField(
        max_length=30,
        choices=TipoDeduccion.choices,
        default=TipoDeduccion.OTRO
    )
    descripcion = models.CharField(max_length=255)
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    porcentaje = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Si se usa %, el valor se calcula sobre el salario base"
    )
    beneficiario = models.CharField(max_length=255, blank=True, null=True)
    nit_beneficiario = models.CharField(max_length=20, blank=True, null=True)
    numero_cuenta = models.CharField(max_length=50, blank=True, null=True)
    
    # Vigencia
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(null=True, blank=True)
    activa = models.BooleanField(default=True)
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'nomina_deducciones_fijas'
        verbose_name = 'Deducción Fija'
        verbose_name_plural = 'Deducciones Fijas'
        indexes = [
            models.Index(fields=['empresa', 'empleado', 'activa']),
        ]
    
    def __str__(self):
        return f"{self.empleado.codigo} - {self.descripcion} - ${self.valor:,.0f}"


class Prestamo(models.Model):
    """
    Préstamos y libranzas con cuotas de descuento
    """
    
    class TipoPrestamo(models.TextChoices):
        LIBRANZA = 'libranza', 'Libranza Bancaria'
        COOPERATIVA = 'cooperativa', 'Préstamo Cooperativa'
        FONDO_EMPLEADOS = 'fondo_empleados', 'Préstamo Fondo de Empleados'
        EMPRESA = 'empresa', 'Préstamo de la Empresa'
        CALAMIDAD = 'calamidad', 'Préstamo por Calamidad'
        VIVIENDA = 'vivienda', 'Préstamo de Vivienda'
        EDUCACION = 'educacion', 'Préstamo de Educación'
        OTRO = 'otro', 'Otro Préstamo'
    
    class EstadoPrestamo(models.TextChoices):
        ACTIVO = 'activo', 'Activo'
        PAGADO = 'pagado', 'Pagado'
        SUSPENDIDO = 'suspendido', 'Suspendido'
        CANCELADO = 'cancelado', 'Cancelado'
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='prestamos_nomina'
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='prestamos'
    )
    tipo = models.CharField(
        max_length=20,
        choices=TipoPrestamo.choices,
        default=TipoPrestamo.LIBRANZA
    )
    descripcion = models.CharField(max_length=255)
    entidad = models.CharField(max_length=255, blank=True, null=True)
    numero_obligacion = models.CharField(max_length=50, blank=True, null=True)
    
    # Montos
    valor_total = models.DecimalField(max_digits=14, decimal_places=2)
    valor_cuota = models.DecimalField(max_digits=14, decimal_places=2)
    numero_cuotas = models.IntegerField()
    cuotas_pagadas = models.IntegerField(default=0)
    saldo_pendiente = models.DecimalField(max_digits=14, decimal_places=2)
    
    # Fechas
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(null=True, blank=True)
    
    # Estado
    estado = models.CharField(
        max_length=15,
        choices=EstadoPrestamo.choices,
        default=EstadoPrestamo.ACTIVO
    )
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'nomina_prestamos'
        verbose_name = 'Préstamo'
        verbose_name_plural = 'Préstamos'
        indexes = [
            models.Index(fields=['empresa', 'empleado', 'estado']),
        ]
    
    def __str__(self):
        return f"{self.empleado.codigo} - {self.descripcion} - Cuota ${self.valor_cuota:,.0f}"


class Embargo(models.Model):
    """
    Embargos judiciales y descuentos por orden judicial
    """
    
    class TipoEmbargo(models.TextChoices):
        ALIMENTOS = 'alimentos', 'Embargo por Alimentos'
        COOPERATIVA = 'cooperativa', 'Embargo Cooperativa'
        FISCAL = 'fiscal', 'Embargo Fiscal'
        CIVIL = 'civil', 'Embargo Civil'
        LABORAL = 'laboral', 'Embargo Laboral'
        OTRO = 'otro', 'Otro Embargo'
    
    class EstadoEmbargo(models.TextChoices):
        ACTIVO = 'activo', 'Activo'
        SUSPENDIDO = 'suspendido', 'Suspendido'
        FINALIZADO = 'finalizado', 'Finalizado'
        CANCELADO = 'cancelado', 'Cancelado'
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='embargos_nomina'
    )
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='embargos'
    )
    tipo = models.CharField(
        max_length=15,
        choices=TipoEmbargo.choices,
        default=TipoEmbargo.ALIMENTOS
    )
    
    # Datos del proceso
    numero_proceso = models.CharField(max_length=50)
    juzgado = models.CharField(max_length=255)
    beneficiario = models.CharField(max_length=255)
    cedula_beneficiario = models.CharField(max_length=20, blank=True, null=True)
    
    # Montos
    valor_total = models.DecimalField(
        max_digits=14, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Valor total a embargar (si aplica)"
    )
    valor_cuota = models.DecimalField(
        max_digits=14, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Valor fijo de cuota (si aplica)"
    )
    porcentaje = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        null=True, 
        blank=True,
        help_text="Porcentaje a embargar sobre el salario"
    )
    saldo_descontado = models.DecimalField(
        max_digits=14, 
        decimal_places=2, 
        default=0,
        help_text="Total acumulado descontado"
    )
    
    # Cuenta para consignar
    entidad_bancaria = models.CharField(max_length=255, blank=True, null=True)
    tipo_cuenta = models.CharField(max_length=20, blank=True, null=True)
    numero_cuenta = models.CharField(max_length=50, blank=True, null=True)
    
    # Fechas
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField(null=True, blank=True)
    
    # Estado
    estado = models.CharField(
        max_length=15,
        choices=EstadoEmbargo.choices,
        default=EstadoEmbargo.ACTIVO
    )
    
    # Auditoría
    observaciones = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'nomina_embargos'
        verbose_name = 'Embargo'
        verbose_name_plural = 'Embargos'
        indexes = [
            models.Index(fields=['empresa', 'empleado', 'estado']),
        ]
    
    def __str__(self):
        return f"{self.empleado.codigo} - {self.get_tipo_display()} - Proceso {self.numero_proceso}"
