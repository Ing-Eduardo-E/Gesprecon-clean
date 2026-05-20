"""
Modelo CDPNominaAnual - CDP Anual para Nómina
Modelo complementario para el sistema presupuestal de nómina
Implementa CDPs anuales (2 por año) para salarios y aportes patronales
"""
from apps.comun.models import Empresa, VigenciaFiscal
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class TipoApropiacionCDP(models.TextChoices):
    """
    Tipos de apropiación para CDPs anuales de nómina

    Salarios y jornales: Servicios Personales (2-1-01)
    Aportes patronales: Contribuciones a Nómina (2-1-03)
    """
    SALARIOS_JORNALES = 'salarios_jornales', 'Salarios y Jornales (2-1-01)'
    APORTES_PATRONALES = 'aportes_patronales', 'Aportes Patronales (2-1-03)'


class EstadoCDPAnual(models.TextChoices):
    """
    Estados de un CDP Anual de Nómina

    - ELABORADO: Propuesta o borrador de CDP
    - EXPEDIDO: CDP oficial emitido (cuando se crea primer RP)
    - AJUSTADO: CDP ajustado (adición o reducción)
    - ANULADO: CDP anulado por error o cambio
    - EXPIRADO: CDP vencido (final de vigencia sin usar todo el saldo)
    """
    ELABORADO = 'elaborado', 'Elaborado'
    EXPEDIDO = 'expedido', 'Expedido'
    AJUSTADO = 'ajustado', 'Ajustado'
    ANULADO = 'anulado', 'Anulado'
    EXPIRADO = 'expirado', 'Expirado'


