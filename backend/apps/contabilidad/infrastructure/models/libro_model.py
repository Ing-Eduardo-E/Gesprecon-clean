"""
Modelos para Libros Contables
Decreto 1693 de 2023 - Libros Obligatorios
"""

from django.db import models
from apps.comun.models import Empresa
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable
from .comprobante_model import ComprobanteContable


class LibroDiario(models.Model):
    """
    Libro Diario - Registro cronológico de todas las transacciones
    Decreto 1693/2023: Libro Principal Obligatorio
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='libro_diario'
    )
    comprobante = models.ForeignKey(
        ComprobanteContable,
        on_delete=models.CASCADE,
        related_name='registros_diario'
    )
    numero_folio = models.IntegerField(
        help_text="Número de folio en el libro diario"
    )
    fecha_registro = models.DateField(
        help_text="Fecha de registro en el libro"
    )
    cuenta = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='movimientos_diario'
    )
    descripcion = models.TextField(
        help_text="Descripción del movimiento"
    )
    debito = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Valor débito"
    )
    credito = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Valor crédito"
    )
    
    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_libro_diario'
        ordering = ['fecha_registro', 'numero_folio']
        indexes = [
            models.Index(fields=['empresa', 'fecha_registro']),
            models.Index(fields=['comprobante']),
            models.Index(fields=['cuenta']),
        ]
        verbose_name = 'Registro de Libro Diario'
        verbose_name_plural = 'Libro Diario'

    def __str__(self):
        return f"Folio {self.numero_folio} - {self.fecha_registro} - {self.cuenta.codigo}"


class LibroMayor(models.Model):
    """
    Libro Mayor - Resumen de movimientos por cuenta
    Decreto 1693/2023: Libro Principal Obligatorio
    Actualización: Mensual o al cierre del período
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='libro_mayor'
    )
    cuenta = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='movimientos_mayor'
    )
    periodo = models.CharField(
        max_length=7,
        help_text="Período en formato YYYY-MM"
    )
    
    # Saldos
    saldo_inicial = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Saldo al inicio del período"
    )
    total_debitos = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Suma de débitos del período"
    )
    total_creditos = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Suma de créditos del período"
    )
    saldo_final = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Saldo al final del período"
    )
    
    # Control
    numero_movimientos = models.IntegerField(
        default=0,
        help_text="Cantidad de movimientos en el período"
    )
    fecha_calculo = models.DateTimeField(
        auto_now=True,
        help_text="Última vez que se calculó el saldo"
    )
    
    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_libro_mayor'
        ordering = ['periodo', 'cuenta__codigo']
        unique_together = [['empresa', 'cuenta', 'periodo']]
        indexes = [
            models.Index(fields=['empresa', 'periodo']),
            models.Index(fields=['cuenta', 'periodo']),
        ]
        verbose_name = 'Registro de Libro Mayor'
        verbose_name_plural = 'Libro Mayor'

    def __str__(self):
        return f"{self.cuenta.codigo} - {self.periodo} - Saldo: ${self.saldo_final:,.2f}"

    def calcular_saldo_final(self):
        """
        Calcula el saldo final basado en la naturaleza de la cuenta
        """
        if self.cuenta.naturaleza == 'DEBITO':
            self.saldo_final = self.saldo_inicial + self.total_debitos - self.total_creditos
        else:  # CREDITO
            self.saldo_final = self.saldo_inicial + self.total_creditos - self.total_debitos
        return self.saldo_final


class LibroAuxiliarBancos(models.Model):
    """
    Libro Auxiliar de Bancos
    Control detallado de movimientos bancarios
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='libro_auxiliar_bancos'
    )
    cuenta_bancaria = models.ForeignKey(
        CatalogoContable,
        on_delete=models.PROTECT,
        related_name='movimientos_banco',
        limit_choices_to={'codigo__startswith': '1110'}  # Bancos
    )
    comprobante = models.ForeignKey(
        ComprobanteContable,
        on_delete=models.CASCADE,
        related_name='movimientos_banco'
    )
    fecha_movimiento = models.DateField()
    tipo_movimiento = models.CharField(
        max_length=20,
        choices=[
            ('DEPOSITO', 'Depósito'),
            ('GIRO', 'Giro/Cheque'),
            ('TRANSFERENCIA_IN', 'Transferencia Entrada'),
            ('TRANSFERENCIA_OUT', 'Transferencia Salida'),
            ('COMISION', 'Comisión Bancaria'),
            ('INTERES', 'Interés'),
            ('AJUSTE', 'Ajuste'),
        ]
    )
    numero_documento = models.CharField(
        max_length=50,
        blank=True,
        help_text="Número de cheque, transferencia, etc."
    )
    beneficiario = models.CharField(
        max_length=200,
        blank=True
    )
    concepto = models.TextField()
    debito = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    credito = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    saldo = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        help_text="Saldo después del movimiento"
    )
    
    # Control de conciliación
    conciliado = models.BooleanField(default=False)
    fecha_conciliacion = models.DateField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'contabilidad_libro_auxiliar_bancos'
        ordering = ['fecha_movimiento', 'created_at']
        indexes = [
            models.Index(fields=['empresa', 'cuenta_bancaria', 'fecha_movimiento']),
            models.Index(fields=['conciliado']),
        ]
        verbose_name = 'Movimiento Bancario'
        verbose_name_plural = 'Libro Auxiliar de Bancos'

    def __str__(self):
        return f"{self.fecha_movimiento} - {self.tipo_movimiento} - ${self.debito or self.credito:,.2f}"
