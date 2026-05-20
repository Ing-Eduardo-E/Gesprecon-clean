"""
Modelo AjusteCDP - Historial de Ajustes (Adiciones/Reducciones) al CDP Anual
Reemplaza el mecanismo directo de agregar_ajuste() en CDPNominaAnual con un
historial completo y trazable de cada movimiento de ajuste presupuestal.
"""
from apps.comun.models import Empresa
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class TipoAjusteCDP(models.TextChoices):
    """
    Tipo de movimiento sobre un CDP Anual.

    - ADICION: Incremento al valor total (crédito presupuestal)
    - REDUCCION: Disminución del valor total (contra-crédito)
    """
    ADICION = 'adicion', 'Adición Presupuestal'
    REDUCCION = 'reduccion', 'Reducción Presupuestal'


class EstadoAjusteCDP(models.TextChoices):
    """
    Flujo de aprobación de un ajuste.

    - SOLICITADO: Registrado, pendiente de aprobación
    - APROBADO: Aprobado por el responsable presupuestal
    - APLICADO: Reflejado en el CDP (valor_adiciones / valor_reducciones actualizado)
    - RECHAZADO: No aprobado, sin efecto en el CDP
    """
    SOLICITADO = 'solicitado', 'Solicitado'
    APROBADO = 'aprobado', 'Aprobado'
    APLICADO = 'aplicado', 'Aplicado'
    RECHAZADO = 'rechazado', 'Rechazado'


