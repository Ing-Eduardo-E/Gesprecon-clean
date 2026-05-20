"""
Modelo RPNominaMensual - RP Mensual Global para Nómina
Modelo complementario para el sistema presupuestal de nómina
Implementa RPs mensuales globales (2 por mes: salarios + aportes)
"""
from decimal import Decimal

from apps.comun.models import Empresa
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class TipoRPMensual(models.TextChoices):
    """
    Tipos de RP Mensual de Nómina

    - SALARIOS: Pagos netos a empleados (servicios personales 2-1-01)
    - APORTES: Planillas PILA (salud, pensión, riesgos, parafiscales)
    """
    SALARIOS = 'salarios', 'Salarios Netos (Pagos a Empleados)'
    APORTES = 'aportes', 'Aportes Patronales (PILA)'


class EstadoRPMensual(models.TextChoices):
    """
    Estados de un RP Mensual de Nómina

    - ELABORADO: Propuesta o borrador de RP
    - REGISTRADO: RP oficial registrado
    - ANULADO: RP anulado por error o cambio
    - LIQUIDADO: RP totalmente liquidado (todos los PPs creados)
    """
    ELABORADO = 'elaborado', 'Elaborado'
    REGISTRADO = 'registrado', 'Registrado'
    ANULADO = 'anulado', 'Anulado'
    LIQUIDADO = 'liquidado', 'Liquidado'


