"""
Modelos ORM para Contrato, Garantía y Modificación
"""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from decimal import Decimal

from apps.comun.models import Empresa
from apps.beneficiarios.models import Beneficiario
from apps.presupuestal.infrastructure.models import RegistroPresupuestal
from apps.autenticacion.models import Usuario
from apps.comun.utils.timezone_utils import get_colombia_date_today

from ...domain.enums.tipo_contratacion import TipoContratacion
from ...domain.enums.estado_contrato import EstadoContrato
from ...domain.enums.tipo_garantia import TipoGarantia
from .proceso_contratacion_model import ProcesoContratacionModel


class ContratoModel(models.Model):
    """Modelo ORM que representa un contrato formal"""

    class Meta:
        db_table = 'contratacion_contrato'
        verbose_name = 'Contrato'
        verbose_name_plural = 'Contratos'
        ordering = ['-fecha_suscripcion']
        unique_together = [['empresa', 'numero_contrato']]
        indexes = [
            models.Index(fields=['empresa', 'numero_contrato']),
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['proceso_contratacion']),
            models.Index(fields=['contratista']),
            models.Index(fields=['registro_presupuestal']),
            models.Index(fields=['fecha_suscripcion']),
        ]

    # IDENTIFICACIÓN
    numero_contrato = models.CharField(max_length=100, help_text="Número único del contrato")
    proceso_contratacion = models.ForeignKey(
        ProcesoContratacionModel,
        on_delete=models.PROTECT,
        related_name='contratos',
        null=True,
        blank=True
    )

    # INFORMACIÓN DEL CONTRATO
    objeto_contractual = models.TextField(help_text="Descripción del objeto contractual")
    tipo_contratacion = models.CharField(
        max_length=50,
        choices=TipoContratacion.get_choices(),
        default=TipoContratacion.PRESTACION_SERVICIOS
    )
    estado = models.CharField(
        max_length=50,
        choices=EstadoContrato.get_choices(),
        default=EstadoContrato.BORRADOR
    )
    
    # NUEVOS CAMPOS SIA OBSERVA
    lugar_ejecucion = models.CharField(max_length=255, blank=True, null=True, help_text="Municipio/Departamento")
    forma_pago = models.TextField(blank=True, null=True, help_text="Descripción de forma de pago")
    obligaciones_contratista = models.TextField(blank=True, null=True)
    obligaciones_contratante = models.TextField(blank=True, null=True)
    clausulas_especiales = models.JSONField(blank=True, null=True, default=dict)

    # VALORES CONTRACTUALES
    valor_total = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        help_text="Valor total del contrato"
    )
    valor_anticipo = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    valor_adiciones = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )

    # FECHAS
    fecha_suscripcion = models.DateField(help_text="Fecha de suscripción del contrato")
    fecha_inicio = models.DateField(help_text="Fecha de inicio de ejecución")
    fecha_terminacion = models.DateField(help_text="Fecha de terminación del contrato")
    plazo_dias = models.IntegerField(
        validators=[MinValueValidator(1)],
        help_text="Plazo en días calendario"
    )

    # PARTES DEL CONTRATO
    contratista = models.ForeignKey(
        Beneficiario,
        on_delete=models.PROTECT,
        related_name='contratos_como_contratista'
    )
    supervisor = models.ForeignKey(
        Beneficiario,
        on_delete=models.SET_NULL,
        related_name='contratos_supervisados',
        null=True,
        blank=True
    )

    # RELACIONES PRESUPUESTALES
    registro_presupuestal = models.ForeignKey(
        RegistroPresupuestal,
        on_delete=models.PROTECT,
        related_name='contratos',
        null=True,
        blank=True
    )

    # MULTI-TENANT
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.PROTECT,
        related_name='contratos'
    )

    # METADATOS
    creado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        related_name='contratos_creados'
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.numero_contrato} - {self.contratista}"

    @property
    def valor_final(self):
        """Calcula el valor final del contrato (valor_total + valor_adiciones)"""
        return self.valor_total + self.valor_adiciones

    def clean(self):
        """Validaciones de negocio del contrato"""

        errors = {}

        # 1. Validar fechas
        if self.fecha_inicio and self.fecha_terminacion:
            if self.fecha_terminacion <= self.fecha_inicio:
                errors['fecha_terminacion'] = (
                    'La fecha de terminación debe ser posterior a la fecha de inicio.'
                )

        if self.fecha_suscripcion:
            fecha_hoy = get_colombia_date_today()
            if self.fecha_suscripcion > fecha_hoy:
                errors['fecha_suscripcion'] = (
                    f'La fecha de suscripción no puede ser futura. Fecha actual: {fecha_hoy}'
                )

        # 2. Validar que fecha_suscripcion sea <= fecha_inicio (puede ser mismo día)
        if self.fecha_suscripcion and self.fecha_inicio:
            if self.fecha_suscripcion > self.fecha_inicio:
                errors['fecha_suscripcion'] = (
                    'La fecha de suscripción debe ser anterior o igual a la fecha de inicio de ejecución.'
                )

        # 3. Validar valores
        if self.valor_anticipo is not None and self.valor_total:
            if self.valor_anticipo > self.valor_total:
                errors['valor_anticipo'] = (
                    f'El anticipo ({self.valor_anticipo}) no puede superar el valor total del contrato ({self.valor_total}).'
                )
            if self.valor_anticipo < 0:
                errors['valor_anticipo'] = 'El anticipo no puede ser negativo.'

        if self.valor_adiciones is not None and self.valor_adiciones < 0:
            errors['valor_adiciones'] = 'Las adiciones no pueden ser negativas.'

        # 4. Validar plazo_dias
        if self.plazo_dias is not None and self.plazo_dias <= 0:
            errors['plazo_dias'] = 'El plazo debe ser mayor a 0 días.'

        # 5. Validar estado
        if self.estado:
            estados_validos = [e.value for e in EstadoContrato]
            if self.estado not in estados_validos:
                errors['estado'] = (
                    f'Estado "{self.estado}" no válido. Estados válidos: {", ".join(estados_validos)}'
                )

        # 6. Validar tipo de contratación
        if self.tipo_contratacion:
            tipos_validos = [t.value for t in TipoContratacion]
            if self.tipo_contratacion not in tipos_validos:
                errors['tipo_contratacion'] = (
                    f'Tipo de contratación "{self.tipo_contratacion}" no válido.'
                )

        # 7. Validar contratista diferente de supervisor (no pueden ser la misma persona)
        if self.contratista and self.supervisor and self.contratista.id == self.supervisor.id:
            errors['supervisor'] = (
                'El supervisor no puede ser el mismo que el contratista.'
            )

        # Lanzar errores si existen
        if errors:
            raise ValidationError(errors)


