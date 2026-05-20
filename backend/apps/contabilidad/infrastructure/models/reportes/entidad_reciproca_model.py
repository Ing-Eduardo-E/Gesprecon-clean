"""
Modelos: Entidades Públicas y Operaciones Recíprocas
Normativa: CGN2015_002 — Operaciones Recíprocas Convergencia

Mapeo de campos → formulario CHIP CGN2015_002:
  ┌──────────────────────────────────┬─────────────────────────────────────────────┐
  │ Campo DB (Gesprecon)             │ Campo en archivo plano CHIP (.txt)          │
  ├──────────────────────────────────┼─────────────────────────────────────────────┤
  │ ReglaEliminacion.codigo_regla    │ CODIGO_REGLA (col 1)                        │
  │ ReglaEliminacion.descripcion     │ DESCRIPCION_REGLA (col 2)                   │
  │ OperacionReciproca.cuenta        │ CUENTA_FUENTE (col 3, CatalogoContable.cod) │
  │   → cuenta.codigo                │                                             │
  │ ReglaEliminacion.cuenta_destino  │ CUENTA_DESTINO (col 4)                      │
  │ EntidadPublicaCGN.codigo_cgn     │ CODIGO_ENTIDAD_RECIPROCA (col 5)            │
  │ EntidadPublicaCGN.nombre         │ NOMBRE_ENTIDAD_RECIPROCA (col 6)            │
  │ OperacionReciproca.valor         │ VALOR_REPORTADO (col 7, Decimal punto)      │
  └──────────────────────────────────┴─────────────────────────────────────────────┘

Formato archivo plano:
  - Delimitador: tabulación (\\t)
  - Codificación: ANSI
  - Separador decimal: punto (.)
  - Sin separador de miles
  - Extensión: .txt
"""

from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from apps.comun.models.empresa import Empresa
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable


class EntidadPublicaCGN(models.Model):
    """
    Catálogo de entidades públicas con código CGN.
    
    Se usa para identificar la contraparte en operaciones
    recíprocas. El código CGN es asignado por la Contaduría
    General de la Nación y es único por entidad.
    
    Mapeo con reporte CHIP:
    ───────────────────────
    codigo_cgn → CODIGO_ENTIDAD_RECIPROCA (col 5 en CGN2015_002)
    nombre     → NOMBRE_ENTIDAD_RECIPROCA (col 6 en CGN2015_002)
    nit        → Usado para validación cruzada
    """
    id = models.AutoField(primary_key=True)
    
    codigo_cgn = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Código CGN",
        help_text="Código único asignado por la Contaduría General de la Nación"
    )
    
    nombre = models.CharField(
        max_length=200,
        verbose_name="Nombre de la Entidad",
        help_text="Nombre oficial de la entidad pública"
    )
    
    nit = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="NIT",
        help_text="Número de Identificación Tributaria de la entidad"
    )
    
    # Clasificación
    tipo_entidad = models.CharField(
        max_length=50,
        blank=True,
        choices=[
            ('ORDEN_NACIONAL', 'Orden Nacional'),
            ('ORDEN_DEPARTAMENTAL', 'Orden Departamental'),
            ('ORDEN_MUNICIPAL', 'Orden Municipal'),
            ('EICE', 'Empresa Industrial y Comercial del Estado'),
            ('ESE', 'Empresa Social del Estado'),
            ('ESP', 'Empresa de Servicios Públicos'),
        ],
        verbose_name="Tipo de Entidad"
    )
    
    activa = models.BooleanField(
        default=True,
        help_text="¿La entidad está vigente?"
    )
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_entidad_publica_cgn'
        verbose_name = 'Entidad Pública CGN'
        verbose_name_plural = 'Entidades Públicas CGN'
        ordering = ['codigo_cgn']

    def __str__(self):
        return f"[{self.codigo_cgn}] {self.nombre}"


