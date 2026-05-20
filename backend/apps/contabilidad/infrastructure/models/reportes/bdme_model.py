"""
Modelos: Boletín de Deudores Morosos del Estado (BDME)
Normativa: Ley 901/2004, Ley 1066/2006

CRITERIOS DE INCLUSIÓN:
  1. Deuda con entidad pública
  2. Cuantía > 5 SMMLV (incluye intereses, comisiones, sanciones)
  3. Mora > 6 meses
  4. O incumplimiento de acuerdo de pago

Mapeo de campos → formulario CHIP CGN2009_BDME_REPORTE_SEMESTRAL:
  ┌─────────────────────────────────┬────────────────────────────────────────────┐
  │ Campo DB (Gesprecon)            │ Campo en archivo plano CHIP (.txt)         │
  ├─────────────────────────────────┼────────────────────────────────────────────┤
  │ condicion                       │ CONDICION_DEUDOR (col 1: Natural/Jurídica)│
  │ naturaleza                      │ NATURALEZA_DEUDOR (col 2: Pública/Privada)│
  │ tipo_identificacion             │ TIPO_IDENTIFICACION (col 3: CC/NIT/CE)    │
  │ numero_identificacion           │ NUMERO_IDENTIFICACION (col 4)             │
  │ nombre_razon_social             │ NOMBRE_RAZON_SOCIAL (col 5)               │
  │ numero_obligacion               │ NUMERO_OBLIGACION (col 6)                 │
  │ valor_obligacion                │ VALOR_OBLIGACION (col 7, Decimal punto)   │
  │ estado_deuda                    │ ESTADO_DEUDA (col 8)                      │
  │ fecha_vencimiento               │ FECHA_VENCIMIENTO (col 9, AAAA/MM/DD)     │
  │ empresa → código CGN            │ CODIGO_ENTIDAD (col 10)                   │
  └─────────────────────────────────┴────────────────────────────────────────────┘

Plazos:
  - Corte 31 Mayo    → Transmitir primeros 10 días de Junio
  - Corte 30 Nov     → Transmitir primeros 10 días de Diciembre
"""

from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from apps.comun.models.empresa import Empresa
from apps.beneficiarios.models.beneficiario import Beneficiario


class CondicionDeudor(models.TextChoices):
    """Condición del deudor → CONDICION_DEUDOR en CHIP"""
    NATURAL = 'NATURAL', 'Persona Natural'
    JURIDICA = 'JURIDICA', 'Persona Jurídica'


class NaturalezaDeudor(models.TextChoices):
    """Naturaleza del deudor → NATURALEZA_DEUDOR en CHIP"""
    PUBLICA = 'PUBLICA', 'Pública'
    PRIVADA = 'PRIVADA', 'Privada'


class TipoIdentificacion(models.TextChoices):
    """Tipo de identificación → TIPO_IDENTIFICACION en CHIP"""
    CC = 'CC', 'Cédula de Ciudadanía'
    NIT = 'NIT', 'Número de Identificación Tributaria'
    CE = 'CE', 'Cédula de Extranjería'
    TI = 'TI', 'Tarjeta de Identidad'
    PA = 'PA', 'Pasaporte'
    NUIP = 'NUIP', 'Número Único de Identificación Personal'


class EstadoDeudaBDME(models.TextChoices):
    """Estado de la deuda → ESTADO_DEUDA en CHIP"""
    VIGENTE = 'VIGENTE', 'Vigente'
    EN_ACUERDO = 'EN_ACUERDO', 'En Acuerdo de Pago'
    ACUERDO_INCUMPLIDO = 'ACUERDO_INCUMPLIDO', 'Acuerdo Incumplido'
    RETIRADO = 'RETIRADO', 'Retirado (pagó o suscribió acuerdo)'


