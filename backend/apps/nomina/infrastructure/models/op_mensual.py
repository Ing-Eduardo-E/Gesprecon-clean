"""
Modelo OPMensual - OP Mensual Global para Nómina
Modelo complementario para el sistema presupuestal de nómina
Implementa OP mensual (1 por mes) que vincula los dos RPs
"""
from decimal import Decimal

from apps.comun.models import Empresa
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class EstadoOPMensual(models.TextChoices):
    """
    Estados de una OP Mensual de Nómina

    - ELABORADA: Propuesta o borrador de OP
    - CAUSADA: OP causada oficialmente
    - ANULADA: OP anulada por error o cambio
    - PAGADA: OP totalmente pagada (todos los PPs pagados)
    """
    ELABORADA = 'elaborada', 'Elaborada'
    CAUSADA = 'causada', 'Causada'
    ANULADA = 'anulada', 'Anulada'
    PAGADA = 'pagada', 'Pagada'


class OPMensual(models.Model):
    """
    OP Mensual para Nómina - Obligación Presupuestal Mensual

    Implementa 1 OP por período de nómina que vincula los 2 RPs:
    1. RP de Salarios (pago neto a empleados)
    2. RP de Aportes (planillas PILA)

    Características:
    - Vincula ambos RPs mensuales del período
    - Es el documento único de causación para nómina
    - Desglose por tipo de valor (salarios netos, aportes, parafiscales)
    - Registro de fechas de causación y pago
    - Control de ejecución vs. lo presupuestado

    Flujo:
    1. Aprobar nómina del período
    2. Sistema crea OP automáticamente (ELABORADA)
    3. Sistema causa OP oficialmente (CAUSADA)
    4. Sistema crea PPs individuales (por empleado)
    5. OP pasa a PAGADA cuando todos los PPs están pagados
    6. OP puede anularse si hay error (ANULADA)
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='ops_nomina_mensuales',
        verbose_name='Empresa',
        help_text='Empresa propietaria de la OP'
    )

    periodo_nomina = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.CASCADE,
        related_name='op_mensual',
        verbose_name='Período de Nómina',
        help_text='Período de nómina asociado'
    )

    rp_salarios = models.ForeignKey(
        'nomina.RPNominaMensual',
        on_delete=models.PROTECT,
        related_name='ops_salarios',
        verbose_name='RP de Salarios',
        help_text='RP mensual de salarios netos'
    )

    rp_aportes = models.ForeignKey(
        'nomina.RPNominaMensual',
        on_delete=models.PROTECT,
        related_name='ops_aportes',
        verbose_name='RP de Aportes',
        help_text='RP mensual de aportes patronales (PILA)'
    )

    # ========================================
    # IDENTIFICACIÓN DE LA OP
    # ========================================
    anio = models.IntegerField(
        verbose_name='Año',
        help_text='Año fiscal de la OP'
    )

    mes = models.IntegerField(
        verbose_name='Mes',
        help_text='Mes de la OP (1-12)'
    )

    codigo = models.CharField(
        max_length=50,
        db_index=True,
        unique=True,
        verbose_name='Código',
        help_text='Código único de la OP (ej: OP-2025-01-001)'
    )

    fecha_causacion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Causación',
        help_text='Fecha oficial de causación de la OP'
    )

    # ========================================
    # VALORES DE LA OP
    # ========================================
    valor_total = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name='Valor Total',
        help_text='Valor total de la OP (salarios + aportes + parafiscales)'
    )

    # Desglose de valores
    valor_salarios_neto = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Salarios Netos',
        help_text='Valor de salarios netos (pago a empleados)'
    )

    valor_aportes_patronales = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Aportes Patronales',
        help_text='Valor de aportes patronales (PILA: salud, pensión, riesgos)'
    )

    valor_parafiscales = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Parafiscales',
        help_text='Valor de parafiscales (caja, SENA, ICBF)'
    )

    # ========================================
    # EJECUCIÓN DE LA OP
    # ========================================
    valor_pagado = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Pagado',
        help_text='Valor total pagado (suma de PPs)'
    )

    # ========================================
    # DISTRIBUCIÓN POR CENTROS DE COSTOS
    # ========================================
    distribucion_centros_costos = models.JSONField(
        default=dict,
        verbose_name='Distribución por Centros de Costos',
        help_text=(
            'Distribución del valor por centros de costos. '
            'Formato: {"ADMINISTRATIVO": 100000000, "ACUEDUCTO": 33333333, ...}'
        )
    )

    # ========================================
    # ESTADO Y CONTROL
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoOPMensual.choices,
        default=EstadoOPMensual.ELABORADA,
        verbose_name='Estado',
        help_text='Estado actual de la OP'
    )

    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones',
        help_text='Observaciones generales de la OP'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ops_nomina_creadas',
        verbose_name='Creado Por',
        help_text='Usuario que creó la OP'
    )

    modificado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ops_nomina_modificadas',
        verbose_name='Modificado Por',
        help_text='Usuario que modificó la OP por última vez'
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    fecha_modificacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de Modificación'
    )

    class Meta:
        verbose_name = 'OP Mensual de Nómina'
        verbose_name_plural = 'OPs Mensuales de Nómina'
        db_table = 'ops_nomina_mensuales'
        ordering = ['-anio', '-mes']

        # Constraints
        unique_together = [('empresa', 'periodo_nomina')]

        # Índices
        indexes = [
            models.Index(fields=['empresa', 'periodo_nomina'], name='op_nom_emp_per_idx'),
            models.Index(fields=['rp_salarios'], name='op_nom_rp_sal_idx'),
            models.Index(fields=['rp_aportes'], name='op_nom_rp_apo_idx'),
            models.Index(fields=['estado'], name='op_nom_est_idx'),
            models.Index(fields=['anio', 'mes'], name='op_nom_an_mes_idx'),
            models.Index(fields=['codigo'], name='op_nom_cod_idx'),
        ]

        # Validaciones
        constraints = [
            models.CheckConstraint(
                check=Q(valor_total__gte=0) & Q(valor_pagado__gte=0),
                name='op_nom_val_no_neg'
            ),
            models.CheckConstraint(
                check=Q(valor_salarios_neto__gte=0) &
                      Q(valor_aportes_patronales__gte=0) &
                      Q(valor_parafiscales__gte=0),
                name='op_nom_det_no_neg'
            ),
            models.CheckConstraint(
                check=Q(mes__gte=1) & Q(mes__lte=12),
                name='op_nom_mes_val'
            ),
        ]

    def __str__(self):
        estado_display = self.get_estado_display()
        return f'OP {self.codigo} - {estado_display}'

    # ========================================
    # PROPIEDADES CALCULADAS
    # ========================================

    @property
    def saldo_por_pagar(self) -> Decimal:
        """
        Saldo por pagar de la OP

        Returns:
            Decimal: Valor pendiente de pago.
            Se usa Decimal (no float) para preservar precisión contable
            requerida por NICSP/CGN.
        """
        return (Decimal(self.valor_total) - Decimal(self.valor_pagado)).quantize(Decimal('0.01'))

    @property
    def esta_completamente_pagada(self) -> bool:
        """Indica si la OP está completamente pagada"""
        return self.valor_pagado >= self.valor_total

    @property
    def esta_causada(self) -> bool:
        """Indica si la OP está causada"""
        return self.estado == EstadoOPMensual.CAUSADA

    @property
    def esta_anulada(self) -> bool:
        """Indica si la OP está anulada"""
        return self.state == EstadoOPMensual.ANULADA

    @property
    def porcentaje_pagado(self) -> float:
        """
        Porcentaje de pago de la OP

        Returns:
            float: Porcentaje pagado (0-100)
        """
        if self.valor_total == 0:
            return 0.0
        return (self.valor_pagado / self.valor_total) * 100

    # ========================================
    # MÉTODOS DE NEGOCIO
    # ========================================

    def causar(self, usuario) -> None:
        """
        Causa la OP oficialmente

        Args:
            usuario: Usuario que causa la OP

        Raises:
            ValidationError: Si la OP no está en estado ELABORADA
        """
        if self.estado != EstadoOPMensual.ELABORADA:
            raise ValidationError({
                'estado': f'Solo se pueden causar OPs en estado {EstadoOPMensual.ELABORADA}. '
                          f'Estado actual: {self.get_estado_display()}'
            })

        from apps.comun.utils.timezone_utils import get_colombia_date_today
        self.estado = EstadoOPMensual.CAUSADA
        self.fecha_causacion = get_colombia_date_today()
        self.modificado_por = usuario
        self.save()

    def anular(self, usuario, motivo: str) -> None:
        """
        Anula la OP

        Args:
            usuario: Usuario que anula la OP
            motivo: Motivo de anulación

        Raises:
            ValidationError: Si la OP tiene pagos (PPs pagados)
        """
        if self.valor_pagado > 0:
            raise ValidationError({
                'estado': 'No se puede anular una OP con pagos (valor_pagado > 0). '
                          'Debe anular primero los PPs asociados.'
            })

        self.estado = EstadoOPMensual.ANULADA
        self.observaciones = f'ANULADA: {motivo}\n{self.observaciones or ""}'
        self.modificado_por = usuario
        self.save()

    def actualizar_pago(self, valor_pagado: float) -> None:
        """
        Actualiza el valor pagado de la OP

        Args:
            valor_pagado: Nuevo valor pagado
        """
        self.valor_pagado = valor_pagado
        if self.valor_pagado >= self.valor_total:
            self.estado = EstadoOPMensual.PAGADA
        self.save()

    def calcular_valor_total(self) -> None:
        """
        Calcula el valor total de la OP

        Suma: salarios netos + aportes patronales + parafiscales
        """
        self.valor_total = (
            self.valor_salarios_neto +
            self.valor_aportes_patronales +
            self.valor_parafiscales
        )

    def actualizar_desde_rps(self) -> None:
        """
        Actualiza los valores de la OP desde los RPs vinculados

        Lee los valores de RP de salarios y RP de aportes
        para actualizar los campos correspondientes en la OP.
        """
        if not self.rp_salarios or not self.rp_aportes:
            raise ValidationError({
                'rp_salarios': 'La OP debe tener ambos RPs vinculados (salarios y aportes)'
            })

        # Actualizar salarios netos desde RP de salarios
        self.valor_salarios_neto = self.rp_salarios.valor_mensual

        # Actualizar aportes desde RP de aportes
        if self.rp_aportes.detalle_aportes:
            detalle = self.rp_aportes.detalle_aportes
            self.valor_aportes_patronales = (
                detalle.get('salud', 0) +
                detalle.get('pension', 0) +
                detalle.get('riesgos', 0)
            )
            self.valor_parafiscales = (
                detalle.get('caja_compensacion', 0) +
                detalle.get('sena', 0) +
                detalle.get('icbf', 0)
            )
        else:
            self.valor_aportes_patronales = self.rp_aportes.valor_mensual
            self.valor_parafiscales = 0

        # Recalcular valor total
        self.calcular_valor_total()

        # Actualizar distribución por centros de costos
        # Sumamos las distribuciones de ambos RPs
        distribucion_salarios = self.rp_salarios.distribucion_centros_costos or {}
        distribucion_aportes = self.rp_aportes.distribucion_centros_costos or {}

        self.distribucion_centros_costos = {}
        for centro in set(distribucion_salarios.keys()) | set(distribucion_aportes.keys()):
            valor_salarios = distribucion_salarios.get(centro, 0)
            valor_aportes = distribucion_aportes.get(centro, 0)
            self.distribucion_centros_costos[centro] = valor_salarios + valor_aportes

        self.save()

    def validar_consistencia_rps(self) -> None:
        """
        Valida la consistencia entre OP y RPs

        Raises:
            ValidationError: Si hay inconsistencias
        """
        if not self.rp_salarios or not self.rp_aportes:
            raise ValidationError({
                'rp_salarios': 'La OP debe tener ambos RPs vinculados (salarios y aportes)'
            })

        # Validar que ambos RPs sean del mismo período
        if self.rp_salarios.periodo_nomina != self.periodo_nomina:
            raise ValidationError({
                'rp_salarios': 'El RP de salarios debe ser del mismo período que la OP'
            })

        if self.rp_aportes.periodo_nomina != self.periodo_nomina:
            raise ValidationError({
                'rp_aportes': 'El RP de aportes debe ser del mismo período que la OP'
            })

        # Validar que ambos RPs sean del mismo año y mes
        if (self.rp_salarios.anio != self.anio or
            self.rp_salarios.mes != self.mes):
            raise ValidationError({
                'rp_salarios': 'El RP de salarios debe ser del mismo año y mes que la OP'
            })

        if (self.rp_aportes.anio != self.anio or
            self.rp_aportes.mes != self.mes):
            raise ValidationError({
                'rp_aportes': 'El RP de aportes debe ser del mismo año y mes que la OP'
            })

        # Validar tipos de RP
        if self.rp_salarios.tipo_rp != 'salarios':
            raise ValidationError({
                'rp_salarios': 'El RP vinculado como salarios debe ser de tipo "salarios"'
            })

        if self.rp_aportes.tipo_rp != 'aportes':
            raise ValidationError({
                'rp_aportes': 'El RP vinculado como aportes debe ser de tipo "aportes"'
            })

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar valor total positivo
        if self.valor_total <= 0:
            raise ValidationError({
                'valor_total': 'El valor total de la OP debe ser mayor que 0'
            })

        # Validar que valor_pagado no exceda valor_total
        if self.valor_pagado > self.valor_total:
            raise ValidationError({
                'valor_pagado': 'El valor pagado no puede exceder el valor total de la OP'
            })

        # Validar consistencia de desglose
        suma_desglose = (
            self.valor_salarios_neto +
            self.valor_aportes_patronales +
            self.valor_parafiscales
        )

        # Permitir diferencia del 0.1% por redondeo
        if abs(suma_desglose - float(self.valor_total)) > (self.valor_total * 0.001):
            raise ValidationError({
                'valor_total': (
                    f'El valor total ({self.valor_total:.2f}) no coincide '
                    f'con la suma del desglose ({suma_desglose:.2f})'
                )
            })

        # Validar distribución por centros de costos
        if self.distribucion_centros_costos:
            suma_distribucion = sum(self.distribucion_centros_costos.values())
            # Permitir diferencia del 0.1% por redondeo
            if abs(suma_distribucion - float(self.valor_total)) > (self.valor_total * 0.001):
                raise ValidationError({
                    'distribucion_centros_costos': (
                        f'La suma de la distribución por centros de costos ({suma_distribucion:.2f}) '
                        f'no coincide con el valor total ({self.valor_total:.2f})'
                    )
                })
