from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.comun.models import Empresa


class EstadoPeriodo(models.TextChoices):
    ABIERTO = 'ABIERTO', 'Abierto'
    PRELIQUIDADO = 'PRELIQUIDADO', 'Preliquidado'
    LIQUIDADO = 'LIQUIDADO', 'Liquidado'
    CERRADO = 'CERRADO', 'Cerrado'


class PeriodoFacturacion(models.Model):
    """
    Gestión de periodos de facturación de servicios públicos.

    Relacionado con vigencia fiscal y versionado de tarifas.
    Permite facturación en periodo vencido según normativa colombiana.
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='periodos_facturacion'
    )
    vigencia = models.ForeignKey(
        'comun.VigenciaFiscal',
        on_delete=models.PROTECT,
        related_name='periodos_facturacion'
    )

    # Identificación del periodo
    codigo = models.CharField(
        max_length=20,
        unique=True,
        help_text="Código del periodo (ej: 2025-01, 2025-02)"
    )
    nombre = models.CharField(
        max_length=100,
        help_text="Nombre descriptivo (ej: Enero 2025)"
    )

    # Fechas del periodo
    periodo_consumo_inicio = models.DateField(
        help_text="Inicio del periodo de consumo a facturar"
    )
    periodo_consumo_fin = models.DateField(
        help_text="Fin del periodo de consumo a facturar"
    )
    fecha_facturacion = models.DateField(
        help_text="Fecha de emisión de facturas (periodo vencido)"
    )
    fecha_vencimiento = models.DateField(
        help_text="Fecha límite de pago (mínimo 5 días después de emisión)"
    )

    # Estado
    estado = models.CharField(
        max_length=20,
        choices=EstadoPeriodo.choices,
        default=EstadoPeriodo.ABIERTO
    )

    # Snapshot de tarifas (versión utilizada)
    parametros_facturacion = models.ForeignKey(
        'ParametrosFacturacion',
        on_delete=models.PROTECT,
        related_name='periodos_uso',
        help_text="Versión de parámetros usada para este periodo"
    )

    # Estadísticas del periodo
    total_suscriptores = models.IntegerField(
        default=0,
        help_text="Total de suscriptores facturados"
    )
    total_preliquidado = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Monto total preliquidado"
    )
    total_liquidado = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Monto total liquidado definitivamente"
    )
    total_recaudado = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Monto total recaudado"
    )

    # Auditoría - Creación
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        related_name='periodos_creados'
    )

    # Auditoría - Preliquidación
    fecha_preliquidacion = models.DateField(null=True, blank=True)
    preliquidado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='periodos_preliquidados'
    )

    # Auditoría - Liquidación
    fecha_liquidacion = models.DateField(null=True, blank=True)
    liquidado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='periodos_liquidados'
    )

    # Auditoría - Cierre
    fecha_cierre = models.DateField(null=True, blank=True)
    cerrado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='periodos_cerrados'
    )

    class Meta:
        db_table = 'comercial_periodo_facturacion'
        verbose_name = 'Periodo de Facturación'
        verbose_name_plural = 'Periodos de Facturación'
        unique_together = [['empresa', 'codigo']]
        ordering = ['-periodo_consumo_inicio']
        indexes = [
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['codigo']),
            models.Index(fields=['periodo_consumo_inicio', 'periodo_consumo_fin']),
        ]

    def __str__(self):
        return f"{self.nombre} - {self.empresa.nombre}"

    def clean(self):
        super().clean()

        # Validar fechas
        if self.periodo_consumo_fin <= self.periodo_consumo_inicio:
            raise ValidationError({
                'periodo_consumo_fin': 'Debe ser posterior a la fecha de inicio'
            })

        # Validar fecha vencimiento (mínimo 5 días después de facturación)
        if self.fecha_vencimiento:
            dias_diferencia = (self.fecha_vencimiento - self.fecha_facturacion).days
            if dias_diferencia < 5:
                raise ValidationError({
                    'fecha_vencimiento': 'Debe ser al menos 5 días después de la fecha de facturación (normativa colombiana)'
                })

        # Validar regla de 5 meses (CRA)
        if self.fecha_facturacion:
            meses_diferencia = (self.fecha_facturacion.year - self.periodo_consumo_fin.year) * 12
            meses_diferencia += self.fecha_facturacion.month - self.periodo_consumo_fin.month

            if meses_diferencia > 5:
                raise ValidationError({
                    'fecha_facturacion': 'No se puede facturar consumos de más de 5 meses atrás (CRA regulación)'
                })

    def preliquidar(self, usuario):
        """
        Genera preliquidaciones masivas para el periodo.

        Args:
            usuario: Usuario que ejecuta la preliquidación

        Returns:
            dict: Resultado con total, exitosos, errores, monto_total
        """
        if self.estado != EstadoPeriodo.ABIERTO:
            raise ValidationError('El periodo ya fue preliquidado')

        # Importar servicio (lazy import para evitar circular dependency)
        from apps.comercial.services.preliquidacion_service import PreliquidacionService

        service = PreliquidacionService(self, usuario)
        resultado = service.generar_preliquidaciones()

        # Actualizar estado del periodo
        self.estado = EstadoPeriodo.PRELIQUIDADO
        self.fecha_preliquidacion = timezone.now().date()
        self.preliquidado_por = usuario
        self.total_suscriptores = resultado['total']
        self.total_preliquidado = resultado['monto_total']
        self.save()

        return resultado

    def liquidar_masivo(self, usuario, factura_ids=None):
        """
        Liquida preliquidaciones aprobadas del periodo.

        Args:
            usuario: Usuario que ejecuta la liquidación
            factura_ids: Lista de IDs de facturas a liquidar. Si es None, liquida todas.

        Returns:
            dict: Resultado con total, exitosos, errores, monto_total
        """
        if self.estado not in [EstadoPeriodo.PRELIQUIDADO, EstadoPeriodo.LIQUIDADO]:
            raise ValidationError('Debe preliquidar antes de liquidar')

        # Importar servicio (lazy import)
        from apps.comercial.services.liquidacion_service import LiquidacionService

        service = LiquidacionService(self, usuario)
        resultado = service.liquidar_facturas(factura_ids)

        # Actualizar estado del periodo
        self.estado = EstadoPeriodo.LIQUIDADO
        self.fecha_liquidacion = timezone.now().date()
        self.liquidado_por = usuario
        self.total_liquidado = resultado['monto_total']
        self.save()

        return resultado

    def cerrar(self, usuario):
        """
        Cierra el periodo de facturación.
        No permite más modificaciones.
        """
        if self.estado != EstadoPeriodo.LIQUIDADO:
            raise ValidationError('Debe liquidar el periodo antes de cerrarlo')

        self.estado = EstadoPeriodo.CERRADO
        self.fecha_cierre = timezone.now().date()
        self.cerrado_por = usuario
        self.save()

    @property
    def puede_preliquidar(self):
        """Indica si el periodo puede ser preliquidado"""
        return self.estado == EstadoPeriodo.ABIERTO

    @property
    def puede_liquidar(self):
        """Indica si el periodo puede ser liquidado"""
        return self.estado in [EstadoPeriodo.PRELIQUIDADO, EstadoPeriodo.LIQUIDADO]

    @property
    def esta_cerrado(self):
        """Indica si el periodo está cerrado"""
        return self.estado == EstadoPeriodo.CERRADO