class DeudorMorosoBDME(models.Model):
    """
    Registro de deudor moroso para el BDME.
    
    Este modelo almacena la información de deudores que cumplen
    los criterios de inclusión en el Boletín de Deudores Morosos
    del Estado (>5 SMMLV, >6 meses de mora o acuerdo incumplido).
    
    Fuentes de datos:
    ─────────────────
    - CuentaPorCobrar    → valor_total, saldo_pendiente, dias_vencidos
    - Beneficiario       → nombre, tipo_doc, numero_doc (via cliente FK)
    - Empresa            → código CGN para CODIGO_ENTIDAD
    
    Mapeo directo a columnas del formulario CHIP:
    ──────────────────────────────────────────────
    self.condicion             → CONDICION_DEUDOR
    self.naturaleza            → NATURALEZA_DEUDOR
    self.tipo_identificacion   → TIPO_IDENTIFICACION
    self.numero_identificacion → NUMERO_IDENTIFICACION
    self.nombre_razon_social   → NOMBRE_RAZON_SOCIAL
    self.numero_obligacion     → NUMERO_OBLIGACION
    self.valor_obligacion      → VALOR_OBLIGACION
    self.estado_deuda          → ESTADO_DEUDA
    self.fecha_vencimiento     → FECHA_VENCIMIENTO
    """
    id = models.AutoField(primary_key=True)
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='deudores_morosos_bdme',
        help_text="Entidad pública que reporta"
    )
    
    # --- Datos del deudor (mapeados a columnas CHIP) ---
    
    condicion = models.CharField(
        max_length=10,
        choices=CondicionDeudor.choices,
        verbose_name="Condición del Deudor",
        help_text="→ CONDICION_DEUDOR (col 1 CHIP)"
    )
    
    naturaleza = models.CharField(
        max_length=10,
        choices=NaturalezaDeudor.choices,
        verbose_name="Naturaleza del Deudor",
        help_text="→ NATURALEZA_DEUDOR (col 2 CHIP)"
    )
    
    tipo_identificacion = models.CharField(
        max_length=5,
        choices=TipoIdentificacion.choices,
        verbose_name="Tipo Identificación",
        help_text="→ TIPO_IDENTIFICACION (col 3 CHIP)"
    )
    
    numero_identificacion = models.CharField(
        max_length=20,
        verbose_name="Número Identificación",
        help_text="→ NUMERO_IDENTIFICACION (col 4 CHIP)"
    )
    
    nombre_razon_social = models.CharField(
        max_length=200,
        verbose_name="Nombre / Razón Social",
        help_text="→ NOMBRE_RAZON_SOCIAL (col 5 CHIP)"
    )
    
    # --- Datos de la obligación ---
    
    numero_obligacion = models.CharField(
        max_length=50,
        verbose_name="Número de la Obligación",
        help_text="→ NUMERO_OBLIGACION (col 6 CHIP). Identificador único de la deuda"
    )
    
    valor_obligacion = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name="Valor de la Obligación",
        help_text="→ VALOR_OBLIGACION (col 7 CHIP). Incluye intereses, comisiones y sanciones. Debe ser > 5 SMMLV"
    )
    
    estado_deuda = models.CharField(
        max_length=20,
        choices=EstadoDeudaBDME.choices,
        default=EstadoDeudaBDME.VIGENTE,
        verbose_name="Estado de la Deuda",
        help_text="→ ESTADO_DEUDA (col 8 CHIP)"
    )
    
    fecha_vencimiento = models.DateField(
        verbose_name="Fecha de Vencimiento",
        help_text="→ FECHA_VENCIMIENTO (col 9 CHIP, formato AAAA/MM/DD). Fecha en que se generó la mora"
    )
    
    # --- Referencia a modelo existente ---
    
    cuenta_por_cobrar = models.ForeignKey(
        'contabilidad.CuentaPorCobrar',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='registros_bdme',
        help_text="CuentaPorCobrar origen de esta deuda morosa"
    )
    
    beneficiario = models.ForeignKey(
        Beneficiario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='registros_bdme',
        help_text="Beneficiario/tercero deudor en el sistema"
    )
    
    # --- Control semestral ---
    
    fecha_corte = models.DateField(
        verbose_name="Fecha de Corte",
        help_text="31/May o 30/Nov del semestre correspondiente"
    )
    
    fecha_reporte = models.DateField(
        null=True,
        blank=True,
        verbose_name="Fecha de Reporte",
        help_text="Fecha real de transmisión al CHIP"
    )
    
    reportado_chip = models.BooleanField(
        default=False,
        verbose_name="¿Reportado a CHIP?",
        help_text="Indica si ya se envió al sistema CHIP"
    )
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_deudor_moroso_bdme'
        verbose_name = 'Deudor Moroso BDME'
        verbose_name_plural = 'Deudores Morosos BDME'
        unique_together = ('empresa', 'numero_identificacion', 'numero_obligacion', 'fecha_corte')
        indexes = [
            models.Index(fields=['empresa', 'fecha_corte']),
            models.Index(fields=['estado_deuda']),
            models.Index(fields=['numero_identificacion']),
        ]
        ordering = ['-fecha_corte', 'nombre_razon_social']

    def __str__(self):
        return f"BDME: {self.nombre_razon_social} — ${self.valor_obligacion:,.2f}"
    
    @property
    def dias_mora(self):
        """Calcula los días de mora desde la fecha de vencimiento"""
        from datetime import date
        if self.fecha_vencimiento < date.today():
            return (date.today() - self.fecha_vencimiento).days
        return 0
    
    @property
    def cumple_criterio_smmlv(self):
        """
        Verifica si el valor supera 5 SMMLV.
        SMMLV 2025: $1,423,500 → 5 SMMLV = $7,117,500
        SMMLV 2026: Pendiente actualización
        """
        SMMLV_2025 = Decimal('1423500.00')
        return self.valor_obligacion >= (SMMLV_2025 * 5)
    
    @property
    def cumple_criterio_mora(self):
        """Verifica si la mora supera 6 meses (~183 días)"""
        return self.dias_mora >= 183


