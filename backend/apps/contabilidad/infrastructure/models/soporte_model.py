"""
Modelo de Soportes Contables (Documentos Fuente)
RCP - CGN: Art. 57 - Documentos fuente del proceso contable
"""
from django.db import models
from apps.comun.models.empresa import Empresa
from apps.beneficiarios.models import Beneficiario


class TipoSoporte(models.TextChoices):
    FACTURA = 'FACTURA', 'Factura de Compra/Venta'
    CUENTA_COBRO = 'CUENTA_COBRO', 'Cuenta de Cobro'
    ORDEN_COMPRA = 'ORDEN_COMPRA', 'Orden de Compra/Servicio'
    CONTRATO = 'CONTRATO', 'Contrato'
    NOMINA = 'NOMINA', 'Liquidación de Nómina'
    EXTRACTO = 'EXTRACTO', 'Extracto Bancario'
    ACTA = 'ACTA', 'Acta'
    RESOLUCION = 'RESOLUCION', 'Resolución'
    RECIBO_PAGO = 'RECIBO_PAGO', 'Recibo de Pago'
    COMPROBANTE_EGRESO = 'EGRESO', 'Comprobante de Egreso'
    COMPROBANTE_INGRESO = 'INGRESO', 'Comprobante de Ingreso'
    OTRO = 'OTRO', 'Otro Documento'


class SoporteContable(models.Model):
    """
    Documento fuente que da origen a un registro contable.
    
    Según el RCP-CGN, todo registro contable debe soportarse en
    documentos auténticos que respalden la operación económica.
    
    Art. 57 Manual de Procedimientos CGN.
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='soportes_contables',
        verbose_name='Empresa'
    )
    vigencia = models.PositiveIntegerField(
        verbose_name='Vigencia Fiscal',
        help_text='Año fiscal al que pertenece el soporte',
        db_index=True
    )

    # Identificación del documento
    tipo = models.CharField(
        max_length=20,
        choices=TipoSoporte.choices,
        verbose_name='Tipo de Soporte'
    )
    numero = models.CharField(
        max_length=50,
        verbose_name='Número del Documento',
        help_text='Número o código del documento fuente'
    )
    fecha = models.DateField(
        verbose_name='Fecha del Documento'
    )

    # Tercero
    tercero = models.ForeignKey(
        Beneficiario,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='soportes_contables',
        verbose_name='Tercero'
    )
    descripcion_tercero = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Nombre del Tercero',
        help_text='Nombre del tercero si no está en el sistema'
    )

    # Valores
    valor_total = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Total'
    )

    # Descripción y dependencia
    descripcion = models.TextField(
        verbose_name='Descripción/Concepto'
    )
    dependencia = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Dependencia Responsable'
    )

    # Archivo adjunto
    archivo = models.FileField(
        upload_to='soportes_contables/%Y/%m/',
        null=True,
        blank=True,
        verbose_name='Archivo Adjunto',
        help_text='PDF, imagen u otro documento digital'
    )

    # Vinculación al comprobante contable (se asigna al contabilizar)
    comprobante = models.ForeignKey(
        'contabilidad.ComprobanteContable',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='soportes',
        verbose_name='Comprobante Contable'
    )

    # Auditoría
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='soportes_creados',
        verbose_name='Creado por'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_soporte'
        verbose_name = 'Soporte Contable'
        verbose_name_plural = 'Soportes Contables'
        ordering = ['-fecha', '-created_at']
        indexes = [
            models.Index(fields=['empresa', 'vigencia'], name='idx_soporte_empresa_vigencia'),
            models.Index(fields=['tipo', 'numero'], name='idx_soporte_tipo_numero'),
            models.Index(fields=['fecha'], name='idx_soporte_fecha'),
        ]

    def __str__(self):
        return f"{self.get_tipo_display()} No.{self.numero} - {self.fecha} - ${self.valor_total:,.0f}"
