"""
Modelos para Libros Auxiliares adicionales
Caja, Cuentas por Cobrar, Cuentas por Pagar
"""

from django.db import models
from decimal import Decimal
from apps.comun.models import Empresa
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable
from apps.beneficiarios.models.beneficiario import Beneficiario
from django.contrib.auth import get_user_model

User = get_user_model()


class TipoMovimientoCaja(models.TextChoices):
    """Tipos de movimiento de caja"""
    INGRESO = 'INGRESO', 'Ingreso a Caja'
    EGRESO = 'EGRESO', 'Egreso de Caja'
    APERTURA = 'APERTURA', 'Apertura de Caja'
    CIERRE = 'CIERRE', 'Cierre de Caja'


class LibroAuxiliarCaja(models.Model):
    """
    Libro Auxiliar de Caja
    Registro de movimientos de efectivo en caja
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='libro_caja'
    )
    fecha_movimiento = models.DateField()
    tipo_movimiento = models.CharField(
        max_length=20,
        choices=TipoMovimientoCaja.choices
    )
    comprobante = models.ForeignKey(
        'ComprobanteContable',
        on_delete=models.CASCADE,
        related_name='movimientos_caja',
        null=True,
        blank=True
    )
    numero_documento = models.CharField(
        max_length=50,
        help_text="Número de recibo o comprobante"
    )
    beneficiario = models.CharField(
        max_length=200,
        help_text="Nombre de quien entrega o recibe"
    )
    concepto = models.TextField()
    ingreso = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0
    )
    egreso = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0
    )
    saldo = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        help_text="Saldo después del movimiento"
    )
    responsable = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='movimientos_caja',
        help_text="Cajero responsable"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_libro_auxiliar_caja'
        ordering = ['fecha_movimiento', 'id']
        indexes = [
            models.Index(fields=['empresa', 'fecha_movimiento']),
            models.Index(fields=['tipo_movimiento']),
        ]
        verbose_name = 'Movimiento de Caja'
        verbose_name_plural = 'Libro Auxiliar de Caja'

    def __str__(self):
        return f"{self.fecha_movimiento} - {self.tipo_movimiento} - ${self.ingreso or self.egreso:,.2f}"


class EstadoCuentaPorCobrar(models.TextChoices):
    """Estados de una cuenta por cobrar"""
    VIGENTE = 'VIGENTE', 'Vigente'
    VENCIDA = 'VENCIDA', 'Vencida'
    CANCELADA = 'CANCELADA', 'Cancelada'
    INCOBRABLE = 'INCOBRABLE', 'Incobrable'


class CuentaPorCobrar(models.Model):
    """
    Cuenta por Cobrar
    Registro de deudas de clientes
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='cuentas_por_cobrar'
    )
    cliente = models.ForeignKey(
        Beneficiario,
        on_delete=models.PROTECT,
        related_name='cuentas_por_cobrar'
    )
    numero_factura = models.CharField(
        max_length=50,
        unique=True
    )
    fecha_emision = models.DateField()
    fecha_vencimiento = models.DateField()
    valor_total = models.DecimalField(
        max_digits=15,
        decimal_places=2
    )
    valor_pagado = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0
    )
    saldo_pendiente = models.DecimalField(
        max_digits=15,
        decimal_places=2
    )
    estado = models.CharField(
        max_length=20,
        choices=EstadoCuentaPorCobrar.choices,
        default=EstadoCuentaPorCobrar.VIGENTE
    )
    dias_vencidos = models.IntegerField(
        default=0,
        help_text="Días transcurridos desde el vencimiento"
    )
    observaciones = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_cuenta_por_cobrar'
        ordering = ['-fecha_emision']
        indexes = [
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['cliente']),
            models.Index(fields=['fecha_vencimiento']),
        ]
        verbose_name = 'Cuenta por Cobrar'
        verbose_name_plural = 'Cuentas por Cobrar'

    def __str__(self):
        return f"{self.numero_factura} - {self.cliente} - ${self.saldo_pendiente:,.2f}"
    
    def calcular_dias_vencidos(self):
        """Calcula los días vencidos desde la fecha de vencimiento"""
        from datetime import date
        if self.fecha_vencimiento < date.today():
            return (date.today() - self.fecha_vencimiento).days
        return 0
    
    def actualizar_estado(self):
        """Actualiza el estado según el saldo y días vencidos"""
        if self.saldo_pendiente == 0:
            self.estado = EstadoCuentaPorCobrar.CANCELADA
        elif self.estado == EstadoCuentaPorCobrar.INCOBRABLE:
            pass  # Mantener estado incobrable
        elif self.dias_vencidos > 0:
            self.estado = EstadoCuentaPorCobrar.VENCIDA
        else:
            self.estado = EstadoCuentaPorCobrar.VIGENTE


class TipoMovimientoCxC(models.TextChoices):
    """Tipos de movimiento en cuentas por cobrar"""
    FACTURA = 'FACTURA', 'Factura'
    ABONO = 'ABONO', 'Abono'
    NOTA_CREDITO = 'NOTA_CREDITO', 'Nota Crédito'
    PROVISION = 'PROVISION', 'Provisión Incobrables'


