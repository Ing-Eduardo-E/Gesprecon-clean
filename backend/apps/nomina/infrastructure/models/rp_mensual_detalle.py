"""
Modelo RPNominaMensualDetalle - Detalle Individual por Empleado del RP Mensual
Registra el desglose de valores de cada empleado dentro de un RP mensual global,
sin crear un RP individual por empleado (optimización de documentos).
"""
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class RPNominaMensualDetalle(models.Model):
    """
    Detalle por empleado dentro de un RP Mensual Global

    Permite trazabilidad completa de qué empleado aportó cuánto
    al RP global, sin generar 150 RPs individuales por mes.

    Casos de uso:
    - Auditoría de ejecución presupuestal por empleado
    - Descuentos por licencias (no remuneradas, incapacidades)
    - Reportes de costo por centro de costo
    - Conciliación con planillas PILA

    Relación:
    - Un RPNominaMensual tiene N RPNominaMensualDetalle (uno por empleado)
    - Existe un detalle de SALARIOS y uno de APORTES por empleado/mes
      (siguiendo el tipo del RP padre)
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    rp_mensual = models.ForeignKey(
        'nomina.RPNominaMensual',
        on_delete=models.CASCADE,
        related_name='detalles_empleados',
        verbose_name='RP Mensual',
        help_text='RP mensual global al que pertenece este detalle'
    )

    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.PROTECT,
        related_name='detalles_rp_mensual',
        verbose_name='Empleado',
        help_text='Empleado al que corresponde este detalle'
    )

    centro_costo = models.ForeignKey(
        'centros_costos.CentroCostoModel',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='detalles_rp_mensual',
        verbose_name='Centro de Costos',
        help_text='Centro de costos al que se carga el costo del empleado'
    )

    # ========================================
    # VALORES DE SALARIOS (aplica cuando rp_mensual.tipo_rp = SALARIOS)
    # ========================================
    valor_salario = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='Valor Salario Neto',
        help_text='Salario neto a pagar al empleado (devengado - deducciones)'
    )

    valor_jornal = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='Valor Jornal',
        help_text='Valor jornal si aplica (trabajadores por días)'
    )

    valor_devengado = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='Total Devengado',
        help_text='Total de ingresos del empleado antes de deducciones'
    )

    valor_deduccion = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='Total Deducciones',
        help_text='Total de deducciones del empleado (salud, pensión, embargos, etc.)'
    )

    # ========================================
    # VALORES DE APORTES (aplica cuando rp_mensual.tipo_rp = APORTES)
    # ========================================
    valor_aportes_patronales = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='Aportes Patronales',
        help_text='Aportes patronales del empleado (salud 8.5%, pensión 12%, ARL variable)'
    )

    valor_parafiscales = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='Parafiscales',
        help_text='Parafiscales del empleado (CCF 4%, SENA 2%, ICBF 3%) - si aplica'
    )

    # ========================================
    # IMPACTO DE LICENCIAS
    # ========================================
    tiene_licencia = models.BooleanField(
        default=False,
        verbose_name='Tiene Licencia',
        help_text='Indica si el empleado tuvo licencia durante este período'
    )

    tipo_licencia = models.CharField(
        max_length=30,
        blank=True,
        verbose_name='Tipo de Licencia',
        help_text='Tipo de licencia activa durante el período (si aplica)'
    )

    dias_licencia = models.PositiveSmallIntegerField(
        default=0,
        verbose_name='Días de Licencia',
        help_text='Número de días de licencia dentro del período de nómina'
    )

    descuento_licencia = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        verbose_name='Descuento por Licencia',
        help_text='Valor descontado del salario por días de licencia no remunerada'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    class Meta:
        verbose_name = 'Detalle RP Mensual por Empleado'
        verbose_name_plural = 'Detalles RP Mensual por Empleado'
        db_table = 'rps_nomina_mensuales_detalle'
        ordering = ['rp_mensual', 'empleado']

        unique_together = [('rp_mensual', 'empleado')]

        indexes = [
            models.Index(fields=['rp_mensual'], name='rp_det_rp_idx'),
            models.Index(fields=['empleado'], name='rp_det_emp_idx'),
            models.Index(fields=['centro_costo'], name='rp_det_cc_idx'),
            models.Index(fields=['tiene_licencia'], name='rp_det_lic_idx'),
        ]

        constraints = [
            models.CheckConstraint(
                check=(
                    Q(valor_salario__gte=0) &
                    Q(valor_jornal__gte=0) &
                    Q(valor_devengado__gte=0) &
                    Q(valor_deduccion__gte=0) &
                    Q(valor_aportes_patronales__gte=0) &
                    Q(valor_parafiscales__gte=0) &
                    Q(descuento_licencia__gte=0)
                ),
                name='rp_det_vals_no_neg'
            ),
            models.CheckConstraint(
                check=Q(dias_licencia__lte=31),
                name='rp_det_dias_lic_max'
            ),
        ]

    def __str__(self):
        return (
            f'Detalle RP {self.rp_mensual.codigo} - '
            f'{self.empleado} - ${self.valor_neto_empleado:,.2f}'
        )

    # ========================================
    # PROPIEDADES CALCULADAS
    # ========================================

    @property
    def valor_neto_empleado(self):
        """
        Valor neto a nivel de este detalle.
        Para SALARIOS: salario neto (devengado - deducciones).
        Para APORTES: total aportes + parafiscales.

        Returns:
            Decimal: Valor neto del empleado en este RP
        """
        return (
            self.valor_salario +
            self.valor_jornal +
            self.valor_aportes_patronales +
            self.valor_parafiscales
        )

    @property
    def tiene_impacto_presupuestal_licencia(self) -> bool:
        """True si la licencia generó un descuento presupuestal."""
        return self.tiene_licencia and self.descuento_licencia > 0

    # ========================================
    # VALIDACIONES
    # ========================================

    def clean(self):
        """Valida consistencia de campos de licencia."""
        super().clean()
        if self.tiene_licencia and self.dias_licencia == 0:
            raise ValidationError({
                'dias_licencia': (
                    'Si tiene_licencia es verdadero, '
                    'dias_licencia debe ser mayor que cero.'
                )
            })
        if not self.tiene_licencia and self.dias_licencia > 0:
            raise ValidationError({
                'tiene_licencia': (
                    'Si dias_licencia > 0, debe marcar tiene_licencia como verdadero.'
                )
            })