class AcuerdoPagoBDME(models.Model):
    """
    Registro de acuerdos de pago para deudores BDME.
    
    Se usa para:
    - CGN2009_BDME_RETIROS → cuando el deudor suscribe acuerdo exitoso
    - CGN2009_BDME_CANCELACION_ACUERDOS → cuando incumple el acuerdo
    """
    id = models.AutoField(primary_key=True)
    
    deudor = models.ForeignKey(
        DeudorMorosoBDME,
        on_delete=models.CASCADE,
        related_name='acuerdos_pago',
        help_text="Deudor moroso al que se le aplica el acuerdo"
    )
    
    numero_acuerdo = models.CharField(
        max_length=50,
        verbose_name="Número del Acuerdo",
        help_text="Identificador del acuerdo de pago"
    )
    
    fecha_suscripcion = models.DateField(
        verbose_name="Fecha de Suscripción"
    )
    
    valor_acuerdo = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name="Valor del Acuerdo"
    )
    
    numero_cuotas = models.PositiveIntegerField(
        default=1,
        verbose_name="Número de Cuotas"
    )
    
    cumplido = models.BooleanField(
        default=False,
        verbose_name="¿Cumplido?",
        help_text="True → generar RETIRO, False → generar CANCELACION"
    )
    
    fecha_incumplimiento = models.DateField(
        null=True,
        blank=True,
        verbose_name="Fecha de Incumplimiento",
        help_text="Solo si cumplido=False"
    )
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_acuerdo_pago_bdme'
        verbose_name = 'Acuerdo de Pago BDME'
        verbose_name_plural = 'Acuerdos de Pago BDME'
        ordering = ['-fecha_suscripcion']

    def __str__(self):
        estado = "Cumplido" if self.cumplido else "Pendiente/Incumplido"
        return f"Acuerdo {self.numero_acuerdo} — {estado}"
