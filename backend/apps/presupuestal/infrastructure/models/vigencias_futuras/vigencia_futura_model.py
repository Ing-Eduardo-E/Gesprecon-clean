"""
Modelos de Vigencias Futuras Presupuestales
Ley 819 de 2003 - Artículos 10 y 11
Decreto 111 de 1996

Una Vigencia Futura autoriza compromisos presupuestales que trascienden la
vigencia fiscal en curso. Debe contar con al menos el 15% de apropiación
en la vigencia actual. Si no se expide RP antes del 31 de diciembre,
la autorización caduca automáticamente.
"""
import logging
from decimal import Decimal
from datetime import date

from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.comun.models import Empresa
from apps.comun.models.vigencia_fiscal import VigenciaFiscal
from apps.autenticacion.models import Usuario
from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.domain.value_objects.estados_vigencia_futura import (
    TipoVigenciaFutura,
    EstadoVigenciaFutura,
    OrganismoAprobador,
)

logger = logging.getLogger(__name__)

PORCENTAJE_MINIMO_VIGENCIA_ACTUAL = Decimal('15.00')


class AutorizacionVigenciaFutura(models.Model):
    """
    Autorización de Vigencia Futura Presupuestal

    Permite comprometer recursos de vigencias fiscales futuras,
    garantizando al menos el 15% de apropiación en la vigencia actual.

    Flujo de estados:
    SOLICITADA → APROBADA → COMPROMETIDA → EJECUTADA
                           → CADUCADA (31 dic sin RP)
    SOLICITADA/APROBADA → ANULADA

    Reglas de negocio:
    - valor_vigencia_actual >= 15% de valor_total (Ley 819/2003 Art. 10)
    - ORDINARIA: solo aprueba CONFIS
    - EXCEPCIONAL: aprueba CONCEJO o JUNTA_DIRECTIVA
    - Caduca automáticamente el 31 dic si no tiene RP expedido
    - Número auto-generado: VF-YYYY-NNNN
    """

    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)

    # === MULTI-TENANT ===
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='vigencias_futuras',
        verbose_name='Empresa',
        db_index=True,
    )

    # === IDENTIFICACIÓN ===
    numero_autorizacion = models.CharField(
        max_length=20,
        verbose_name='Número de Autorización',
        help_text='Formato: VF-YYYY-NNNN (auto-generado)',
    )

    tipo = models.CharField(
        max_length=15,
        choices=TipoVigenciaFutura.choices,
        verbose_name='Tipo de Vigencia Futura',
    )

    estado = models.CharField(
        max_length=15,
        choices=EstadoVigenciaFutura.choices,
        default=EstadoVigenciaFutura.SOLICITADA,
        verbose_name='Estado',
        db_index=True,
    )

    organismo_aprobador = models.CharField(
        max_length=20,
        choices=OrganismoAprobador.choices,
        verbose_name='Organismo Aprobador',
    )

    # === VIGENCIA Y RUBRO ===
    vigencia_solicitud = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.PROTECT,
        related_name='vigencias_futuras',
        verbose_name='Vigencia Fiscal de Solicitud',
        help_text='Año fiscal en el que se solicita la autorización',
    )

    rubro = models.ForeignKey(
        RubroPresupuestal,
        on_delete=models.PROTECT,
        related_name='vigencias_futuras',
        verbose_name='Rubro Presupuestal',
    )

    # === DESCRIPCIÓN ===
    objeto = models.TextField(
        verbose_name='Objeto',
        help_text='Descripción del objeto de la vigencia futura',
    )

    justificacion = models.TextField(
        verbose_name='Justificación',
        help_text='Justificación legal y técnica de la vigencia futura',
    )

    # === VALORES ===
    valor_total = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor Total',
        help_text='Valor total de la autorización (vigencia actual + futuras)',
    )

    valor_vigencia_actual = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor Vigencia Actual',
        help_text='Monto apropiado en la vigencia actual (mín. 15% del total)',
    )

    # === FECHAS ===
    fecha_solicitud = models.DateField(
        verbose_name='Fecha de Solicitud',
    )

    fecha_aprobacion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Aprobación',
    )

    fecha_caducidad = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Caducidad',
        help_text='Fecha límite (31 dic de la vigencia de solicitud)',
    )

    # === APROBACIÓN ===
    numero_acto_aprobacion = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        verbose_name='Número Acto de Aprobación',
        help_text='Número del acuerdo/resolución de aprobación',
    )

    # === VÍNCULOS PRESUPUESTALES ===
    cdp_vinculado = models.ForeignKey(
        CertificadoDisponibilidadPresupuestal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='vigencias_futuras',
        verbose_name='CDP Vinculado',
    )

    rp_vinculado = models.ForeignKey(
        RegistroPresupuestal,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='vigencias_futuras',
        verbose_name='RP Vinculado',
    )

    # === USUARIOS ===
    solicitante = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='vf_solicitadas',
        verbose_name='Solicitante',
    )

    aprobador = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='vf_aprobadas',
        verbose_name='Aprobador',
    )

    anulado_por = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='vf_anuladas',
        verbose_name='Anulado por',
    )

    fecha_anulacion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Anulación',
    )

    justificacion_anulacion = models.TextField(
        blank=True,
        default='',
        verbose_name='Justificación de Anulación',
    )

    # === OBSERVACIONES ===
    observaciones = models.TextField(
        blank=True,
        default='',
        verbose_name='Observaciones',
    )

    # === TIMESTAMPS ===
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'presupuestal_autorizacion_vigencia_futura'
        verbose_name = 'Autorización de Vigencia Futura'
        verbose_name_plural = 'Autorizaciones de Vigencias Futuras'
        ordering = ['-fecha_solicitud', '-numero_autorizacion']
        constraints = [
            models.UniqueConstraint(
                fields=['empresa', 'numero_autorizacion'],
                name='uq_empresa_numero_autorizacion_vf',
            ),
        ]

    def __str__(self):
        return f"{self.numero_autorizacion} - {self.get_tipo_display()} ({self.get_estado_display()})"

    def clean(self):
        """Validaciones de negocio según Ley 819/2003"""
        errors = {}

        # Validar mínimo 15% en vigencia actual
        if self.valor_total and self.valor_vigencia_actual:
            porcentaje = (self.valor_vigencia_actual / self.valor_total) * Decimal('100')
            if porcentaje < PORCENTAJE_MINIMO_VIGENCIA_ACTUAL:
                errors['valor_vigencia_actual'] = (
                    f'El valor de la vigencia actual debe ser al menos el 15% del valor total. '
                    f'Porcentaje actual: {porcentaje:.2f}%'
                )

        # Validar organismo aprobador según tipo
        if self.tipo and self.organismo_aprobador:
            if self.tipo == TipoVigenciaFutura.ORDINARIA:
                if self.organismo_aprobador != OrganismoAprobador.CONFIS:
                    errors['organismo_aprobador'] = (
                        'Las vigencias futuras ordinarias solo pueden ser aprobadas por el CONFIS.'
                    )
            elif self.tipo == TipoVigenciaFutura.EXCEPCIONAL:
                if self.organismo_aprobador == OrganismoAprobador.CONFIS:
                    errors['organismo_aprobador'] = (
                        'Las vigencias futuras excepcionales deben ser aprobadas por el '
                        'Concejo Municipal/Asamblea o la Junta Directiva (EICE).'
                    )

        # Validar que la vigencia no esté cerrada
        if self.vigencia_solicitud_id:
            try:
                vigencia = self.vigencia_solicitud
                if hasattr(vigencia, 'cerrada') and vigencia.cerrada:
                    errors['vigencia_solicitud'] = (
                        'No se pueden crear vigencias futuras en una vigencia fiscal cerrada.'
                    )
            except VigenciaFiscal.DoesNotExist:
                pass

        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        # Auto-generar número de autorización
        if not self.numero_autorizacion:
            self.numero_autorizacion = self._generar_numero()

        # Auto-establecer fecha de caducidad (31 dic de la vigencia de solicitud)
        if not self.fecha_caducidad and self.vigencia_solicitud_id:
            try:
                anio = self.vigencia_solicitud.anio
                self.fecha_caducidad = date(anio, 12, 31)
            except (AttributeError, ValueError):
                pass

        self.full_clean()
        super().save(*args, **kwargs)

    def _generar_numero(self):
        """Genera número auto-incremental VF-YYYY-NNNN"""
        anio = self.vigencia_solicitud.anio if self.vigencia_solicitud_id else timezone.now().year
        ultimo = AutorizacionVigenciaFutura.objects.filter(
            empresa=self.empresa,
            numero_autorizacion__startswith=f'VF-{anio}-',
        ).order_by('-numero_autorizacion').first()

        if ultimo:
            try:
                ultimo_num = int(ultimo.numero_autorizacion.split('-')[-1])
                siguiente = ultimo_num + 1
            except (ValueError, IndexError):
                siguiente = 1
        else:
            siguiente = 1

        return f'VF-{anio}-{siguiente:04d}'

    # === PROPIEDADES ===

    @property
    def porcentaje_vigencia_actual(self):
        """Porcentaje del valor total asignado a la vigencia actual"""
        if self.valor_total and self.valor_total > 0:
            return (self.valor_vigencia_actual / self.valor_total) * Decimal('100')
        return Decimal('0')

    @property
    def valor_vigencias_futuras(self):
        """Suma del valor asignado a vigencias futuras"""
        return self.valor_total - self.valor_vigencia_actual

    @property
    def esta_caducada(self):
        """Verifica si la autorización ha caducado (pasó el 31 dic sin RP)"""
        if self.estado == EstadoVigenciaFutura.APROBADA and self.fecha_caducidad:
            return date.today() > self.fecha_caducidad
        return False

    # === TRANSICIONES DE ESTADO ===

    def aprobar(self, usuario, numero_acto, observaciones=''):
        """
        Aprueba la vigencia futura.

        Args:
            usuario: Usuario que aprueba
            numero_acto: Número del acto administrativo de aprobación
            observaciones: Observaciones adicionales
        """
        if self.estado != EstadoVigenciaFutura.SOLICITADA:
            raise ValidationError(
                'Solo se pueden aprobar vigencias futuras en estado SOLICITADA.'
            )

        self.estado = EstadoVigenciaFutura.APROBADA
        self.aprobador = usuario
        self.fecha_aprobacion = date.today()
        self.numero_acto_aprobacion = numero_acto
        if observaciones:
            self.observaciones = f"{self.observaciones}\n[Aprobación] {observaciones}".strip()
        self.save()
        logger.info(
            f"✅ Vigencia futura {self.numero_autorizacion} aprobada por {usuario}"
        )

    def comprometer(self, rp=None):
        """
        Transiciona a COMPROMETIDA cuando se expide un RP vinculado.

        Args:
            rp: RegistroPresupuestal vinculado (opcional, puede ya estar en rp_vinculado)
        """
        if self.estado != EstadoVigenciaFutura.APROBADA:
            raise ValidationError(
                'Solo se pueden comprometer vigencias futuras en estado APROBADA.'
            )

        if rp:
            self.rp_vinculado = rp

        if not self.rp_vinculado:
            raise ValidationError(
                'Debe vincular un Registro Presupuestal para comprometer la vigencia futura.'
            )

        self.estado = EstadoVigenciaFutura.COMPROMETIDA
        self.save()
        logger.info(
            f"📋 Vigencia futura {self.numero_autorizacion} comprometida con RP {self.rp_vinculado}"
        )

    def caducar(self):
        """
        Transiciona a CADUCADA cuando la vigencia expira sin RP expedido.
        Se invoca desde el management command caducar_vigencias_futuras.
        """
        if self.estado != EstadoVigenciaFutura.APROBADA:
            raise ValidationError(
                'Solo se pueden caducar vigencias futuras en estado APROBADA.'
            )

        self.estado = EstadoVigenciaFutura.CADUCADA
        self.observaciones = (
            f"{self.observaciones}\n"
            f"[Caducidad automática] Venció el {self.fecha_caducidad} sin RP expedido."
        ).strip()
        self.save()
        logger.info(
            f"⏰ Vigencia futura {self.numero_autorizacion} caducada automáticamente"
        )

    def anular(self, usuario, justificacion):
        """
        Anula la vigencia futura.

        Args:
            usuario: Usuario que anula
            justificacion: Motivo de la anulación
        """
        estados_anulables = [
            EstadoVigenciaFutura.SOLICITADA,
            EstadoVigenciaFutura.APROBADA,
        ]
        if self.estado not in estados_anulables:
            raise ValidationError(
                'Solo se pueden anular vigencias futuras en estado SOLICITADA o APROBADA.'
            )

        if not justificacion or not justificacion.strip():
            raise ValidationError('Debe proporcionar una justificación para anular.')

        self.estado = EstadoVigenciaFutura.ANULADA
        self.anulado_por = usuario
        self.fecha_anulacion = date.today()
        self.justificacion_anulacion = justificacion.strip()
        self.save()
        logger.info(
            f"❌ Vigencia futura {self.numero_autorizacion} anulada por {usuario}"
        )


