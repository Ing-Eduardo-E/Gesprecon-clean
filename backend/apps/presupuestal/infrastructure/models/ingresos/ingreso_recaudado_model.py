"""
Modelo Django para IngresoRecaudado (RCA-YYYY-NNNN)
"""
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


class IngresoRecaudado(models.Model):
    """
    Recaudo de Ingreso - Documento RCA-YYYY-NNNN
    Registra el ingreso efectivo de dinero (equivalente a Obligación en gastos)
    """
    
    class EstadoRecaudo(models.TextChoices):
        RECAUDADO = "RECAUDADO", "Recaudado"
        CONCILIADO = "CONCILIADO", "Conciliado"
        ANULADO = "ANULADO", "Anulado"
    
    class MedioPago(models.TextChoices):
        EFECTIVO = "EFECTIVO", "Efectivo"
        TRANSFERENCIA = "TRANSFERENCIA", "Transferencia"
        CHEQUE = "CHEQUE", "Cheque"
        PSE = "PSE", "PSE"
        DATAFONO = "DATAFONO", "Datafono"
        CONSIGNACION = "CONSIGNACION", "Consignación"
        OTROS = "OTROS", "Otros"
    
    empresa = models.ForeignKey(
        "comun.Empresa",
        on_delete=models.CASCADE,
        related_name="ingresos_recaudados",
        verbose_name="Empresa"
    )
    vigencia = models.ForeignKey(
        "comun.VigenciaFiscal",
        on_delete=models.CASCADE,
        related_name="ingresos_recaudados",
        verbose_name="Vigencia"
    )
    numero_recaudo = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Número de Recaudo"
    )
    fecha_recaudo = models.DateField(verbose_name="Fecha de Recaudo")
    ingreso_reconocido = models.ForeignKey(
        "presupuestal.IngresoReconocido",
        on_delete=models.CASCADE,
        related_name="recaudos",
        verbose_name="Ingreso Reconocido"
    )
    rubro_ingreso = models.ForeignKey(
        "presupuestal.RubroPresupuestal",
        on_delete=models.CASCADE,
        related_name="recaudos",
        verbose_name="Rubro de Ingreso"
    )
    valor_recaudado = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor Recaudado"
    )
    tercero = models.ForeignKey(
        "beneficiarios.Beneficiario",
        on_delete=models.PROTECT,
        related_name="ingresos_recaudados",
        verbose_name="Tercero Pagador",
        blank=True,
        null=True,
        help_text="Tercero que realiza el pago (derivado del reconocimiento o deudor)"
    )
    medio_pago = models.CharField(
        max_length=20,
        choices=MedioPago.choices,
        verbose_name="Medio de Pago"
    )
    numero_transaccion = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Número de Transacción"
    )
    banco = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Banco"
    )
    cuenta_bancaria = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Cuenta Bancaria"
    )
    concepto = models.TextField(verbose_name="Concepto")
    estado = models.CharField(
        max_length=20,
        choices=EstadoRecaudo.choices,
        default=EstadoRecaudo.RECAUDADO,
        verbose_name="Estado"
    )
    fecha_conciliacion = models.DateField(
        blank=True,
        null=True,
        verbose_name="Fecha de Conciliación"
    )
    observaciones = models.TextField(blank=True, null=True, verbose_name="Observaciones")
    
    # Anulación
    fecha_anulacion = models.DateField(blank=True, null=True, verbose_name="Fecha de Anulación")
    motivo_anulacion = models.TextField(blank=True, null=True, verbose_name="Motivo de Anulación")
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Fecha de Actualización")
    created_by = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        related_name="ingresos_recaudados_creados",
        verbose_name="Creado por"
    )
    updated_by = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        related_name="ingresos_recaudados_actualizados",
        verbose_name="Actualizado por"
    )
    
    class Meta:
        db_table = "ingresorecaudado"
        verbose_name = "Ingreso Recaudado"
        verbose_name_plural = "Ingresos Recaudados"
        ordering = ["-fecha_recaudo", "-numero_recaudo"]
        indexes = [
            models.Index(fields=["empresa", "vigencia"]),
            models.Index(fields=["numero_recaudo"]),
            models.Index(fields=["ingreso_reconocido", "estado"]),
            models.Index(fields=["tercero", "estado"]),
            models.Index(fields=["rubro_ingreso", "estado"]),
            models.Index(fields=["fecha_recaudo"]),
        ]
    
    def __str__(self):
        return f"{self.numero_recaudo} - ${self.valor_recaudado:,.2f}"
