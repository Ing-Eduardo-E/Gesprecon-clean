"""
Modelo Django: DistribucionCentroCostosModel

Modelo ORM para persistir distribuciones porcentuales de recursos
por centro de costos para una empresa y vigencia fiscal.
"""
from django.db import models
from django.core.exceptions import ValidationError
from decimal import Decimal

from apps.comun.models import Empresa
from apps.comun.models import VigenciaFiscal


class DistribucionCentroCostosModel(models.Model):
    """
    Modelo para Distribución de Centros de Costos

    Define qué porcentaje de los recursos se asigna a cada centro de costos
    para una empresa y vigencia fiscal específica.

    La suma de porcentajes por (empresa, vigencia) debe ser 100%.
    """

    # Relación con empresa
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='distribuciones_centros_costos',
        verbose_name='Empresa',
        help_text='Empresa a la que pertenece esta distribución'
    )

    # Relación con vigencia fiscal
    vigencia = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.CASCADE,
        related_name='distribuciones_centros_costos',
        verbose_name='Vigencia Fiscal',
        help_text='Vigencia fiscal de esta distribución'
    )

    # Relación con centro de costos (usando string para evitar circular)
    centro_costo = models.ForeignKey(
        'CentroCostoModel',
        on_delete=models.PROTECT,
        related_name='distribuciones',
        verbose_name='Centro de Costos',
        help_text='Centro de costos al que se asigna el porcentaje'
    )

    # Valor de distribución
    porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name='Porcentaje',
        help_text='Porcentaje de asignación (0.00 a 100.00)'
    )

    # Control de estado
    activo = models.BooleanField(
        default=True,
        verbose_name='Activo',
        db_index=True,
        help_text='Indica si la distribución está activa'
    )

    # Auditoría
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de creación'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de actualización'
    )

    class Meta:
        verbose_name = 'Distribución de Centro de Costos'
        verbose_name_plural = 'Distribuciones de Centros de Costos'
        db_table = 'distribuciones_centros_costos'
        ordering = ['vigencia__anio', 'centro_costo__orden', 'centro_costo__codigo']
        unique_together = [['empresa', 'vigencia', 'centro_costo']]
        indexes = [
            models.Index(
                fields=['empresa', 'vigencia'],
                name='idx_dcc_emp_vig'
            ),
            models.Index(
                fields=['empresa', 'vigencia', 'activo'],
                name='idx_dcc_emp_vig_act'
            ),
            models.Index(
                fields=['centro_costo'],
                name='idx_dcc_cc'
            ),
        ]

    def __str__(self):
        return (
            f"{self.empresa.nombre} - V{self.vigencia.anio} - "
            f"{self.centro_costo.codigo} ({self.porcentaje}%)"
        )

    @property
    def clave_compuesta(self):
        """Retorna la clave única compuesta"""
        return f"{self.empresa.id}|{self.vigencia.anio}|{self.centro_costo.codigo}"

    def clean(self):
        """Validaciones personalizadas"""
        super().clean()

        # Validar rango de porcentaje
        if self.porcentaje < Decimal('0.00') or self.porcentaje > Decimal('100.00'):
            raise ValidationError({
                'porcentaje': 'El porcentaje debe estar entre 0.00 y 100.00'
            })

        # Validar que el centro de costos sea válido para el tipo de empresa
        # (si se requiere una validación más estricta en el futuro)

    def save(self, *args, **kwargs):
        """Override para ejecutar validaciones"""
        self.full_clean()
        super().save(*args, **kwargs)

    @classmethod
    def validar_suma_100(cls, empresa_id: int, vigencia_id: int, exclude_id: int = None):
        """
        Valida que la suma de porcentajes sea 100% para una empresa y vigencia

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal
            exclude_id: ID de registro a excluir (para actualizaciones)

        Raises:
            ValidationError: Si la suma no es 100%
        """
        queryset = cls.objects.filter(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id,
            activo=True
        )

        if exclude_id:
            queryset = queryset.exclude(id=exclude_id)

        suma = queryset.aggregate(
            total=models.Sum('porcentaje')
        )['total'] or Decimal('0.00')

        if suma != Decimal('100.00'):
            raise ValidationError(
                f'La suma de porcentajes debe ser 100.00%. '
                f'Actual: {suma:.2f}%'
            )

    @classmethod
    def obtener_por_empresa_vigencia(cls, empresa_id: int, vigencia_id: int):
        """
        Obtiene todas las distribuciones para una empresa y vigencia

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal

        Returns:
            QuerySet de DistribucionCentroCostosModel
        """
        return cls.objects.filter(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id,
            activo=True
        ).select_related('centro_costo').order_by(
            'centro_costo__orden',
            'centro_costo__codigo'
        )

    @classmethod
    def obtener_suma_porcentajes(cls, empresa_id: int, vigencia_id: int) -> Decimal:
        """
        Obtiene la suma de porcentajes para una empresa y vigencia

        Args:
            empresa_id: ID de la empresa
            vigencia_id: ID de la vigencia fiscal

        Returns:
            Decimal: Suma de porcentajes
        """
        result = cls.objects.filter(
            empresa_id=empresa_id,
            vigencia_id=vigencia_id,
            activo=True
        ).aggregate(total=models.Sum('porcentaje'))

        return result['total'] or Decimal('0.00')
