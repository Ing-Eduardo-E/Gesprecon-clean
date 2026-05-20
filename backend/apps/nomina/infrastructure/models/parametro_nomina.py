"""
Modelo ParametroNomina - Parámetros Generales de Nómina por Empresa y Vigencia
Fuente única de verdad para valores legales de nómina. Los valores deben ser
ingresados por el Administrador General de cada empresa al iniciar la vigencia.
No existen valores pre-cargados: cada entidad es responsable de registrar
los parámetros conforme a la normatividad colombiana vigente.
"""
from decimal import Decimal

from apps.comun.models import Empresa, VigenciaFiscal
from django.db import models
from django.db.models import Q


class ParametroNomina(models.Model):
    """
    Parámetros Generales de Nómina — Configuración por Empresa y Vigencia

    Almacena todos los valores legales requeridos para el cálculo de nómina:
    - Salario Mínimo Mensual Vigente (SMLMV)
    - Auxilio de Transporte (Decreto 1562 de 2005)
    - Subsidio de Alimentación (opcional, definido por entidad)
    - Auxilio de Conectividad Digital (Decreto 2231 de 2022)
    - UVT (Unidad de Valor Tributario — Resolución DIAN anual)
    - Umbral Bonificación por Servicios (Decreto 473/2022)
    - Tasas de Seguridad Social empleado/empleador
    - Parafiscales (Caja, ICBF, SENA, ESAP, MEN)
    - Tasa de Intereses sobre Cesantías
    - Porcentajes de Bonificación por Servicios

    Características:
    - Un registro por empresa-vigencia (unique_together)
    - Debe ser creado explícitamente por el Administrador General
    - NO se crean registros automáticamente en migraciones ni seeds
    - Si no existe para la vigencia activa, las operaciones de nómina fallan con error claro

    Normativa:
    - SMLMV: Decreto anual del Ministerio de Trabajo
    - Auxilio Transporte: Decreto anual
    - UVT: Resolución DIAN anual
    - Seguridad Social: Ley 100/1993, arts. 204 y 20
    - Parafiscales: Ley 21/1982, Ley 89/1988 (sector público no está exonerado)
    - ESAP/MEN: Aportes especiales sector público
    - Intereses Cesantías: 12% anual — Art. 99 Ley 50/1990 (valor fijo de ley)
    - Bonificación Servicios: Decreto 473/2022 + decreto territorial anual
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='parametros_nomina',
        verbose_name='Empresa',
        help_text='Empresa propietaria de los parámetros',
    )
    vigencia = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.CASCADE,
        related_name='parametros_nomina',
        verbose_name='Vigencia Fiscal',
        help_text='Vigencia fiscal asociada',
    )
    anio = models.IntegerField(
        verbose_name='Año',
        help_text='Año fiscal de los parámetros',
    )

    # ========================================
    # VALORES MONETARIOS OBLIGATORIOS
    # ========================================
    salario_minimo_mensual = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        verbose_name='Salario Mínimo Mensual (SMLMV)',
        help_text=(
            'Salario Mínimo Mensual Vigente según Decreto del año. '
            'Base para cálculo de prestaciones, auxilios y topes de seguridad social.'
        ),
    )
    auxilio_transporte_valor = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        verbose_name='Auxilio de Transporte Mensual',
        help_text=(
            'Valor mensual del auxilio de transporte (Decreto 1562/2005). '
            'Aplicable a empleados que ganan ≤ 2 SMLMV.'
        ),
    )

    # ========================================
    # VALORES MONETARIOS OPCIONALES
    # ========================================
    subsidio_alimentacion_valor = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='Subsidio de Alimentación Mensual',
        help_text=(
            'Valor mensual del subsidio de alimentación (opcional). '
            'Beneficio definido internamente por cada entidad pública. '
            'No es salario ni base de IBC.'
        ),
    )
    auxilio_conectividad_valor = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='Auxilio de Conectividad Digital',
        help_text=(
            'Valor mensual del auxilio de conectividad digital (Decreto 2231/2022). '
            'Para empleados en modalidad teletrabajo o trabajo en casa. '
            'Reemplaza el auxilio de transporte.'
        ),
    )

    # ========================================
    # UVT Y UMBRAL
    # ========================================
    uvt = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='UVT (Unidad de Valor Tributario)',
        help_text=(
            'Unidad de Valor Tributario según Resolución DIAN del año. '
            'Usada para cálculo de retención en la fuente y otros límites fiscales.'
        ),
    )
    umbral_bonificacion_servicios = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='Umbral Bonificación por Servicios',
        help_text=(
            'Umbral para determinar el porcentaje de bonificación por servicios prestados '
            '(Decreto 473/2022). Si (asig. básica + gastos rep.) ≤ umbral aplica 50%; '
            'si > umbral aplica 35%. Actualizar anualmente con el decreto de salarios '
            'territoriales.'
        ),
    )

    # ========================================
    # TASAS SEGURIDAD SOCIAL — EMPLEADO
    # ========================================
    tasa_salud_empleado = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.04000'),
        verbose_name='Tasa Salud Empleado',
        help_text='Aporte de salud del empleado. Legal: 4% (Art. 204 Ley 100/1993).',
    )
    tasa_pension_empleado = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.04000'),
        verbose_name='Tasa Pensión Empleado',
        help_text='Aporte de pensión del empleado. Legal: 4% (Art. 20 Ley 100/1993).',
    )

    # ========================================
    # TASAS SEGURIDAD SOCIAL — EMPLEADOR
    # ========================================
    tasa_salud_empleador = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.08500'),
        verbose_name='Tasa Salud Empleador',
        help_text='Aporte patronal de salud. Legal: 8.5% (Art. 204 Ley 100/1993).',
    )
    tasa_pension_empleador = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.12000'),
        verbose_name='Tasa Pensión Empleador',
        help_text='Aporte patronal de pensión. Legal: 12% (Art. 20 Ley 100/1993).',
    )

    # ========================================
    # PARAFISCALES
    # ========================================
    tasa_caja_compensacion = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.04000'),
        verbose_name='Tasa Caja de Compensación',
        help_text='Aporte a Caja de Compensación Familiar. Legal: 4% (Ley 21/1982).',
    )
    tasa_icbf = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.03000'),
        verbose_name='Tasa ICBF',
        help_text='Aporte al ICBF. Legal: 3% (Ley 89/1988). Sector público NO exonerado.',
    )
    tasa_sena = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.00500'),
        verbose_name='Tasa SENA',
        help_text=(
            'Aporte al SENA. Sector público: 0.5% (tarifa especial). '
            'Sector público NO está exonerado por Ley 1607/2012.'
        ),
    )

    # ========================================
    # APORTES ESPECIALES SECTOR PÚBLICO
    # ========================================
    tasa_esap = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.00500'),
        verbose_name='Tasa ESAP',
        help_text=(
            'Aporte a la ESAP (Escuela Superior de Administración Pública). '
            'Legal: 0.5%. Solo aplica al sector público.'
        ),
    )
    tasa_ministerio_educacion = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.01000'),
        verbose_name='Tasa Ministerio de Educación',
        help_text=(
            'Aporte al Ministerio de Educación para educación superior. '
            'Legal: 1%. Solo aplica al sector público.'
        ),
    )

    # ========================================
    # PRESTACIONES SOCIALES
    # ========================================
    tasa_intereses_cesantias = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.12000'),
        verbose_name='Tasa Intereses Cesantías',
        help_text='Intereses sobre cesantías. Legal: 12% anual (Art. 99 Ley 50/1990).',
    )
    porcentaje_bonificacion_bajo = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.50000'),
        verbose_name='% Bonificación Servicios (salario ≤ umbral)',
        help_text=(
            'Porcentaje de bonificación por servicios prestados cuando '
            '(asig. básica + gastos rep.) ≤ umbral. Legal: 50% (Decreto 473/2022).'
        ),
    )
    porcentaje_bonificacion_alto = models.DecimalField(
        max_digits=8,
        decimal_places=5,
        default=Decimal('0.35000'),
        verbose_name='% Bonificación Servicios (salario > umbral)',
        help_text=(
            'Porcentaje de bonificación por servicios prestados cuando '
            '(asig. básica + gastos rep.) > umbral. Legal: 35% (Decreto 473/2022).'
        ),
    )

    # ========================================
    # OBSERVACIONES
    # ========================================
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones',
        help_text='Observaciones generales sobre los parámetros',
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='parametros_nomina_creados',
        verbose_name='Creado Por',
        help_text='Usuario que creó los parámetros',
    )
    modificado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='parametros_nomina_modificados',
        verbose_name='Modificado Por',
        help_text='Usuario que modificó los parámetros por última vez',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Creación')
    fecha_modificacion = models.DateTimeField(auto_now=True, verbose_name='Fecha de Modificación')

    class Meta:
        verbose_name = 'Parámetro General de Nómina'
        verbose_name_plural = 'Parámetros Generales de Nómina'
        db_table = 'parametros_nomina'
        ordering = ['-anio']
        unique_together = [('empresa', 'vigencia', 'anio')]
        indexes = [
            models.Index(fields=['empresa', 'vigencia', 'anio'], name='par_nom_emp_vig_idx'),
            models.Index(fields=['anio'], name='par_nom_anio_idx'),
        ]
        constraints = [
            models.CheckConstraint(
                check=Q(salario_minimo_mensual__gt=0),
                name='par_nom_smlmv_pos',
            ),
            models.CheckConstraint(
                check=Q(auxilio_transporte_valor__gte=0),
                name='par_nom_aux_trans_pos',
            ),
        ]

    def __str__(self):
        return f'Parámetros Nómina {self.anio} — {self.empresa.nombre}'

    # ========================================
    # PROPIEDADES DERIVADAS (no almacenadas)
    # ========================================

    @property
    def tope_maximo_ibc(self) -> Decimal:
        """Tope máximo de IBC = 25 × SMLMV (cotización seguridad social)."""
        return self.salario_minimo_mensual * 25

    @property
    def tope_minimo_ibc(self) -> Decimal:
        """Tope mínimo de IBC = 1 × SMLMV."""
        return self.salario_minimo_mensual

    @property
    def tope_auxilio_transporte(self) -> Decimal:
        """Tope para acceso al auxilio de transporte = 2 × SMLMV."""
        return self.salario_minimo_mensual * 2

    # ========================================
    # MÉTODOS DE NEGOCIO
    # ========================================

    def validar_completitud(self) -> None:
        """
        Valida que todos los parámetros obligatorios estén configurados.

        Lanza ValueError con detalle de campos faltantes si alguno
        no cumple su restricción mínima.
        """
        faltantes: list[str] = []

        if not self.salario_minimo_mensual or self.salario_minimo_mensual <= 0:
            faltantes.append('salario_minimo_mensual')
        if self.auxilio_transporte_valor is None or self.auxilio_transporte_valor < 0:
            faltantes.append('auxilio_transporte_valor')

        # Tasas seguridad social empleado
        if not self.tasa_salud_empleado or self.tasa_salud_empleado <= 0:
            faltantes.append('tasa_salud_empleado')
        if not self.tasa_pension_empleado or self.tasa_pension_empleado <= 0:
            faltantes.append('tasa_pension_empleado')

        # Tasas seguridad social empleador
        if not self.tasa_salud_empleador or self.tasa_salud_empleador <= 0:
            faltantes.append('tasa_salud_empleador')
        if not self.tasa_pension_empleador or self.tasa_pension_empleador <= 0:
            faltantes.append('tasa_pension_empleador')

        # Parafiscales
        if not self.tasa_caja_compensacion or self.tasa_caja_compensacion <= 0:
            faltantes.append('tasa_caja_compensacion')
        if not self.tasa_icbf or self.tasa_icbf <= 0:
            faltantes.append('tasa_icbf')
        if not self.tasa_sena or self.tasa_sena <= 0:
            faltantes.append('tasa_sena')

        # Prestaciones
        if not self.tasa_intereses_cesantias or self.tasa_intereses_cesantias <= 0:
            faltantes.append('tasa_intereses_cesantias')

        if faltantes:
            raise ValueError(
                f'Parámetros incompletos o con valor inválido: {", ".join(faltantes)}'
            )

    def empleado_tiene_derecho_auxilio_transporte(self, salario: Decimal) -> bool:
        """
        Valida si un empleado tiene derecho al auxilio de transporte.

        Según Decreto 1562 de 2005:
        - Tienen derecho: Empleados que ganan ≤ 2 SMLMV
        - No tienen derecho: > 2 SMLMV, viven en lugar de trabajo,
          empresa les provee transporte, modalidad teletrabajo.
        """
        return Decimal(str(salario)) <= self.tope_auxilio_transporte

    def clean(self):
        """Validaciones de integridad del modelo."""
        super().clean()
        if self.salario_minimo_mensual <= 0:
            raise models.ValidationError({
                'salario_minimo_mensual': 'El Salario Mínimo Mensual debe ser mayor que 0.',
            })
        if self.auxilio_transporte_valor < 0:
            raise models.ValidationError({
                'auxilio_transporte_valor': 'El Auxilio de Transporte no puede ser negativo.',
            })
        if self.subsidio_alimentacion_valor is not None and self.subsidio_alimentacion_valor < 0:
            raise models.ValidationError({
                'subsidio_alimentacion_valor': 'El Subsidio de Alimentación no puede ser negativo.',
            })
        if self.auxilio_conectividad_valor is not None and self.auxilio_conectividad_valor < 0:
            raise models.ValidationError({
                'auxilio_conectividad_valor': 'El Auxilio de Conectividad no puede ser negativo.',
            })
        if self.uvt < 0:
            raise models.ValidationError({
                'uvt': 'La UVT no puede ser negativa.',
            })