class CDPNominaAnual(models.Model):
    """
    CDP Anual para Nómina - Certificado de Disponibilidad Presupuestal Anual

    Implementa 2 CDPs por vigencia para nómina:
    1. Salarios y Jornales (Servicios Personales 2-1-01)
    2. Aportes Patronales (Contribuciones a Nómina 2-1-03)

    Características:
    - Valor anual calculado automáticamente
    - Saldo disponible para RPs mensuales
    - Distribución por centros de costos (para EICE con 4 centros)
    - Registro de ajustes (adiciones/reducciones)
    - Control de ejecución presupuestal

    Flujo:
    1. Generar propuesta de CDP (ELABORADO)
    2. Aprobar y expedir CDP (EXPEDIDO)
    3. Crear RPs mensuales que consumen saldo
    4. Ajustar CDP si es necesario (AJUSTADO)
    5. Anular o expirar si aplica (ANULADO/EXPIRADO)
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='cdps_nomina_anuales',
        verbose_name='Empresa',
        help_text='Empresa propietaria del CDP'
    )

    vigencia = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.CASCADE,
        related_name='cdps_nomina_anuales',
        verbose_name='Vigencia Fiscal',
        help_text='Vigencia fiscal asociada'
    )

    # ========================================
    # IDENTIFICACIÓN DEL CDP
    # ========================================
    anio = models.IntegerField(
        verbose_name='Año',
        help_text='Año fiscal del CDP'
    )

    tipo_apropiacion = models.CharField(
        max_length=30,
        choices=TipoApropiacionCDP.choices,
        verbose_name='Tipo de Apropiación',
        help_text='Tipo de apropiación presupuestal'
    )

    codigo = models.CharField(
        max_length=50,
        db_index=True,
        unique=True,
        verbose_name='Código',
        help_text='Código único del CDP (ej: CDP-2025-SALARIOS-001)'
    )

    fecha_elaboracion = models.DateField(
        verbose_name='Fecha de Elaboración',
        help_text='Fecha de creación del CDP'
    )

    fecha_expedicion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Expedición',
        help_text='Fecha oficial de expedición del CDP'
    )

    # ========================================
    # VALORES DEL CDP
    # ========================================
    valor_inicial = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name='Valor Inicial',
        help_text='Valor original del CDP'
    )

    valor_adiciones = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Adiciones',
        help_text='Total de adiciones al CDP'
    )

    valor_reducciones = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Reducciones',
        help_text='Total de reducciones al CDP'
    )

    valor_total = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name='Valor Total',
        help_text='Valor total del CDP (inicial + adiciones - reducciones)'
    )

    # ========================================
    # DISTRIBUCIÓN POR CENTROS DE COSTOS
    # ========================================
    # Para EICE con 4 centros: Administrativo, Acueducto, Alcantarillado, Aseo
    distribucion_centros_costos = models.JSONField(
        default=dict,
        verbose_name='Distribución por Centros de Costos',
        help_text=(
            'Distribución del valor por centros de costos. '
            'Formato: {"ADMINISTRATIVO": 600000000, "ACUEDUCTO": 200000000, ...}'
        )
    )

    # ========================================
    # EJECUCIÓN DEL CDP
    # ========================================
    valor_ejecutado = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Ejecutado',
        help_text='Valor total ejecutado (suma de RPs)'
    )

    # ========================================
    # ESTADO Y CONTROL
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoCDPAnual.choices,
        default=EstadoCDPAnual.ELABORADO,
        verbose_name='Estado',
        help_text='Estado actual del CDP'
    )

    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones',
        help_text='Observaciones generales del CDP'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cdps_nomina_creados',
        verbose_name='Creado Por',
        help_text='Usuario que creó el CDP'
    )

    modificado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cdps_nomina_modificados',
        verbose_name='Modificado Por',
        help_text='Usuario que modificó el CDP por última vez'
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
        verbose_name = 'CDP Anual de Nómina'
        verbose_name_plural = 'CDPs Anuales de Nómina'
        db_table = 'cdps_nomina_anuales'
        ordering = ['-anio', '-tipo_apropiacion']

        # Constraints
        unique_together = [('empresa', 'vigencia', 'anio', 'tipo_apropiacion')]

        # Índices
        indexes = [
            models.Index(fields=['empresa', 'vigencia', 'anio'], name='cdp_nom_emp_vig_idx'),
            models.Index(fields=['estado'], name='cdp_nom_est_idx'),
            models.Index(fields=['codigo'], name='cdp_nom_cod_idx'),
        ]

        # Validaciones
        constraints = [
            models.CheckConstraint(
                check=Q(valor_inicial__gte=0) & Q(valor_total__gte=0) & Q(valor_ejecutado__gte=0),
                name='cdp_nom_val_no_neg'
            ),
            models.CheckConstraint(
                check=Q(valor_ejecutado__lte=F('valor_total')),
                name='cdp_nom_ejec_no_exc'
            ),
        ]

    def __str__(self):
        estado_display = self.get_estado_display()
        return f'CDP {self.codigo} - {self.get_tipo_apropiacion_display()} - {estado_display}'

    # ========================================
    # PROPIEDADES CALCULADAS
    # ========================================

    @property
    def saldo_disponible(self) -> float:
        """
        Saldo disponible en el CDP

        Returns:
            float: Valor disponible para RPs mensuales
        """
        return float(self.valor_total) - float(self.valor_ejecutado)

    @property
    def porcentaje_ejecutado(self) -> float:
        """
        Porcentaje de ejecución del CDP

        Returns:
            float: Porcentaje ejecutado (0-100)
        """
        if self.valor_total == 0:
            return 0.0
        return (self.valor_ejecutado / self.valor_total) * 100

    @property
    def esta_expedido(self) -> bool:
        """Indica si el CDP está expedido"""
        return self.estado == EstadoCDPAnual.EXPEDIDO

    @property
    def esta_elaborado(self) -> bool:
        """Indica si el CDP está en estado elaborado"""
        return self.estado == EstadoCDPAnual.ELABORADO

    @property
    def tiene_saldo_disponible(self) -> bool:
        """Indica si el CDP tiene saldo disponible"""
        return self.saldo_disponible > 0

    # ========================================
    # MÉTODOS DE NEGOCIO
    # ========================================

    def calcular_valor_total(self) -> None:
        """
        Calcula el valor total del CDP (inicial + adiciones - reducciones)
        """
        self.valor_total = self.valor_inicial + self.valor_adiciones - self.valor_reducciones

    def expedir(self, usuario) -> None:
        """
        Expide el CDP oficialmente

        Args:
            usuario: Usuario que expide el CDP

        Raises:
            ValidationError: Si el CDP no está en estado ELABORADO
        """
        if self.estado != EstadoCDPAnual.ELABORADO:
            raise ValidationError({
                'estado': f'Solo se pueden expedir CDPs en estado {EstadoCDPAnual.ELABORADO}. '
                          f'Estado actual: {self.get_estado_display()}'
            })

        from apps.comun.utils.timezone_utils import get_colombia_date_today
        self.estado = EstadoCDPAnual.EXPEDIDO
        self.fecha_expedicion = get_colombia_date_today()
        self.modificado_por = usuario
        self.save()

    def anular(self, usuario, motivo: str) -> None:
        """
        Anula el CDP

        Args:
            usuario: Usuario que anula el CDP
            motivo: Motivo de anulación

        Raises:
            ValidationError: Si el CDP tiene ejecución (RPs creados)
        """
        if self.valor_ejecutado > 0:
            raise ValidationError({
                'estado': 'No se puede anular un CDP con ejecución (valor_ejecutado > 0). '
                          'Debe anular primero los RPs asociados.'
            })

        self.estado = EstadoCDPAnual.ANULADO
        self.observaciones = f'ANULADO: {motivo}\n{self.observaciones or ""}'
        self.modificado_por = usuario
        self.save()

    def agregar_ajuste(self, valor: float, tipo: str, usuario) -> None:
        """
        Agrega un ajuste (adición o reducción) al CDP

        Args:
            valor: Valor del ajuste (positivo para adición, negativo para reducción)
            tipo: Tipo de ajuste ('adicion' o 'reduccion')
            usuario: Usuario que realiza el ajuste

        Raises:
            ValidationError: Si el valor no es válido
        """
        if valor <= 0:
            raise ValidationError({
                'valor': 'El valor del ajuste debe ser mayor que 0'
            })

        if tipo == 'adicion':
            self.valor_adiciones += valor
        elif tipo == 'reduccion':
            # Validar que no reduzca más de lo ejecutado
            nuevo_valor_total = self.valor_inicial + self.valor_adiciones - (self.valor_reducciones + valor)
            if nuevo_valor_total < self.valor_ejecutado:
                raise ValidationError({
                    'valor': f'La reducción ({valor}) dejaría el valor total ({nuevo_valor_total}) '
                              f'menor que el valor ejecutado ({self.valor_ejecutado}). '
                              f'Reducción máxima permitida: {self.valor_inicial + self.valor_adiciones - self.valor_ejecutado - self.valor_reducciones}'
                })
            self.valor_reducciones += valor
        else:
            raise ValidationError({'tipo': f'Tipo de ajuste inválido: {tipo}. Debe ser "adicion" o "reduccion"'})

        self.calcular_valor_total()
        self.estado = EstadoCDPAnual.AJUSTADO
        self.modificado_por = usuario
        self.save()

    def validar_disponibilidad_para_rp(self, valor_rp: float) -> None:
        """
        Valida si el CDP tiene saldo suficiente para un RP

        Args:
            valor_rp: Valor del RP a crear

        Raises:
            ValidationError: Si no hay saldo suficiente
        """
        saldo = self.saldo_disponible
        if valor_rp > saldo:
            raise ValidationError({
                'valor': f'Saldo insuficiente en CDP {self.codigo}. '
                          f'Saldo disponible: ${saldo:,.2f}, '
                          f'Valor requerido: ${valor_rp:,.2f}'
            })

    def actualizar_ejecucion(self, valor_ejecutado: float) -> None:
        """
        Actualiza el valor ejecutado del CDP

        Args:
            valor_ejecutado: Nuevo valor ejecutado
        """
        self.valor_ejecutado = valor_ejecutado
        self.save()

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar valor total positivo
        if self.valor_total <= 0:
            raise ValidationError({
                'valor_total': 'El valor total del CDP debe ser mayor que 0'
            })

        # Validar que valor_ejecutado no exceda valor_total
        if self.valor_ejecutado > self.valor_total:
            raise ValidationError({
                'valor_ejecutado': 'El valor ejecutado no puede exceder el valor total del CDP'
            })

        # Validar que adiciones y reducciones no sean negativos
        if self.valor_adiciones < 0:
            raise ValidationError({
                'valor_adiciones': 'El valor de adiciones no puede ser negativo'
            })

        if self.valor_reducciones < 0:
            raise ValidationError({
                'valor_reducciones': 'El valor de reducciones no puede ser negativo'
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
