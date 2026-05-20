"""
Modelos de Configuración - Nómina
Réplica de: companyConfig, parametrosAnuales
Adaptado: CompanyConfig vinculado a Empresa de Gesprecon
"""
from apps.comun.models import Empresa
from django.db import models


class CompanyConfig(models.Model):
    """
    Configuración de empresa para nómina
    VINCULADO A: apps.comun.models.Empresa
    """
    
    class TipoPersona(models.TextChoices):
        JURIDICA = 'juridica', 'Jurídica'
        NATURAL = 'natural', 'Natural'
    
    class ClaseRiesgoARL(models.TextChoices):
        I = 'I', 'Clase I (0.522%)'
        II = 'II', 'Clase II (1.044%)'
        III = 'III', 'Clase III (2.436%)'
        IV = 'IV', 'Clase IV (4.350%)'
        V = 'V', 'Clase V (6.960%)'
    
    class PeriodicidadPago(models.TextChoices):
        QUINCENAL = 'quincenal', 'Quincenal'
        MENSUAL = 'mensual', 'Mensual'
    
    class MetodoPago(models.TextChoices):
        TRANSFERENCIA = 'transferencia', 'Transferencia'
        EFECTIVO = 'efectivo', 'Efectivo'
        CHEQUE = 'cheque', 'Cheque'
    
    # Vinculación con la empresa del sistema
    empresa = models.OneToOneField(
        Empresa,
        on_delete=models.CASCADE,
        related_name='config_nomina',
        primary_key=True,
    )
    
    # Datos de la empresa (pueden diferir de Empresa base)
    razon_social = models.CharField(max_length=255)
    nit = models.CharField(max_length=20, unique=True)
    digito_verificacion = models.CharField(max_length=1)
    tipo_persona = models.CharField(
        max_length=10,
        choices=TipoPersona.choices,
        default=TipoPersona.JURIDICA,
    )
    
    # Ubicación
    direccion = models.TextField(blank=True, null=True)
    municipio = models.CharField(max_length=100, blank=True, null=True)
    departamento = models.CharField(max_length=100, blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    email = models.CharField(max_length=320, blank=True, null=True)
    
    # Representante legal
    representante_legal = models.CharField(max_length=255, blank=True, null=True)
    representante_legal_documento = models.CharField(max_length=20, blank=True, null=True)
    
    # Configuración de nómina
    clase_riesgo_arl = models.CharField(
        max_length=5,
        choices=ClaseRiesgoARL.choices,
    )
    arl = models.ForeignKey(
        'nomina.ARL',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empresas_config',
    )
    periodicidad_pago = models.CharField(
        max_length=15,
        choices=PeriodicidadPago.choices,
    )
    metodo_pago = models.CharField(
        max_length=15,
        choices=MetodoPago.choices,
        default=MetodoPago.TRANSFERENCIA,
    )
    fecha_inicio_calculo = models.DateField(blank=True, null=True)
    
    # Nómina electrónica
    nomina_electronica_activa = models.BooleanField(default=False)
    
    # Logo
    logo_url = models.TextField(blank=True, null=True)
    logo_file_key = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_company_config'
        verbose_name = 'Configuración de Empresa'
        verbose_name_plural = 'Configuraciones de Empresa'

    def __str__(self):
        return f"{self.razon_social} ({self.nit})"


class ParametrosAnuales(models.Model):
    """
    Parámetros de nómina por año (SMLMV, auxilio transporte, UVT, etc.)
    VINCULADO A: Vigencia de la empresa
    """
    
    class EstadoVigencia(models.TextChoices):
        ABIERTA = 'ABIERTA', 'Abierta'
        CERRADA = 'CERRADA', 'Cerrada'
    
    anio = models.IntegerField(unique=True, db_index=True)
    
    # Valores salariales base
    smlmv = models.DecimalField(max_digits=15, decimal_places=2)
    auxilio_transporte = models.DecimalField(max_digits=15, decimal_places=2)
    subsidio_alimentacion = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='Subsidio de Alimentación',
        help_text='Valor del subsidio de alimentación si la entidad lo reconoce a sus empleados. '
                  'Beneficio opcional definido por cada entidad. No es salario ni base de IBC.',
    )
    auxilio_conectividad_digital = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='Auxilio de Conectividad Digital',
        help_text='Valor del auxilio de conectividad digital para empleados en teletrabajo/trabajo en casa. '
                  'Reemplaza el auxilio de transporte (Decreto 2231/2022). '
                  'Por defecto igual al auxilio de transporte.',
    )

    # Topes y Unidades
    uvt = models.DecimalField(max_digits=15, decimal_places=2)
    tope_auxilio_transporte = models.DecimalField(max_digits=15, decimal_places=2)  # 2 SMLV
    tope_maximo_ibc = models.DecimalField(max_digits=15, decimal_places=2)  # 25 SMLV
    tope_minimo_ibc = models.DecimalField(max_digits=15, decimal_places=2)  # 1 SMLV

    # Umbral para bonificación por servicios prestados (Decreto 473/2022)
    # Si (asig_básica + gastos_rep) <= umbral → 50%; si > umbral → 35%
    # Cada año se actualiza con el decreto de salarios territoriales
    umbral_bonificacion_servicios = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='Umbral Bonificación Servicios',
        help_text=(
            'Umbral para determinar el porcentaje de bonificación por servicios prestados '
            '(Decreto 473/2022). Si (asig. básica + gastos rep.) ≤ umbral aplica 50%; '
            'si > umbral aplica 35%. Actualizar anualmente con el decreto de salarios '
            'territoriales (ej: Decreto 620/2025 = $2.774.076 para 2025).'
        ),
    )

    # ──────────────────────────────────────────────────────────────────────────
    # TASAS DE SEGURIDAD SOCIAL Y PARAFISCALES
    # Configurables por año para no depender de valores hardcodeados en el código.
    # Los defaults corresponden a la normatividad vigente del SECTOR PÚBLICO.
    # ──────────────────────────────────────────────────────────────────────────

    # Aportes empleado
    tasa_salud_empleado = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.04000',
        verbose_name='Tasa Salud Empleado',
        help_text='Aporte de salud del empleado. Legal: 4% (Art. 204 Ley 100/1993).',
    )
    tasa_pension_empleado = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.04000',
        verbose_name='Tasa Pensión Empleado',
        help_text='Aporte de pensión del empleado. Legal: 4% (Art. 20 Ley 100/1993).',
    )

    # Aportes empleador
    tasa_salud_empleador = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.08500',
        verbose_name='Tasa Salud Empleador',
        help_text='Aporte patronal de salud. Legal: 8.5% (Art. 204 Ley 100/1993).',
    )
    tasa_pension_empleador = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.12000',
        verbose_name='Tasa Pensión Empleador',
        help_text='Aporte patronal de pensión. Legal: 12% (Art. 20 Ley 100/1993).',
    )

    # Parafiscales
    tasa_caja_compensacion = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.04000',
        verbose_name='Tasa Caja de Compensación',
        help_text='Aporte a Caja de Compensación Familiar. Legal: 4% (Ley 21/1982).',
    )
    tasa_icbf = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.03000',
        verbose_name='Tasa ICBF',
        help_text='Aporte al ICBF. Legal: 3% (Ley 89/1988). Sector público NO está exonerado.',
    )
    tasa_sena = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.00500',
        verbose_name='Tasa SENA',
        help_text=(
            'Aporte al SENA. Sector público: 0.5% (tarifa especial). '
            'Sector privado: 2%. Sector público NO está exonerado por Ley 1607/2012.'
        ),
    )

    # Aportes especiales sector público
    tasa_esap = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.00500',
        verbose_name='Tasa ESAP',
        help_text='Aporte a la ESAP (Escuela Superior de Administración Pública). '
                  'Legal: 0.5%. Solo aplica al sector público.',
    )
    tasa_ministerio_educacion = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.01000',
        verbose_name='Tasa Ministerio de Educación',
        help_text='Aporte al Ministerio de Educación para educación superior. '
                  'Legal: 1%. Solo aplica al sector público.',
    )

    # Prestaciones
    tasa_intereses_cesantias = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.12000',
        verbose_name='Tasa Intereses Cesantías',
        help_text='Intereses sobre cesantías. Legal: 12% anual (Art. 99 Ley 50/1990).',
    )
    porcentaje_bonificacion_bajo = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.50000',
        verbose_name='% Bonificación Servicios (salario bajo)',
        help_text=(
            'Porcentaje de bonificación por servicios prestados cuando '
            '(asig. básica + gastos rep.) ≤ umbral. Legal: 50% (Decreto 473/2022).'
        ),
    )
    porcentaje_bonificacion_alto = models.DecimalField(
        max_digits=8, decimal_places=5, default='0.35000',
        verbose_name='% Bonificación Servicios (salario alto)',
        help_text=(
            'Porcentaje de bonificación por servicios prestados cuando '
            '(asig. básica + gastos rep.) > umbral. Legal: 35% (Decreto 473/2022).'
        ),
    )

    # Control de vigencia
    estado = models.CharField(
        max_length=10,
        choices=EstadoVigencia.choices,
        default=EstadoVigencia.ABIERTA,
    )
    descripcion = models.CharField(max_length=255, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_parametros_anuales'
        verbose_name = 'Parámetros Anuales'
        verbose_name_plural = 'Parámetros Anuales'
        ordering = ['-anio']

    def __str__(self):
        return f"Parámetros {self.anio} - SMLMV: ${self.smlmv:,.0f}"


# ============================================
# Tabla de Retención en la Fuente
# ============================================

class TablaRetencion(models.Model):
    """Tabla de retención en la fuente por año"""

    class TipoProcedimiento(models.TextChoices):
        PROCEDIMIENTO_1 = '1', 'Procedimiento 1'
        PROCEDIMIENTO_2 = '2', 'Procedimiento 2'

    anio = models.IntegerField(db_index=True)
    tipo_procedimiento = models.CharField(
        max_length=1,
        choices=TipoProcedimiento.choices,
        default=TipoProcedimiento.PROCEDIMIENTO_1,
    )
    descripcion = models.CharField(max_length=255, blank=True, null=True)
    vigente = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_tabla_retencion'
        verbose_name = 'Tabla de Retención'
        verbose_name_plural = 'Tablas de Retención'
        unique_together = [['anio', 'tipo_procedimiento']]

    def __str__(self):
        return f"Retención {self.anio} - Proc. {self.tipo_procedimiento}"


class RangoRetencion(models.Model):
    """Rangos de retención en la fuente"""
    tabla = models.ForeignKey(
        TablaRetencion,
        on_delete=models.CASCADE,
        related_name='rangos',
    )
    uvt_desde = models.DecimalField(max_digits=10, decimal_places=2)
    uvt_hasta = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    tarifa_marginal = models.DecimalField(max_digits=8, decimal_places=4)
    uvt_adicional = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    class Meta:
        db_table = 'nomina_rango_retencion'
        verbose_name = 'Rango de Retención'
        verbose_name_plural = 'Rangos de Retención'
        ordering = ['uvt_desde']

    def __str__(self):
        return f"Rango {self.uvt_desde} - {self.uvt_hasta} UVT ({self.tarifa_marginal}%)"


# ============================================
# Configuración Contable
# ============================================

class ConfiguracionContable(models.Model):
    """Configuración de cuentas contables para integración con módulo contable"""
    empresa = models.OneToOneField(
        Empresa,
        on_delete=models.CASCADE,
        related_name='config_contable_nomina',
    )
    # Devengados
    cuenta_salarios = models.CharField(max_length=20, blank=True, null=True)
    cuenta_auxilio_transporte = models.CharField(max_length=20, blank=True, null=True)
    cuenta_horas_extras = models.CharField(max_length=20, blank=True, null=True)
    cuenta_comisiones = models.CharField(max_length=20, blank=True, null=True)
    cuenta_bonificaciones = models.CharField(max_length=20, blank=True, null=True)
    cuenta_vacaciones = models.CharField(max_length=20, blank=True, null=True)
    cuenta_primas = models.CharField(max_length=20, blank=True, null=True)
    cuenta_cesantias = models.CharField(max_length=20, blank=True, null=True)
    cuenta_intereses_cesantias = models.CharField(max_length=20, blank=True, null=True)
    # Aportes patronales
    cuenta_salud_empleador = models.CharField(max_length=20, blank=True, null=True)
    cuenta_pension_empleador = models.CharField(max_length=20, blank=True, null=True)
    cuenta_arl = models.CharField(max_length=20, blank=True, null=True)
    cuenta_sena = models.CharField(max_length=20, blank=True, null=True)
    cuenta_icbf = models.CharField(max_length=20, blank=True, null=True)
    cuenta_caja = models.CharField(max_length=20, blank=True, null=True)
    # Provisiones
    cuenta_provision_cesantias = models.CharField(max_length=20, blank=True, null=True)
    cuenta_provision_intereses = models.CharField(max_length=20, blank=True, null=True)
    cuenta_provision_prima = models.CharField(max_length=20, blank=True, null=True)
    cuenta_provision_vacaciones = models.CharField(max_length=20, blank=True, null=True)
    # Deducciones empleado
    cuenta_retencion_fuente = models.CharField(max_length=20, blank=True, null=True)
    cuenta_salud_empleado = models.CharField(max_length=20, blank=True, null=True)
    cuenta_pension_empleado = models.CharField(max_length=20, blank=True, null=True)
    cuenta_fsp = models.CharField(max_length=20, blank=True, null=True)
    cuenta_embargos = models.CharField(max_length=20, blank=True, null=True)
    cuenta_prestamos = models.CharField(max_length=20, blank=True, null=True)
    cuenta_otras_deducciones = models.CharField(max_length=20, blank=True, null=True)
    # Pago
    cuenta_nomina_por_pagar = models.CharField(max_length=20, blank=True, null=True)
    cuenta_banco_nomina = models.CharField(max_length=20, blank=True, null=True)
    activa = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_configuracion_contable'
        verbose_name = 'Configuración Contable'
        verbose_name_plural = 'Configuraciones Contables'

    def __str__(self):
        return f"Config. Contable - {self.empresa}"


# ============================================
# Auditoría de Cálculos
# ============================================

class AuditoriaCalculo(models.Model):
    """Registro de auditoría de cálculos de nómina"""
    periodo = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.CASCADE,
        related_name='auditoria_calculos',
    )
    nomina_empleado = models.ForeignKey(
        'nomina.NominaEmpleado',
        on_delete=models.CASCADE,
        related_name='auditoria_calculos',
        null=True, blank=True,
    )
    concepto_codigo = models.CharField(max_length=30)
    concepto_nombre = models.CharField(max_length=100)
    tipo_operacion = models.CharField(max_length=50)
    base_calculo = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    porcentaje = models.DecimalField(max_digits=8, decimal_places=4, default=0)
    factor = models.DecimalField(max_digits=8, decimal_places=4, default=1)
    dias = models.IntegerField(default=0)
    horas = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    valor_calculado = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    formula_aplicada = models.TextField(blank=True, null=True)
    parametros_usados = models.JSONField(default=dict, blank=True)
    observaciones = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nomina_auditoria_calculo'
        verbose_name = 'Auditoría de Cálculo'
        verbose_name_plural = 'Auditorías de Cálculos'
        ordering = ['-created_at']

    def __str__(self):
        return f"Audit: {self.concepto_codigo} - {self.valor_calculado}"


# Alias para compatibilidad con nombres anteriores
ConfiguracionNomina = CompanyConfig
ConfiguracionEmpresa = CompanyConfig