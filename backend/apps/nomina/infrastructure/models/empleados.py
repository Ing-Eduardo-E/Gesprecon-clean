"""
Modelos de Empleados - Nómina
Réplica de: empleados, historicoSalarios, historicoCargos, 
            historicoCentrosCostos, empleadosDocumentos
CRÍTICO: Empleado se vincula a Beneficiario (tipo='EMPLEADO')
"""
from apps.beneficiarios.models import Beneficiario
from apps.comun.models import Empresa
from django.db import models


class Empleado(models.Model):
    """
    Información laboral del empleado.
    CRÍTICO: Vinculado a Beneficiario donde tipo_beneficiario='EMPLEADO'
    Los datos personales vienen de Beneficiario, aquí solo datos laborales.
    """
    
    class TipoContrato(models.TextChoices):
        TERMINO_INDEFINIDO = 'termino_indefinido', 'Término Indefinido'
        TERMINO_FIJO = 'termino_fijo', 'Término Fijo'
        OBRA_LABOR = 'obra_labor', 'Obra o Labor'
        PRESTACION_SERVICIOS = 'prestacion_servicios', 'Prestación de Servicios'
        APRENDIZAJE = 'aprendizaje', 'Aprendizaje'
        NOMBRAMIENTO = 'nombramiento', 'Nombramiento Oficial'
        PROVISIONAL = 'provisional', 'Provisional'
        CARRERA_ADMINISTRATIVA = 'carrera_administrativa', 'Carrera Administrativa'
        LIBRE_NOMBRAMIENTO = 'libre_nombramiento', 'Libre Nombramiento y Remoción'
        PASANTE = 'pasante', 'Pasante/Practicante'

    class TipoCotizantePILA(models.TextChoices):
        DEPENDIENTE = '01', '01 - Dependiente'
        SERVICIO_DOMESTICO = '02', '02 - Servicio Doméstico'
        INDEPENDIENTE = '03', '03 - Independiente'
        APRENDIZ_ETAPA_LECTIVA = '12', '12 - Aprendiz Etapa Lectiva'
        APRENDIZ_ETAPA_PRODUCTIVA = '19', '19 - Aprendiz Etapa Productiva'
        ESTUDIANTE = '23', '23 - Estudiante (Práctica/Pasantía)'
    
    class TipoSalario(models.TextChoices):
        ORDINARIO = 'ordinario', 'Ordinario'
        INTEGRAL = 'integral', 'Integral'
        VARIABLE = 'variable', 'Variable'
    
    class EstadoEmpleado(models.TextChoices):
        ACTIVO = 'activo', 'Activo'
        INACTIVO = 'inactivo', 'Inactivo'
        LICENCIA = 'licencia', 'En Licencia'
        INCAPACITADO = 'incapacitado', 'Incapacitado'
        VACACIONES = 'vacaciones', 'En Vacaciones'
        SUSPENDIDO = 'suspendido', 'Suspendido'
        RETIRADO = 'retirado', 'Retirado'
    
    class ClaseRiesgoARL(models.TextChoices):
        I = 'I', 'Clase I (0.522%)'
        II = 'II', 'Clase II (1.044%)'
        III = 'III', 'Clase III (2.436%)'
        IV = 'IV', 'Clase IV (4.350%)'
        V = 'V', 'Clase V (6.960%)'
    
    # ========================================
    # VINCULACIÓN PRINCIPAL
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='empleados_nomina',
    )
    
    # Vinculación con Beneficiario (datos personales vienen de aquí)
    # Acepta EMPLEADO y APRENDIZ (pasantes/practicantes para PILA tipo K)
    beneficiario = models.OneToOneField(
        Beneficiario,
        on_delete=models.CASCADE,
        related_name='empleado_nomina',
        limit_choices_to={'tipo_beneficiario__in': ['EMPLEADO', 'APRENDIZ']},
    )
    
    # Código único de empleado dentro de la empresa
    codigo = models.CharField(max_length=20, db_index=True)
    
    # ========================================
    # DATOS LABORALES
    # ========================================

    class TipoAsignacionCC(models.TextChoices):
        DIRECTA     = 'DIRECTA',     'Directo a un servicio (operativo)'
        PRORRATEADA = 'PRORRATEADA', 'Prorrateo entre servicios (administrativo)'

    cargo = models.CharField(max_length=255)

    # Centro de costos — solo relevante para empresas EICE
    # Conectado al módulo centros_costos mediante ForeignKey
    tipo_asignacion_cc = models.CharField(
        max_length=12,
        choices=TipoAsignacionCC.choices,
        null=True,
        blank=True,
        verbose_name='Tipo de Asignación CC',
        help_text='Solo para EICE. DIRECTA: el costo va 100% a un servicio. '
                  'PRORRATEADA: el costo se distribuye según la tabla de distribución de la empresa.',
    )
    centro_costo = models.ForeignKey(
        'centros_costos.CentroCostoModel',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name='Centro de Costos',
        related_name='empleados_centros',
        limit_choices_to={'activo': True},
        help_text='Obligatorio cuando tipo_asignacion_cc = DIRECTA en empresa EICE.',
    )
    area = models.CharField(max_length=100, blank=True, null=True)
    
    tipo_contrato = models.CharField(
        max_length=25,
        choices=TipoContrato.choices,
    )
    tipo_salario = models.CharField(
        max_length=15,
        choices=TipoSalario.choices,
        default=TipoSalario.ORDINARIO,
    )
    
    fecha_ingreso = models.DateField()
    fecha_retiro = models.DateField(blank=True, null=True)
    
    # ========================================
    # DATOS SALARIALES
    # ========================================
    salario_base = models.DecimalField(max_digits=15, decimal_places=2)
    subsidio_transporte = models.BooleanField(
        default=False,
        verbose_name='Auxilio de Transporte',
        help_text='True si el empleado tiene derecho al auxilio de transporte '
                  '(salario ≤ 2 SMLMV y se desplaza al lugar de trabajo). '
                  'False si vive en el lugar de trabajo, la empresa le provee transporte, '
                  'o está en modalidad teletrabajo.',
    )
    subsidio_alimentacion = models.BooleanField(
        default=False,
        verbose_name='Subsidio de Alimentación',
        help_text='True si la entidad reconoce subsidio de alimentación a este empleado. '
                  'Beneficio opcional definido internamente por cada entidad. No es salario.',
    )
    auxilio_conectividad = models.BooleanField(
        default=False,
        verbose_name='Auxilio de Conectividad Digital',
        help_text='True si el empleado está en modalidad teletrabajo o trabajo en casa. '
                  'Recibe auxilio de conectividad digital en lugar del auxilio de transporte '
                  '(Decreto 2231/2022). Valor igual al auxilio de transporte.',
    )

    # ========================================
    # AFILIACIONES (FK a catálogos)
    # ========================================
    eps = models.ForeignKey(
        'nomina.EPS',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empleados',
    )
    fondo_pension = models.ForeignKey(
        'nomina.FondoPension',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empleados',
    )
    fondo_cesantias = models.ForeignKey(
        'nomina.FondoCesantias',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empleados',
    )
    caja_compensacion = models.ForeignKey(
        'nomina.CajaCompensacion',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empleados',
    )
    arl = models.ForeignKey(
        'nomina.ARL',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empleados',
    )

    # Clase de riesgo (determina el porcentaje de cotización ARL)
    clase_riesgo_arl = models.CharField(
        max_length=5,
        choices=ClaseRiesgoARL.choices,
        blank=True,
        null=True,
    )

    # Tipo de cotizante PILA (Resolución 2388/2016)
    tipo_cotizante_pila = models.CharField(
        max_length=2,
        choices=TipoCotizantePILA.choices,
        default=TipoCotizantePILA.DEPENDIENTE,
        verbose_name='Tipo Cotizante PILA',
        help_text='Código PILA del tipo de cotizante. '
                  '01=Dependiente, 23=Estudiante (pasante), 12=Aprendiz lectiva, etc.',
    )
    
    # ========================================
    # DATOS BANCARIOS (pago de nómina)
    # ========================================
    banco = models.ForeignKey(
        'nomina.Banco',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='empleados',
    )
    tipo_cuenta = models.CharField(max_length=20, blank=True, null=True)
    numero_cuenta = models.CharField(max_length=50, blank=True, null=True)
    
    # ========================================
    # ESTADO Y OTROS
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoEmpleado.choices,
        default=EstadoEmpleado.ACTIVO,
    )
    
    # Controles específicos
    es_salario_integral = models.BooleanField(default=False)
    alto_riesgo_pension = models.BooleanField(default=False)
    tiene_horas_extras = models.BooleanField(default=True)
    
    # Notas
    notas = models.TextField(blank=True, null=True)
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_empleados'
        verbose_name = 'Empleado'
        verbose_name_plural = 'Empleados'
        unique_together = [['empresa', 'codigo']]
        indexes = [
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['empresa', 'fecha_ingreso']),
        ]

    def clean(self):
        """Valida campos EICE: si la empresa es EICE y asignacion es DIRECTA, centro_costo es obligatorio."""
        if self.empresa_id and self.empresa.es_eice:
            if self.tipo_asignacion_cc == self.TipoAsignacionCC.DIRECTA and not self.centro_costo:
                from django.core.exceptions import ValidationError
                raise ValidationError({'centro_costo': 'Obligatorio para empleados con asignación directa en empresa EICE.'})

    def __str__(self):
        return f"{self.codigo} - {self.beneficiario.nombre_completo}"

    @property
    def nombre_completo(self):
        """Obtiene el nombre completo desde Beneficiario"""
        return self.beneficiario.nombre_completo
    
    @property
    def numero_identificacion(self):
        """Obtiene el número de identificación desde Beneficiario"""
        return self.beneficiario.numero_identificacion
    
    @property
    def tipo_identificacion(self):
        """Obtiene el tipo de identificación desde Beneficiario"""
        return self.beneficiario.tipo_identificacion


