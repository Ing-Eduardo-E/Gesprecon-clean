"""
Modelo RPPlanillaPILA - Registros Presupuestales para Planillas PILA
Implementa los 3 RPs específicos por mes para el pago de planillas
de seguridad social: Salud (EPS), Pensión (AFP) y Riesgos (ARL).
"""
from apps.comun.models import Empresa
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class TipoPlanillaPILA(models.TextChoices):
    """
    Tipo de planilla PILA.

    Cada tipo genera un RP independiente contra el CDP de Aportes Patronales.

    - SALUD: Aportes a EPS (empleador 8.5% + empleado 4%)
    - PENSION: Aportes AFP (empleador 12% + empleado 4%)
    - RIESGOS: Aportes ARL (empleador: variable según nivel 0.52%-6.96%)
    - PARAFISCALES: CCF (4%) + SENA (2%) + ICBF (3%) — para empresas que aplican
    """
    SALUD = 'salud', 'Salud (EPS)'
    PENSION = 'pension', 'Pensión (AFP)'
    RIESGOS = 'riesgos', 'Riesgos Laborales (ARL)'
    PARAFISCALES = 'parafiscales', 'Parafiscales (CCF + SENA + ICBF)'


class EstadoRPPlanilla(models.TextChoices):
    """
    Estados del ciclo de vida del RP de Planilla PILA.

    - ELABORADO: Generado automáticamente al aprobar nómina
    - REGISTRADO: Expedido oficialmente por presupuesto
    - PAGADO: Planilla transmitida y pagada en PILA
    - ANULADO: Anulado por error, se generará uno nuevo
    """
    ELABORADO = 'elaborado', 'Elaborado'
    REGISTRADO = 'registrado', 'Registrado'
    PAGADO = 'pagado', 'Pagado'
    ANULADO = 'anulado', 'Anulado'