class DetalleVigenciaFutura(models.Model):
    """
    Detalle de distribución por año futuro de una Vigencia Futura.

    Cada registro representa el monto asignado a un año fiscal futuro
    dentro de la autorización de vigencia futura.
    """

    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)

    # === RELACIÓN PRINCIPAL ===
    autorizacion = models.ForeignKey(
        AutorizacionVigenciaFutura,
        on_delete=models.CASCADE,
        related_name='detalles',
        verbose_name='Autorización',
    )

    # === AÑO Y VALOR ===
    anio = models.PositiveIntegerField(
        verbose_name='Año Futuro',
        help_text='Año fiscal futuro al que se asigna el valor',
    )

    valor = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor Asignado',
    )

    valor_ejecutado = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0'),
        verbose_name='Valor Ejecutado',
        help_text='Monto efectivamente ejecutado en esta vigencia',
    )

    observaciones = models.TextField(
        blank=True,
        default='',
        verbose_name='Observaciones',
    )

    class Meta:
        db_table = 'presupuestal_detalle_vigencia_futura'
        verbose_name = 'Detalle de Vigencia Futura'
        verbose_name_plural = 'Detalles de Vigencias Futuras'
        ordering = ['anio']
        constraints = [
            models.UniqueConstraint(
                fields=['autorizacion', 'anio'],
                name='uq_autorizacion_anio_vf',
            ),
        ]

    def __str__(self):
        return f"Año {self.anio}: ${self.valor:,.2f}"

    def clean(self):
        """Validaciones del detalle"""
        errors = {}

        # El año del detalle debe ser posterior a la vigencia de solicitud
        if self.autorizacion_id and self.anio:
            try:
                anio_solicitud = self.autorizacion.vigencia_solicitud.anio
                if self.anio <= anio_solicitud:
                    errors['anio'] = (
                        f'El año del detalle ({self.anio}) debe ser posterior a la '
                        f'vigencia de solicitud ({anio_solicitud}).'
                    )
            except (AttributeError, AutorizacionVigenciaFutura.DoesNotExist):
                pass

        # Valor ejecutado no puede exceder el valor asignado
        if self.valor and self.valor_ejecutado:
            if self.valor_ejecutado > self.valor:
                errors['valor_ejecutado'] = (
                    'El valor ejecutado no puede superar el valor asignado.'
                )

        if errors:
            raise ValidationError(errors)

    @property
    def saldo_por_ejecutar(self):
        """Saldo pendiente de ejecución"""
        return self.valor - self.valor_ejecutado

    @property
    def porcentaje_ejecucion(self):
        """Porcentaje de ejecución del detalle"""
        if self.valor and self.valor > 0:
            return (self.valor_ejecutado / self.valor) * Decimal('100')
        return Decimal('0')