class MovimientoCxC(models.Model):
    """
    Movimiento de Cuenta por Cobrar
    Registro de transacciones sobre una CxC
    """
    cuenta_por_cobrar = models.ForeignKey(
        CuentaPorCobrar,
        on_delete=models.CASCADE,
        related_name='movimientos'
    )
    fecha = models.DateField()
    tipo = models.CharField(
        max_length=20,
        choices=TipoMovimientoCxC.choices
    )
    valor = models.DecimalField(
        max_digits=15,
        decimal_places=2
    )
    comprobante = models.ForeignKey(
        'ComprobanteContable',
        on_delete=models.CASCADE,
        related_name='movimientos_cxc',
        null=True,
        blank=True
    )
    observaciones = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'contabilidad_movimiento_cxc'
        ordering = ['-fecha']
        verbose_name = 'Movimiento CxC'
        verbose_name_plural = 'Movimientos CxC'

    def __str__(self):
        return f"{self.fecha} - {self.tipo} - ${self.valor:,.2f}"


class EstadoCuentaPorPagar(models.TextChoices):
    """Estados de una cuenta por pagar"""
    PENDIENTE = 'PENDIENTE', 'Pendiente'
    PARCIAL = 'PARCIAL', 'Pago Parcial'
    PAGADA = 'PAGADA', 'Pagada'
    ANULADA = 'ANULADA', 'Anulada'


class CuentaPorPagar(models.Model):
    """
    Cuenta por Pagar
    Registro de obligaciones con proveedores
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='cuentas_por_pagar'
    )
    proveedor = models.ForeignKey(
        Beneficiario,
        on_delete=models.PROTECT,
        related_name='cuentas_por_pagar'
    )
    numero_factura = models.CharField(
        max_length=50
    )
    fecha_factura = models.DateField()
    fecha_vencimiento = models.DateField()
    valor_total = models.DecimalField(
        max_digits=15,
        decimal_places=2
    )
    valor_pagado = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0
    )
    saldo_pendiente = models.DecimalField(
        max_digits=15,
        decimal_places=2
    )
    estado = models.CharField(
        max_length=20,
        choices=EstadoCuentaPorPagar.choices,
        default=EstadoCuentaPorPagar.PENDIENTE
    )
    dias_para_vencimiento = models.IntegerField(
        default=0,
        help_text="Días hasta el vencimiento (negativo si vencido)"
    )
    observaciones = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contabilidad_cuenta_por_pagar'
        ordering = ['fecha_vencimiento']
        indexes = [
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['proveedor']),
            models.Index(fields=['fecha_vencimiento']),
        ]
        verbose_name = 'Cuenta por Pagar'
        verbose_name_plural = 'Cuentas por Pagar'
        unique_together = [['empresa', 'proveedor', 'numero_factura']]

    def __str__(self):
        return f"{self.numero_factura} - {self.proveedor} - ${self.saldo_pendiente:,.2f}"
    
    def calcular_dias_para_vencimiento(self):
        """Calcula los días hasta el vencimiento"""
        from datetime import date
        return (self.fecha_vencimiento - date.today()).days
    
    def actualizar_estado(self):
        """Actualiza el estado según el saldo"""
        if self.saldo_pendiente == 0:
            self.estado = EstadoCuentaPorPagar.PAGADA
        elif self.valor_pagado > 0:
            self.estado = EstadoCuentaPorPagar.PARCIAL
        elif self.estado != EstadoCuentaPorPagar.ANULADA:
            self.estado = EstadoCuentaPorPagar.PENDIENTE


class TipoMovimientoCxP(models.TextChoices):
    """Tipos de movimiento en cuentas por pagar"""
    FACTURA = 'FACTURA', 'Factura'
    PAGO = 'PAGO', 'Pago'
    NOTA_DEBITO = 'NOTA_DEBITO', 'Nota Débito'
    DESCUENTO = 'DESCUENTO', 'Descuento'


class MovimientoCxP(models.Model):
    """
    Movimiento de Cuenta por Pagar
    Registro de transacciones sobre una CxP
    """
    cuenta_por_pagar = models.ForeignKey(
        CuentaPorPagar,
        on_delete=models.CASCADE,
        related_name='movimientos'
    )
    fecha = models.DateField()
    tipo = models.CharField(
        max_length=20,
        choices=TipoMovimientoCxP.choices
    )
    valor = models.DecimalField(
        max_digits=15,
        decimal_places=2
    )
    comprobante = models.ForeignKey(
        'ComprobanteContable',
        on_delete=models.CASCADE,
        related_name='movimientos_cxp',
        null=True,
        blank=True
    )
    observaciones = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'contabilidad_movimiento_cxp'
        ordering = ['-fecha']
        verbose_name = 'Movimiento CxP'
        verbose_name_plural = 'Movimientos CxP'

    def __str__(self):
        return f"{self.fecha} - {self.tipo} - ${self.valor:,.2f}"