class RPPlanillaPILA(models.Model):
    """
    Registro Presupuestal para Planilla PILA

    Complementa RPNominaMensual (que es para salarios netos) con los
    RPs específicos para el pago de aportes a las entidades de
    seguridad social (PILA: Planilla Integrada de Liquidación de Aportes).

    Estructura por mes:
    - RP PILA Salud: ${total_aportes_salud}
    - RP PILA Pensión: ${total_aportes_pension}
    - RP PILA Riesgos: ${total_aportes_arl}
    - RP PILA Parafiscales: ${total_parafiscales} (si aplica)

    Todos consumen saldo del CDP de APORTES_PATRONALES (CDPNominaAnual).

    Manejo de intereses de mora:
    - Si la planilla PILA se paga fuera de término se generan intereses de mora
    - Los intereses de mora van a un rubro diferente (gasto financiero)
    - Campo tiene_intereses_mora + rubro_presupuestal_intereses

    Referencia normativa:
    - Ley 1438/2011
    - Decreto 1406/1999 (PILA)
    - Resolución 2388/2016 MSPS (estructura PILA)
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='rps_planilla_pila',
        verbose_name='Empresa',
        help_text='Empresa propietaria del RP de planilla'
    )

    cdp_anual = models.ForeignKey(
        'nomina.CDPNominaAnual',
        on_delete=models.PROTECT,
        related_name='rps_pila',
        verbose_name='CDP Anual de Aportes',
        help_text='CDP Anual de Aportes Patronales del que se toma el saldo'
    )

    periodo_nomina = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.CASCADE,
        related_name='rps_pila',
        verbose_name='Período de Nómina',
        help_text='Período de nómina al que corresponde esta planilla'
    )

    # ========================================
    # IDENTIFICACIÓN
    # ========================================
    tipo_planilla = models.CharField(
        max_length=15,
        choices=TipoPlanillaPILA.choices,
        verbose_name='Tipo de Planilla PILA',
        help_text='Tipo de aporte que cubre este RP (Salud, Pensión, Riesgos o Parafiscales)'
    )

    mes = models.PositiveSmallIntegerField(
        verbose_name='Mes',
        help_text='Mes de la planilla (1-12)'
    )

    anio = models.PositiveSmallIntegerField(
        verbose_name='Año',
        help_text='Año de la planilla'
    )

    codigo = models.CharField(
        max_length=60,
        db_index=True,
        unique=True,
        verbose_name='Código del RP',
        help_text='Código único del RP PILA (ej: RP-PILA-2025-01-SALUD-001)'
    )

    numero_planilla_pila = models.CharField(
        max_length=30,
        blank=True,
        verbose_name='Número de Planilla PILA',
        help_text='Número de referencia de la planilla transmitida al operador PILA'
    )

    fecha_registro = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Registro',
        help_text='Fecha oficial de registro del RP'
    )

    fecha_limite_pago = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha Límite de Pago',
        help_text='Fecha límite para pago sin intereses (según calendario tributario)'
    )

    fecha_pago = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Pago Efectivo',
        help_text='Fecha en la que se realizó el pago de la planilla'
    )

    # ========================================
    # VALORES PRINCIPALES
    # ========================================
    valor_planilla = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name='Valor Planilla',
        help_text='Valor total de los aportes del tipo de planilla (aporte patronal)'
    )

    valor_aporte_empleado = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Aporte Empleado',
        help_text='Porción del aporte retenida al empleado (no va al CDP, es descuento)'
    )

    valor_total = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name='Valor Total Planilla',
        help_text='Valor total transmitido a PILA (empleador + empleado)'
    )

    # ========================================
    # INTERESES DE MORA (pago extemporáneo)
    # ========================================
    tiene_intereses_mora = models.BooleanField(
        default=False,
        verbose_name='Tiene Intereses de Mora',
        help_text='Indica si se causaron intereses por pago fuera de término'
    )

    valor_intereses_mora = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='Valor Intereses de Mora',
        help_text='Valor de los intereses de mora causados (cargo extra a presupuesto)'
    )

    rubro_presupuestal_intereses = models.ForeignKey(
        'presupuestal.RubroPresupuestal',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='rps_pila_intereses',
        verbose_name='Rubro para Intereses de Mora',
        help_text='Rubro presupuestal (gasto financiero) al que se carga la mora'
    )

    fuente_financiacion_intereses = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Fuente de Financiación Intereses',
        help_text='Fuente de financiación para los intereses de mora'
    )

    # ========================================
    # ESTADO Y CONTROL
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoRPPlanilla.choices,
        default=EstadoRPPlanilla.ELABORADO,
        verbose_name='Estado',
        help_text='Estado actual del RP de planilla'
    )

    anulado = models.BooleanField(
        default=False,
        verbose_name='Anulado',
        help_text='Indica si el RP está anulado'
    )

    motivo_anulacion = models.TextField(
        blank=True,
        verbose_name='Motivo de Anulación',
        help_text='Justificación de la anulación (requerida si anulado=True)'
    )

    fecha_anulacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Anulación'
    )

    # ========================================
    # DISTRIBUCIÓN POR CENTROS DE COSTOS
    # ========================================
    distribucion_centros_costos = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Distribución por Centros de Costos',
        help_text=(
            'Distribución del valor de planilla por centros de costos. '
            'Formato: {"ADMINISTRATIVO": 10000000, "ACUEDUCTO": 3333333}'
        )
    )

    # ========================================
    # NÚMERO DE EMPLEADOS CUBIERTOS
    # ========================================
    num_empleados = models.PositiveIntegerField(
        default=0,
        verbose_name='Número de Empleados',
        help_text='Cantidad de empleados incluidos en esta planilla'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rps_pila_creados',
        verbose_name='Creado Por',
        help_text='Usuario que generó el RP de planilla'
    )

    modificado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rps_pila_modificados',
        verbose_name='Modificado Por'
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    fecha_modificacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de Modificación'
    )

    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones'
    )

    class Meta:
        verbose_name = 'RP Planilla PILA'
        verbose_name_plural = 'RPs Planillas PILA'
        db_table = 'rps_planilla_pila'
        ordering = ['-anio', '-mes', 'tipo_planilla']

        unique_together = [('empresa', 'periodo_nomina', 'tipo_planilla')]

        indexes = [
            models.Index(fields=['empresa', 'anio', 'mes'], name='rp_pila_emp_fecha_idx'),
            models.Index(fields=['cdp_anual'], name='rp_pila_cdp_idx'),
            models.Index(fields=['periodo_nomina'], name='rp_pila_per_idx'),
            models.Index(fields=['estado'], name='rp_pila_est_idx'),
            models.Index(fields=['tipo_planilla'], name='rp_pila_tipo_idx'),
            models.Index(fields=['codigo'], name='rp_pila_cod_idx'),
        ]

        constraints = [
            models.CheckConstraint(
                check=Q(mes__gte=1) & Q(mes__lte=12),
                name='rp_pila_mes_valido'
            ),
            models.CheckConstraint(
                check=Q(valor_planilla__gte=0) & Q(valor_total__gte=0),
                name='rp_pila_vals_no_neg'
            ),
            models.CheckConstraint(
                check=Q(valor_intereses_mora__gte=0),
                name='rp_pila_mora_no_neg'
            ),
        ]

    # Stubs para que Pylance reconozca los métodos dinámicos de Django
    def get_tipo_planilla_display(self) -> str: ...  # type: ignore[override]
    def get_estado_display(self) -> str: ...  # type: ignore[override]

    # Atributo de FK generado dinámicamente por Django
    rubro_presupuestal_intereses_id: int | None

    def __str__(self):
        return (
            f'RP PILA {self.codigo} - '
            f'{self.get_tipo_planilla_display()} - '
            f'{self.get_estado_display()}'
        )

    # ========================================
    # PROPIEDADES
    # ========================================

    @property
    def valor_total_con_mora(self):
        """Valor real a pagar incluyendo intereses de mora si los hay."""
        return self.valor_total + self.valor_intereses_mora

    @property
    def esta_pagado(self) -> bool:
        """True si la planilla fue efectivamente pagada."""
        return self.estado == EstadoRPPlanilla.PAGADO

    @property
    def esta_en_mora(self) -> bool:
        """True si se tiene mora registrada."""
        return self.tiene_intereses_mora and self.valor_intereses_mora > 0

    # ========================================
    # MÉTODOS DE NEGOCIO
    # ========================================

    def registrar(self, usuario) -> None:
        """
        Expide el RP oficialmente.

        Args:
            usuario: Usuario que registra el RP

        Raises:
            ValidationError: Si el RP no está ELABORADO
        """
        if self.estado != EstadoRPPlanilla.ELABORADO:
            raise ValidationError({
                'estado': (
                    f'Solo se pueden registrar RPs en estado ELABORADO. '
                    f'Estado actual: {self.get_estado_display()}'
                )
            })
        from apps.comun.utils.timezone_utils import get_colombia_date_today
        self.estado = EstadoRPPlanilla.REGISTRADO
        self.fecha_registro = get_colombia_date_today()
        self.modificado_por = usuario
        self.save()

    def marcar_pagado(self, fecha_pago, usuario) -> None:
        """
        Marca el RP como pagado cuando se confirma el pago de la planilla.

        Args:
            fecha_pago: Fecha en que se realizó el pago
            usuario: Usuario que confirma el pago

        Raises:
            ValidationError: Si el RP no está REGISTRADO
        """
        if self.estado != EstadoRPPlanilla.REGISTRADO:
            raise ValidationError({
                'estado': (
                    'Solo se pueden marcar como pagados los RPs en estado REGISTRADO. '
                    f'Estado actual: {self.get_estado_display()}'
                )
            })
        self.estado = EstadoRPPlanilla.PAGADO
        self.fecha_pago = fecha_pago
        self.modificado_por = usuario
        self.save()

    def anular(self, usuario, motivo: str) -> None:
        """
        Anula el RP de planilla.

        Args:
            usuario: Usuario que anula
            motivo: Justificación de la anulación

        Raises:
            ValidationError: Si el RP ya está pagado
        """
        if self.estado == EstadoRPPlanilla.PAGADO:
            raise ValidationError({
                'estado': 'No se puede anular un RP de planilla ya pagado.'
            })
        from django.utils import timezone
        self.estado = EstadoRPPlanilla.ANULADO
        self.anulado = True
        self.motivo_anulacion = motivo
        self.fecha_anulacion = timezone.now()
        self.modificado_por = usuario
        self.save()

    # ========================================
    # VALIDACIONES
    # ========================================

    def clean(self):
        """Valida reglas de negocio del RP de planilla."""
        super().clean()

        # Mora requiere rubro presupuestal
        if self.tiene_intereses_mora and not self.rubro_presupuestal_intereses_id:
            raise ValidationError({
                'rubro_presupuestal_intereses': (
                    'Si tiene intereses de mora, debe especificar el rubro '
                    'presupuestal para su registro.'
                )
            })

        # valor_total >= valor_planilla
        if (self.valor_planilla is not None and
                self.valor_total is not None and
                self.valor_total < self.valor_planilla):
            raise ValidationError({
                'valor_total': (
                    'El valor total no puede ser menor que el valor de planilla '
                    '(el total incluye la parte del empleado).'
                )
            })