class HistoricoSalario(models.Model):
    """
    Historial de cambios salariales de cada empleado
    """
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.CASCADE,
        related_name='historial_salarios',
    )
    salario_anterior = models.DecimalField(max_digits=15, decimal_places=2)
    salario_nuevo = models.DecimalField(max_digits=15, decimal_places=2)
    fecha_cambio = models.DateField()
    motivo = models.CharField(max_length=255, blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nomina_historico_salarios'
        verbose_name = 'Histórico de Salario'
        verbose_name_plural = 'Histórico de Salarios'
        ordering = ['-fecha_cambio']

    def __str__(self):
        return f"{self.empleado.codigo} - {self.fecha_cambio}"


class HistoricoCargo(models.Model):
    """
    Historial de cambios de cargo de cada empleado
    """
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.CASCADE,
        related_name='historial_cargos',
    )
    cargo_anterior = models.CharField(max_length=255)
    cargo_nuevo = models.CharField(max_length=255)
    fecha_cambio = models.DateField()
    motivo = models.CharField(max_length=255, blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nomina_historico_cargos'
        verbose_name = 'Histórico de Cargo'
        verbose_name_plural = 'Histórico de Cargos'
        ordering = ['-fecha_cambio']

    def __str__(self):
        return f"{self.empleado.codigo} - {self.cargo_nuevo}"


class HistoricoCentroCostos(models.Model):
    """
    Historial de cambios de centro de costos de cada empleado
    """
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.CASCADE,
        related_name='historial_centros_costos',
    )
    centro_costos_anterior = models.CharField(max_length=100)
    centro_costos_nuevo = models.CharField(max_length=100)
    fecha_cambio = models.DateField()
    motivo = models.CharField(max_length=255, blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nomina_historico_centros_costos'
        verbose_name = 'Histórico de Centro de Costos'
        verbose_name_plural = 'Histórico de Centros de Costos'
        ordering = ['-fecha_cambio']

    def __str__(self):
        return f"{self.empleado.codigo} - {self.centro_costos_nuevo}"


class EmpleadoDocumento(models.Model):
    """
    Documentos asociados a cada empleado (contratos, anexos, etc.)
    """
    
    class TipoDocumento(models.TextChoices):
        CONTRATO = 'contrato', 'Contrato'
        OTROSI = 'otrosi', 'Otrosí'
        CERTIFICADO = 'certificado', 'Certificado'
        SOPORTE_AFILIACION = 'soporte_afiliacion', 'Soporte de Afiliación'
        EXAMEN_MEDICO = 'examen_medico', 'Examen Médico'
        ANTECEDENTES = 'antecedentes', 'Antecedentes'
        OTRO = 'otro', 'Otro'
    
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.CASCADE,
        related_name='documentos',
    )
    tipo = models.CharField(
        max_length=20,
        choices=TipoDocumento.choices,
    )
    nombre = models.CharField(max_length=255)
    descripcion = models.TextField(blank=True, null=True)
    url = models.TextField()
    file_key = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'nomina_empleados_documentos'
        verbose_name = 'Documento de Empleado'
        verbose_name_plural = 'Documentos de Empleados'

    def __str__(self):
        return f"{self.empleado.codigo} - {self.tipo} - {self.nombre}"
