from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from decimal import Decimal
from apps.comun.models.empresa import Empresa
from apps.beneficiarios.models import Beneficiario
from apps.centros_costos.infrastructure.models.centro_costo_model import CentroCostoModel
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable

class EstadoComprobante(models.TextChoices):
    BORRADOR = 'BORRADOR', 'Borrador'
    CONTABILIZADO = 'CONTABILIZADO', 'Contabilizado'
    ANULADO = 'ANULADO', 'Anulado'

class TipoComprobante(models.Model):
    """
    Define los tipos de documentos contables (Egresos, Ingresos, Notas, etc.)
    """
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE)
    codigo = models.CharField(max_length=10)
    nombre = models.CharField(max_length=100)
    consecutivo_actual = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'contabilidad_tipo_comprobante'
        unique_together = ('empresa', 'codigo')

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"

class ComprobanteContable(models.Model):
    """
    Cabecera de un movimiento contable.
    """
    id = models.AutoField(primary_key=True)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE)
    tipo = models.ForeignKey(TipoComprobante, on_delete=models.PROTECT)
    numero = models.PositiveIntegerField()
    fecha = models.DateField(default=timezone.localdate)
    concepto = models.TextField()
    estado = models.CharField(
        max_length=20, 
        choices=EstadoComprobante.choices, 
        default=EstadoComprobante.BORRADOR
    )
    
    # Vigencia fiscal (año) — coherente con módulo presupuestal
    vigencia = models.PositiveIntegerField(
        verbose_name='Vigencia Fiscal',
        help_text='Año fiscal al que pertenece el comprobante (ej: 2025)',
        db_index=True,
        null=True,
        blank=True
    )

    # Referencia a documento origen (si viene de presupuesto o nómina)
    referencia_modulo = models.CharField(max_length=50, blank=True, null=True)
    referencia_id = models.PositiveIntegerField(blank=True, null=True)

    # Auditoría / Trazabilidad
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='comprobantes_creados',
        verbose_name='Creado por'
    )
    aprobado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='comprobantes_aprobados',
        verbose_name='Aprobado por'
    )
    fecha_aprobacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Aprobación'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def total_debito(self):
        return self.asientos.aggregate(models.Sum('debito'))['debito__sum'] or Decimal('0.00')

    @property
    def total_credito(self):
        return self.asientos.aggregate(models.Sum('credito'))['credito__sum'] or Decimal('0.00')

    @property
    def diferencia(self):
        return self.total_debito - self.total_credito

    class Meta:
        db_table = 'contabilidad_comprobante'
        unique_together = ('empresa', 'tipo', 'numero')
        ordering = ['-fecha', '-numero']

    def __str__(self):
        return f"{self.tipo.codigo}-{self.numero} ({self.fecha})"

class AsientoContable(models.Model):
    """
    Detalle de un movimiento contable (Partida Doble).
    """
    id = models.AutoField(primary_key=True)
    comprobante = models.ForeignKey(
        ComprobanteContable, 
        on_delete=models.CASCADE, 
        related_name='asientos'
    )
    cuenta = models.ForeignKey(CatalogoContable, on_delete=models.PROTECT)
    tercero = models.ForeignKey(
        Beneficiario, 
        on_delete=models.PROTECT, 
        null=True, 
        blank=True
    )
    centro_costo = models.ForeignKey(
        CentroCostoModel,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='asientos_contables'
    )
    debito = models.DecimalField(
        max_digits=18, 
        decimal_places=2, 
        default=Decimal('0.00')
    )
    credito = models.DecimalField(
        max_digits=18, 
        decimal_places=2, 
        default=Decimal('0.00')
    )
    detalle = models.CharField(max_length=500, blank=True, null=True)

    class Meta:
        db_table = 'contabilidad_asiento'

    def __str__(self):
        return f"{self.cuenta.codigo} - D:{self.debito} C:{self.credito}"