class RPNominaMensual(models.Model):
    """
    RP Mensual Global para Nómina - Registro Presupuestal Mensual

    Implementa 2 RPs por período de nómina:
    1. RP de Salarios: Pago neto a empleados (150 PPs individuales)
    2. RP de Aportes: Planillas PILA (3 RPs: salud, pensión, riesgos)

    Características:
    - Vinculado a un CDP Anual específico
    - Consumen saldo del CDP
    - Distribución por centros de costos (para EICE)
    - Registro de liquidación individual por empleado (PPs)
    - Control de ejecución vs. lo presupuestado

    Flujo:
    1. Aprobar nómina del período
    2. Sistema crea RPs automáticamente (ELABORADO)
    3. Sistema expide RPs oficiales (REGISTRADO)
    4. Sistema crea PPs individuales (por empleado)
    5. RP pasa a LIQUIDADO cuando todos los PPs están creados
    6. RP puede anularse si hay error (ANULADO)
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='rps_nomina_mensuales',
        verbose_name='Empresa',
        help_text='Empresa propietaria del RP'
    )

    cdp_anual = models.ForeignKey(
        'nomina.CDPNominaAnual',
        on_delete=models.PROTECT,  # PROTECT para evitar borrar CDP con RPs asociados
        related_name='rps_mensuales',
        verbose_name='CDP Anual',
        help_text='CDP anual de donde se toma el saldo'
    )

    periodo_nomina = models.ForeignKey(
        'nomina.PeriodoNomina',
        on_delete=models.CASCADE,
        related_name='rps_mensuales',
        verbose_name='Período de Nómina',
        help_text='Período de nómina asociado'
    )

    # ========================================
    # IDENTIFICACIÓN DEL RP
    # ========================================
    anio = models.IntegerField(
        verbose_name='Año',
        help_text='Año fiscal del RP'
    )

    mes = models.IntegerField(
        verbose_name='Mes',
        help_text='Mes del RP (1-12)'
    )

    tipo_rp = models.CharField(
        max_length=20,
        choices=TipoRPMensual.choices,
        verbose_name='Tipo de RP',
        help_text='Tipo de RP mensual'
    )

    codigo = models.CharField(
        max_length=50,
        db_index=True,
        unique=True,
        verbose_name='Código',
        help_text='Código único del RP (ej: RP-2025-01-SALARIOS-001)'
    )

    fecha_registro = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Registro',
        help_text='Fecha oficial de registro del RP'
    )

    # ========================================
    # VALORES DEL RP
    # ========================================
    valor_mensual = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name='Valor Mensual',
        help_text='Valor total del RP mensual'
    )

    valor_liquidado = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Liquidado',
        help_text='Valor total liquidado (suma de PPs)'
    )

    # ========================================
    # DISTRIBUCIÓN POR CENTROS DE COSTOS
    # ========================================
    distribucion_centros_costos = models.JSONField(
        default=dict,
        verbose_name='Distribución por Centros de Costos',
        help_text=(
            'Distribución del valor por centros de costos. '
            'Formato: {"ADMINISTRATIVO": 50000000, "ACUEDUCTO": 16666667, ...}'
        )
    )

    # ========================================
    # DETALLE DE CONCEPTOS (Para RP de APORTES)
    # ========================================
    # Solo aplicable a RP de APORTES (PILA)
    detalle_aportes = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Detalle de Aportes',
        help_text=(
            'Desglose de aportes patronales por concepto. '
            'Formato: {"salud": 17777778, "pension": 25000000, '
            '"riesgos": 10444444, "caja_compensacion": 0, "sena": 0, "icbf": 0}'
        )
    )

    # ========================================
    # EJECUCIÓN DEL RP
    # ========================================
    num_empleados = models.IntegerField(
        default=0,
        verbose_name='Número de Empleados',
        help_text='Cantidad de empleados en este RP'
    )

    # ========================================
    # ESTADO Y CONTROL
    # ========================================
    anulado = models.BooleanField(
        default=False,
        verbose_name='Anulado',
        help_text='Indica si el RP está anulado'
    )

    estado = models.CharField(
        max_length=15,
        choices=EstadoRPMensual.choices,
        default=EstadoRPMensual.ELABORADO,
        verbose_name='Estado',
        help_text='Estado actual del RP'
    )

    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones',
        help_text='Observaciones generales del RP'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rps_nomina_creados',
        verbose_name='Creado Por',
        help_text='Usuario que creó el RP'
    )

    modificado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rps_nomina_modificados',
        verbose_name='Modificado Por',
        help_text='Usuario que modificó el RP por última vez'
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
        verbose_name = 'RP Mensual de Nómina'
        verbose_name_plural = 'RPs Mensuales de Nómina'
        db_table = 'rps_nomina_mensuales'
        ordering = ['-anio', '-mes', 'tipo_rp']

        # Constraints
        unique_together = [('empresa', 'periodo_nomina', 'tipo_rp')]

        # Índices
        indexes = [
            models.Index(fields=['empresa', 'periodo_nomina'], name='rp_nom_emp_per_idx'),
            models.Index(fields=['cdp_anual'], name='rp_nom_cdp_idx'),
            models.Index(fields=['estado'], name='rp_nom_est_idx'),
            models.Index(fields=['anio', 'mes'], name='rp_nom_an_mes_idx'),
            models.Index(fields=['codigo'], name='rp_nom_cod_idx'),
        ]

        # Validaciones
        constraints = [
            models.CheckConstraint(
                check=Q(valor_mensual__gte=0) & Q(valor_liquidado__gte=0),
                name='rp_nom_val_no_neg'
            ),
            models.CheckConstraint(
                check=Q(mes__gte=1) & Q(mes__lte=12),
                name='rp_nom_mes_val'
            ),
            models.CheckConstraint(
                check=Q(num_empleados__gte=0),
                name='rp_nom_emp_no_neg'
            ),
        ]

    def __str__(self):
        estado_display = self.get_estado_display()
        tipo_display = self.get_tipo_rp_display()
        return f'RP {self.codigo} - {tipo_display} - {estado_display}'

    # ========================================
    # PROPIEDADES CALCULADAS
    # ========================================

    @property
    def saldo_por_liquidar(self) -> Decimal:
        """
        Saldo por liquidar del RP

        Returns:
            Decimal: Valor pendiente de liquidar (para PPs).
            Se usa Decimal (no float) para preservar precisión contable
            requerida por NICSP/CGN.
        """
        return (Decimal(self.valor_mensual) - Decimal(self.valor_liquidado)).quantize(Decimal('0.01'))

    @property
    def esta_completamente_liquidado(self) -> bool:
        """Indica si el RP está completamente liquidado"""
        return self.valor_liquidado >= self.valor_mensual

    @property
    def esta_registrado(self) -> bool:
        """Indica si el RP está registrado"""
        return self.estado == EstadoRPMensual.REGISTRADO

    @property
    def esta_anulado(self) -> bool:
        """Indica si el RP está anulado"""
        return self.estado == EstadoRPMensual.ANULADO

    # ========================================
    # MÉTODOS DE NEGOCIO
    # ========================================

    def registrar(self, usuario) -> None:
        """
        Registra el RP oficialmente

        Args:
            usuario: Usuario que registra el RP

        Raises:
            ValidationError: Si el RP no está en estado ELABORADO
        """
        if self.estado != EstadoRPMensual.ELABORADO:
            raise ValidationError({
                'estado': f'Solo se pueden registrar RPs en estado {EstadoRPMensual.ELABORADO}. '
                          f'Estado actual: {self.get_estado_display()}'
            })

        from apps.comun.utils.timezone_utils import get_colombia_date_today
        self.estado = EstadoRPMensual.REGISTRADO
        self.fecha_registro = get_colombia_date_today()
        self.modificado_por = usuario
        self.save()

    def anular(self, usuario, motivo: str) -> None:
        """
        Anula el RP

        Args:
            usuario: Usuario que anula el RP
            motivo: Motivo de anulación

        Raises:
            ValidationError: Si el RP tiene liquidación (PPs creados)
        """
        if self.valor_liquidado > 0:
            raise ValidationError({
                'estado': 'No se puede anular un RP con liquidación (valor_liquidado > 0). '
                          'Debe anular primero los PPs asociados.'
            })

        self.estado = EstadoRPMensual.ANULADO
        self.anulado = True
        self.observaciones = f'ANULADO: {motivo}\n{self.observaciones or ""}'
        self.modificado_por = usuario
        self.save()

    def actualizar_liquidacion(self, valor_liquidado: float) -> None:
        """
        Actualiza el valor liquidado del RP

        Args:
            valor_liquidado: Nuevo valor liquidado
        """
        self.valor_liquidado = valor_liquidado
        self.estado = EstadoRPMensual.LIQUIDADO
        self.save()

    def actualizar_num_empleados(self, num_empleados: int) -> None:
        """
        Actualiza el número de empleados del RP

        Args:
            num_empleados: Número de empleados
        """
        self.num_empleados = num_empleados
        self.save()

    def validar_contra_cdp(self) -> None:
        """
        Valida que el RP no exceda el saldo del CDP

        Raises:
            ValidationError: Si el saldo del CDP es insuficiente
        """
        if not self.cdp_anual:
            raise ValidationError({
                'cdp_anual': 'El RP debe estar vinculado a un CDP Anual'
            })

        self.cdp_anual.validar_disponibilidad_para_rp(self.valor_mensual)

    def calcular_detalle_aportes_desde_nomina(self, nomina_periodo) -> dict:
        """
        Calcula el detalle de aportes patronales desde un período de nómina

        Args:
            nomina_periodo: PeriodoNomina con nómina calculada

        Returns:
            dict: Detalle de aportes por concepto
        """
        # Extraer aportes del período de nómina
        # Esto se completará cuando tengamos acceso a los campos específicos
        # Por ahora, retornamos un dict vacío como placeholder
        return {
            'salud': 0,
            'pension': 0,
            'riesgos': 0,
            'caja_compensacion': 0,
            'sena': 0,
            'icbf': 0
        }

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar valor mensual positivo
        if self.valor_mensual <= 0:
            raise ValidationError({
                'valor_mensual': 'El valor mensual del RP debe ser mayor que 0'
            })

        # Validar que valor_liquidado no exceda valor_mensual
        if self.valor_liquidado > self.valor_mensual:
            raise ValidationError({
                'valor_liquidado': 'El valor liquidado no puede exceder el valor mensual del RP'
            })

        # Validar detalle de aportes si es RP de APORTES
        if self.tipo_rp == TipoRPMensual.APORTES and self.detalle_aportes:
            suma_detalle = sum(self.detalle_aportes.values())
            # Permitir diferencia del 0.1% por redondeo
            if abs(suma_detalle - float(self.valor_mensual)) > (self.valor_mensual * 0.001):
                raise ValidationError({
                    'detalle_aportes': (
                        f'La suma del detalle de aportes ({suma_detalle:.2f}) '
                        f'no coincide con el valor mensual ({self.valor_mensual:.2f})'
                    )
                })

        # Validar distribución por centros de costos
        if self.distribucion_centros_costos:
            suma_distribucion = sum(self.distribucion_centros_costos.values())
            # Permitir diferencia del 0.1% por redondeo
            if abs(suma_distribucion - float(self.valor_mensual)) > (self.valor_mensual * 0.001):
                raise ValidationError({
                    'distribucion_centros_costos': (
                        f'La suma de la distribución por centros de costos ({suma_distribucion:.2f}) '
                        f'no coincide con el valor mensual ({self.valor_mensual:.2f})'
                    )
                })