class ReglaEliminacionReciproca(models.Model):
    """
    Reglas de eliminación para operaciones recíprocas.
    
    Define cómo se deben cruzar operaciones entre entidades
    públicas para la consolidación de la CGN.
    
    Mapeo con reporte CHIP:
    ───────────────────────
    codigo_regla    → CODIGO_REGLA (col 1 en CGN2015_002)
    descripcion     → DESCRIPCION_REGLA (col 2 en CGN2015_002)
    cuenta_fuente   → CUENTA_FUENTE (col 3 — código CatalogoContable)
    cuenta_destino  → CUENTA_DESTINO (col 4 — código contable destino)
    """
    id = models.AutoField(primary_key=True)
    
    codigo_regla = models.CharField(
        max_length=10,
        verbose_name="Código de Regla",
        help_text="Número de la regla de eliminación según CGN"
    )
    
    descripcion = models.CharField(
        max_length=300,
        verbose_name="Descripción",
        help_text="Descripción de la regla de eliminación"
    )
    
    cuenta_fuente = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='reglas_reciproca_fuente',
        verbose_name="Cuenta Fuente",
        help_text="Cuenta contable en la entidad reportante"
    )
    
    cuenta_destino = models.CharField(
        max_length=20,
        verbose_name="Cuenta Destino",
        help_text="Código de la cuenta de contrapartida en la entidad recíproca"
    )
    
    activa = models.BooleanField(
        default=True,
        help_text="¿La regla está vigente?"
    )
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_regla_eliminacion_reciproca'
        verbose_name = 'Regla de Eliminación Recíproca'
        verbose_name_plural = 'Reglas de Eliminación Recíprocas'
        unique_together = ('codigo_regla', 'cuenta_fuente')
        ordering = ['codigo_regla']

    def __str__(self):
        return f"Regla {self.codigo_regla}: {self.descripcion[:50]}"


class OperacionReciproca(models.Model):
    """
    Registro de operaciones entre entidades públicas.
    
    Se vincula a un comprobante contable para indicar que
    la transacción es con otra entidad pública y debe
    reportarse en CGN2015_002.
    
    Mapeo con reporte CHIP:
    ───────────────────────
    regla.codigo_regla             → CODIGO_REGLA (col 1)
    regla.descripcion              → DESCRIPCION_REGLA (col 2)
    cuenta.codigo                  → CUENTA_FUENTE (col 3)
    regla.cuenta_destino           → CUENTA_DESTINO (col 4)
    entidad_reciproca.codigo_cgn   → CODIGO_ENTIDAD_RECIPROCA (col 5)
    entidad_reciproca.nombre       → NOMBRE_ENTIDAD_RECIPROCA (col 6)
    valor                          → VALOR_REPORTADO (col 7)
    """
    id = models.AutoField(primary_key=True)
    
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='operaciones_reciprocas',
        help_text="Empresa que reporta la operación"
    )
    
    comprobante = models.ForeignKey(
        'contabilidad.ComprobanteContable',
        on_delete=models.CASCADE,
        related_name='operaciones_reciprocas',
        help_text="Comprobante contable que contiene la transacción"
    )
    
    cuenta = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='operaciones_reciprocas',
        verbose_name="Cuenta Fuente",
        help_text="Cuenta contable de la entidad reportante"
    )
    
    regla = models.ForeignKey(
        ReglaEliminacionReciproca,
        on_delete=models.PROTECT,
        related_name='operaciones',
        verbose_name="Regla de Eliminación",
        help_text="Regla de eliminación aplicable"
    )
    
    entidad_reciproca = models.ForeignKey(
        EntidadPublicaCGN,
        on_delete=models.PROTECT,
        related_name='operaciones_con_esta_entidad',
        verbose_name="Entidad Recíproca",
        help_text="Entidad pública contraparte de la operación"
    )
    
    valor = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name="Valor",
        help_text="Valor de la operación recíproca en pesos colombianos"
    )
    
    periodo = models.CharField(
        max_length=7,
        verbose_name="Período",
        help_text="Período en formato YYYY-MM"
    )
    
    observaciones = models.TextField(
        blank=True,
        verbose_name="Observaciones"
    )
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_operacion_reciproca'
        verbose_name = 'Operación Recíproca'
        verbose_name_plural = 'Operaciones Recíprocas'
        indexes = [
            models.Index(fields=['empresa', 'periodo']),
            models.Index(fields=['entidad_reciproca']),
        ]
        ordering = ['periodo', 'regla__codigo_regla']

    def __str__(self):
        return (
            f"Regla {self.regla.codigo_regla} → "
            f"{self.entidad_reciproca.codigo_cgn}: "
            f"${self.valor:,.2f}"
        )