class GarantiaModel(models.Model):
    """Modelo ORM para garantías contractuales"""

    class Meta:
        db_table = 'contratacion_garantia'
        verbose_name = 'Garantía'
        verbose_name_plural = 'Garantías'
        ordering = ['-fecha_expedicion']
        indexes = [
            models.Index(fields=['contrato', 'tipo_garantia']),
            models.Index(fields=['estado']),
            models.Index(fields=['fecha_vencimiento']),
        ]

    contrato = models.ForeignKey(
        ContratoModel,
        on_delete=models.CASCADE,
        related_name='garantias'
    )
    tipo_garantia = models.CharField(
        max_length=50,
        choices=TipoGarantia.get_choices()
    )
    numero_poliza = models.CharField(max_length=100)
    aseguradora = models.CharField(max_length=200)
    valor_asegurado = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    fecha_expedicion = models.DateField()
    fecha_vencimiento = models.DateField()
    estado = models.CharField(max_length=20, default='VIGENTE')
    observaciones = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.get_tipo_garantia_display()} - {self.numero_poliza}"


class ModificacionContratoModel(models.Model):
    """Modelo ORM para modificaciones contractuales (adiciones, prórrogas, etc.)"""

    class Meta:
        db_table = 'contratacion_modificacion'
        verbose_name = 'Modificación de Contrato'
        verbose_name_plural = 'Modificaciones de Contratos'
        ordering = ['-fecha_modificacion']
        indexes = [
            models.Index(fields=['contrato', 'tipo_modificacion']),
            models.Index(fields=['estado']),
            models.Index(fields=['fecha_modificacion']),
        ]

    TIPO_MODIFICACION_CHOICES = [
        ('ADICION', 'Adición'),
        ('PRORROGA', 'Prórroga'),
        ('SUSPENSION', 'Suspensión'),
        ('REINICIO', 'Reinicio'),
        ('CESION', 'Cesión'),
        ('TERMINACION', 'Terminación Anticipada'),
        ('CADUCIDAD', 'Caducidad'),
        ('OTROSI', 'OtroSí'),
        ('ANULACION', 'Anulación'),
        ('ADICION_PRORROGA', 'Adición y Prórroga'),
        ('OTRA', 'Otra Modificación'),
    ]

    contrato = models.ForeignKey(
        ContratoModel,
        on_delete=models.CASCADE,
        related_name='modificaciones'
    )
    numero_modificacion = models.CharField(max_length=100)
    tipo_modificacion = models.CharField(max_length=20, choices=TIPO_MODIFICACION_CHOICES)
    fecha_modificacion = models.DateField()
    justificacion = models.TextField()
    valor_adicion = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    dias_prorroga = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    estado = models.CharField(max_length=20, default='VIGENTE')
    aprobado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        related_name='modificaciones_aprobadas'
    )
    fecha_aprobacion = models.DateTimeField(null=True, blank=True)

    # === CDP/RP ADICIONAL (integración presupuestal Decreto 111/1996) ===
    cdp_adicional = models.ForeignKey(
        'presupuestal.CertificadoDisponibilidadPresupuestal',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='modificaciones_contractuales',
        help_text='CDP que respalda la adición presupuestal (requerido si valor_adicion > 0)'
    )
    rp_adicional = models.ForeignKey(
        'presupuestal.RegistroPresupuestal',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='modificaciones_contractuales',
        help_text='RP adicional generado automáticamente al aprobar la modificación'
    )

    def __str__(self):
        return f"{self.contrato.numero_contrato} - {self.get_tipo_modificacion_display()}"
