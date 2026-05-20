"""
Modelo CDPNominaAnualDetalle - Distribución del CDP Anual por Centros de Costos
Normaliza la distribución que antes se guardaba como JSONField en CDPNominaAnual.
Permite trazabilidad, validación y consultas SQL eficientes por centro de costo.
"""
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class CDPNominaAnualDetalle(models.Model):
    """
    Detalle de distribución del CDP Anual por Centro de Costos

    Complementa CDPNominaAnual desagregando el valor total
    en los diferentes centros de costos de la empresa (hasta 4 en EICE:
    Administrativo, Acueducto, Alcantarillado, Aseo).

    Casos de uso:
    - Empresa EICE con asignación directa por centro de costo
    - Reportes presupuestales detallados por área
    - Validación cruzada contra configuración de rubros

    Invariantes:
    - La suma de valor_total_detalle de todos los detalles de un CDP
      debe coincidir con CDPNominaAnual.valor_total (tolerancia 0.1%)
    - Cada centro de costo aparece una sola vez por CDP
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    cdp_anual = models.ForeignKey(
        'nomina.CDPNominaAnual',
        on_delete=models.CASCADE,
        related_name='detalles_centros',
        verbose_name='CDP Anual',
        help_text='CDP Anual al que pertenece este detalle'
    )

    centro_costo = models.ForeignKey(
        'centros_costos.CentroCostoModel',
        on_delete=models.PROTECT,
        related_name='detalles_cdp_anual',
        verbose_name='Centro de Costos',
        help_text='Centro de costos al que se asigna el valor'
    )

    # ========================================
    # VALORES DESAGREGADOS POR CONCEPTO
    # ========================================
    valor_salarios = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Salarios Básicos',
        help_text='Monto asignado a salarios básicos del centro de costo'
    )

    valor_jornales = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Jornales',
        help_text='Monto asignado a jornales del centro de costo'
    )

    valor_aportes_patronales = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Aportes Patronales',
        help_text='Monto asignado a aportes patronales (salud, pensión, ARL)'
    )

    valor_parafiscales = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Parafiscales',
        help_text='Monto asignado a parafiscales (CCF, SENA, ICBF)'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    fecha_modificacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de Modificación'
    )

    class Meta:
        verbose_name = 'Detalle CDP Anual por Centro de Costos'
        verbose_name_plural = 'Detalles CDP Anual por Centros de Costos'
        db_table = 'cdps_nomina_anuales_detalle'
        ordering = ['cdp_anual', 'centro_costo']

        unique_together = [('cdp_anual', 'centro_costo')]

        indexes = [
            models.Index(fields=['cdp_anual'], name='cdp_det_cdp_idx'),
            models.Index(fields=['centro_costo'], name='cdp_det_cc_idx'),
        ]

        constraints = [
            models.CheckConstraint(
                check=(
                    Q(valor_salarios__gte=0) &
                    Q(valor_jornales__gte=0) &
                    Q(valor_aportes_patronales__gte=0) &
                    Q(valor_parafiscales__gte=0)
                ),
                name='cdp_det_vals_no_neg'
            ),
        ]

    # Atributo FK generado dinámicamente por Django
    cdp_anual_id: int

    def __str__(self):
        return (
            f'Detalle CDP {self.cdp_anual.codigo} - '
            f'{self.centro_costo} - ${self.valor_total_detalle:,.2f}'
        )

    # ========================================
    # PROPIEDADES CALCULADAS
    # ========================================

    @property
    def valor_total_detalle(self):
        """
        Suma de todos los conceptos del detalle.

        Returns:
            Decimal: Total asignado a este centro de costo
        """
        return (
            self.valor_salarios +
            self.valor_jornales +
            self.valor_aportes_patronales +
            self.valor_parafiscales
        )

    @property
    def porcentaje_del_cdp(self) -> float:
        """
        Porcentaje que representa este centro sobre el CDP total.

        Returns:
            float: Porcentaje (0–100)
        """
        if not self.cdp_anual_id or self.cdp_anual.valor_total == 0:
            return 0.0
        return float(self.valor_total_detalle / self.cdp_anual.valor_total) * 100

    # ========================================
    # VALIDACIONES
    # ========================================

    def clean(self):
        """Valida que el detalle tenga al menos un valor mayor a cero."""
        super().clean()
        if self.valor_total_detalle <= 0:
            raise ValidationError(
                'El detalle debe tener al menos un concepto con valor mayor a cero.'
            )