class AjusteCDP(models.Model):
    """
    Registro de adición o reducción al CDP Anual de Nómina

    Implementa el historial oficial de ajustes presupuestales,
    reemplazando la lógica directa del método agregar_ajuste() en el CDP.
    Cada ajuste pasa por un flujo de aprobación y deja trazabilidad completa.

    Reglas de negocio:
    - Solo CDPs en estado EXPEDIDO o AJUSTADO pueden recibir ajustes
    - Las reducciones no pueden dejar el saldo < valor_ejecutado
    - Un ajuste APLICADO actualiza valor_adiciones o valor_reducciones del CDP
    - Los ajustes RECHAZADOS no modifican el CDP
    - Un CDP con ajustes pasa al estado AJUSTADO

    Referencia normativa:
    - Decreto 111/1996, Art. 79: Adiciones al presupuesto
    - Decreto 111/1996, Art. 76: Contracreditos
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    cdp = models.ForeignKey(
        'nomina.CDPNominaAnual',
        on_delete=models.CASCADE,
        related_name='ajustes',
        verbose_name='CDP Anual',
        help_text='CDP Anual al que se aplica el ajuste'
    )

    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='ajustes_cdp_nomina',
        verbose_name='Empresa',
        help_text='Empresa propietaria del ajuste (redundante para filtros rápidos)'
    )

    # ========================================
    # CLASIFICACIÓN
    # ========================================
    tipo = models.CharField(
        max_length=10,
        choices=TipoAjusteCDP.choices,
        verbose_name='Tipo de Ajuste',
        help_text='Adición (incremento) o Reducción (disminución) al CDP'
    )

    estado = models.CharField(
        max_length=15,
        choices=EstadoAjusteCDP.choices,
        default=EstadoAjusteCDP.SOLICITADO,
        verbose_name='Estado',
        help_text='Estado de tramitación del ajuste'
    )

    # ========================================
    # VALORES Y JUSTIFICACIÓN
    # ========================================
    valor = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name='Valor del Ajuste',
        help_text='Valor absoluto del ajuste (siempre positivo)'
    )

    motivo = models.TextField(
        verbose_name='Motivo del Ajuste',
        help_text='Justificación del ajuste presupuestal (requerida)'
    )

    numero_resolucion = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Número de Resolución',
        help_text='Número del acto administrativo que autoriza el ajuste (si aplica)'
    )

    fecha_ajuste = models.DateField(
        verbose_name='Fecha del Ajuste',
        help_text='Fecha efectiva del ajuste presupuestal'
    )

    # ========================================
    # VALOR RESULTANTE (para auditoría)
    # ========================================
    valor_cdp_antes = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor CDP Antes del Ajuste',
        help_text='Snapshot del valor_total del CDP justo antes de aplicar el ajuste'
    )

    valor_cdp_despues = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor CDP Después del Ajuste',
        help_text='Snapshot del valor_total del CDP después de aplicar el ajuste'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    solicitado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ajustes_cdp_solicitados',
        verbose_name='Solicitado Por',
        help_text='Usuario que registró la solicitud de ajuste'
    )

    fecha_solicitud = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Solicitud'
    )

    aprobado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ajustes_cdp_aprobados',
        verbose_name='Aprobado Por',
        help_text='Usuario responsable presupuestal que aprobó el ajuste'
    )

    fecha_aprobacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Aprobación',
        help_text='Fecha y hora en que se aprobó el ajuste'
    )

    fecha_aplicacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Aplicación',
        help_text='Fecha y hora en que el ajuste fue reflejado en el CDP'
    )

    observaciones = models.TextField(
        blank=True,
        verbose_name='Observaciones',
        help_text='Notas adicionales del proceso de ajuste'
    )

    class Meta:
        verbose_name = 'Ajuste CDP Anual'
        verbose_name_plural = 'Ajustes CDP Anual'
        db_table = 'cdps_nomina_ajustes'
        ordering = ['-fecha_solicitud']

        indexes = [
            models.Index(fields=['cdp'], name='ajuste_cdp_cdp_idx'),
            models.Index(fields=['empresa'], name='ajuste_cdp_emp_idx'),
            models.Index(fields=['estado'], name='ajuste_cdp_est_idx'),
            models.Index(fields=['tipo'], name='ajuste_cdp_tipo_idx'),
            models.Index(fields=['fecha_ajuste'], name='ajuste_cdp_fecha_idx'),
        ]

        constraints = [
            models.CheckConstraint(
                check=Q(valor__gt=0),
                name='ajuste_cdp_val_positivo'
            ),
        ]

    # Stubs para que Pylance reconozca los métodos dinámicos de Django
    def get_tipo_display(self) -> str: ...  # type: ignore[override]
    def get_estado_display(self) -> str: ...  # type: ignore[override]

    def __str__(self):
        return (
            f'Ajuste {self.get_tipo_display()} CDP {self.cdp.codigo} - '
            f'${self.valor:,.2f} [{self.get_estado_display()}]'
        )

    # ========================================
    # PROPIEDADES
    # ========================================

    @property
    def esta_pendiente(self) -> bool:
        """True si el ajuste aún no ha sido aprobado ni rechazado."""
        return self.estado == EstadoAjusteCDP.SOLICITADO

    @property
    def esta_aplicado(self) -> bool:
        """True si el ajuste ya fue reflejado en el CDP."""
        return self.estado == EstadoAjusteCDP.APLICADO

    # ========================================
    # MÉTODOS DE NEGOCIO
    # ========================================

    def aprobar(self, usuario) -> None:
        """
        Aprueba el ajuste presupuestal.

        Args:
            usuario: Usuario responsable que aprueba

        Raises:
            ValidationError: Si el ajuste no está en estado SOLICITADO
        """
        from django.utils import timezone

        if self.estado != EstadoAjusteCDP.SOLICITADO:
            raise ValidationError({
                'estado': (
                    f'Solo se pueden aprobar ajustes en estado SOLICITADO. '
                    f'Estado actual: {self.get_estado_display()}'
                )
            })
        self.estado = EstadoAjusteCDP.APROBADO
        self.aprobado_por = usuario
        self.fecha_aprobacion = timezone.now()
        self.save()

    def aplicar(self, usuario) -> None:
        """
        Aplica el ajuste actualizado el CDP.
        Debe llamarse después de aprobar().

        Args:
            usuario: Usuario que ejecuta la aplicación

        Raises:
            ValidationError: Si el ajuste no está en estado APROBADO o si
                             una reducción dejaría el CDP sin saldo.
        """
        from django.utils import timezone

        if self.estado != EstadoAjusteCDP.APROBADO:
            raise ValidationError({
                'estado': (
                    'Solo se pueden aplicar ajustes en estado APROBADO. '
                    f'Estado actual: {self.get_estado_display()}'
                )
            })

        cdp = self.cdp

        # Validar que la reducción no deje el CDP sin saldo ejecutado
        if self.tipo == TipoAjusteCDP.REDUCCION:
            nuevo_total = cdp.valor_total - self.valor
            if nuevo_total < cdp.valor_ejecutado:
                raise ValidationError({
                    'valor': (
                        f'La reducción (${self.valor:,.2f}) dejaría el CDP con valor '
                        f'(${nuevo_total:,.2f}) menor que lo ya ejecutado '
                        f'(${cdp.valor_ejecutado:,.2f}).'
                    )
                })

        # Snapshot antes
        self.valor_cdp_antes = cdp.valor_total

        # Aplicar sobre el CDP
        cdp.agregar_ajuste(float(self.valor), self.tipo, usuario)

        # Snapshot después
        cdp.refresh_from_db()
        self.valor_cdp_despues = cdp.valor_total

        self.estado = EstadoAjusteCDP.APLICADO
        self.fecha_aplicacion = timezone.now()
        self.save()

    def rechazar(self, usuario, motivo_rechazo: str = '') -> None:
        """
        Rechaza el ajuste sin modificar el CDP.

        Args:
            usuario: Usuario que rechaza
            motivo_rechazo: Razón del rechazo

        Raises:
            ValidationError: Si el ajuste ya fue aplicado
        """
        if self.estado == EstadoAjusteCDP.APLICADO:
            raise ValidationError({
                'estado': 'No se puede rechazar un ajuste que ya fue aplicado.'
            })
        self.estado = EstadoAjusteCDP.RECHAZADO
        if motivo_rechazo:
            self.observaciones = f'RECHAZADO: {motivo_rechazo}\n{self.observaciones}'
        self.save()

    # ========================================
    # VALIDACIONES
    # ========================================

    def clean(self):
        """Valida campos obligatorios y lógica de negocio."""
        super().clean()
        if not self.motivo or not self.motivo.strip():
            raise ValidationError({
                'motivo': 'El motivo del ajuste es obligatorio.'
            })
        if self.valor is not None and self.valor <= 0:
            raise ValidationError({
                'valor': 'El valor del ajuste debe ser mayor que cero.'
            })
