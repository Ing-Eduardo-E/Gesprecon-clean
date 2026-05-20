"""
Modelo Django para IngresoReconocido (REC-YYYY-NNNN)
"""
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
from datetime import date


class IngresoReconocido(models.Model):
    """
    Reconocimiento de Ingreso - Documento REC-YYYY-NNNN
    Causa el derecho a cobro (equivalente al CDP en gastos)
    """
    
    class EstadoReconocimiento(models.TextChoices):
        RECONOCIDO = "RECONOCIDO", "Reconocido"
        RECAUDADO_PARCIAL = "RECAUDADO_PARCIAL", "Recaudado Parcial"
        RECAUDADO_TOTAL = "RECAUDADO_TOTAL", "Recaudado Total"
        ANULADO = "ANULADO", "Anulado"
    
    empresa = models.ForeignKey(
        "comun.Empresa",
        on_delete=models.CASCADE,
        related_name="ingresos_reconocidos",
        verbose_name="Empresa"
    )
    vigencia = models.ForeignKey(
        "comun.VigenciaFiscal",
        on_delete=models.CASCADE,
        related_name="ingresos_reconocidos",
        verbose_name="Vigencia"
    )
    numero_reconocimiento = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Número de Reconocimiento"
    )
    fecha_reconocimiento = models.DateField(verbose_name="Fecha de Reconocimiento")
    ingreso_proyectado = models.ForeignKey(
        "presupuestal.IngresoProyectado",
        on_delete=models.CASCADE,
        related_name="reconocimientos",
        verbose_name="Ingreso Proyectado"
    )
    rubro_ingreso = models.ForeignKey(
        "presupuestal.RubroPresupuestal",
        on_delete=models.CASCADE,
        related_name="reconocimientos",
        verbose_name="Rubro de Ingreso"
    )
    # Valor original (inmutable, guardado al crear)
    valor_original = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor Original",
        help_text="Valor inicial del reconocimiento (no se modifica)",
        null=True,  # null para permitir migración, luego se poblará
        blank=True
    )
    # Valor actual (puede modificarse con adiciones/reducciones)
    valor_reconocido = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor Reconocido"
    )
    # Total de modificaciones acumuladas
    total_modificaciones = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Total Modificaciones",
        help_text="Suma algebraica de adiciones y reducciones"
    )
    valor_recaudado = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Valor Recaudado"
    )
    saldo_por_recaudar = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        verbose_name="Saldo por Recaudar"
    )
    tercero = models.ForeignKey(
        "beneficiarios.Beneficiario",
        on_delete=models.PROTECT,
        related_name="ingresos_reconocidos",
        verbose_name="Tercero (Legacy)",
        blank=True,
        null=True,
        help_text="Campo legacy - usar 'deudor' en su lugar"
    )
    deudor = models.ForeignKey(
        "deudores.Deudor",
        on_delete=models.PROTECT,
        related_name="ingresos_reconocidos",
        verbose_name="Deudor",
        blank=True,
        null=True,
        help_text="Tercero que debe pagar el ingreso"
    )
    concepto = models.TextField(verbose_name="Concepto")
    numero_factura = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name="Número de Factura"
    )
    fecha_vencimiento = models.DateField(
        blank=True,
        null=True,
        verbose_name="Fecha de Vencimiento"
    )
    dias_vencidos = models.IntegerField(
        default=0,
        verbose_name="Días Vencidos"
    )
    estado = models.CharField(
        max_length=20,
        choices=EstadoReconocimiento.choices,
        default=EstadoReconocimiento.RECONOCIDO,
        verbose_name="Estado"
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
        related_name="ingresos_reconocidos_creados",
        verbose_name="Creado por"
    )
    updated_by = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        related_name="ingresos_reconocidos_actualizados",
        verbose_name="Actualizado por"
    )
    
    class Meta:
        db_table = "ingresoreconocido"
        verbose_name = "Ingreso Reconocido"
        verbose_name_plural = "Ingresos Reconocidos"
        ordering = ["-fecha_reconocimiento", "-numero_reconocimiento"]
        indexes = [
            models.Index(fields=["empresa", "vigencia"]),
            models.Index(fields=["numero_reconocimiento"]),
            models.Index(fields=["tercero", "estado"]),
            models.Index(fields=["rubro_ingreso", "estado"]),
            models.Index(fields=["fecha_vencimiento"]),
        ]
    
    def __str__(self):
        return f"{self.numero_reconocimiento} - ${self.valor_reconocido:,.2f}"
    
    def calcular_dias_vencidos(self):
        """Calcula días de mora para aging de cartera"""
        if self.fecha_vencimiento:
            hoy = date.today()
            if hoy > self.fecha_vencimiento:
                self.dias_vencidos = (hoy - self.fecha_vencimiento).days
            else:
                self.dias_vencidos = 0
            self.save(update_fields=["dias_vencidos", "updated_at"])
    
    def actualizar_saldo(self):
        """Recalcula saldo por recaudar"""
        self.saldo_por_recaudar = self.valor_reconocido - self.valor_recaudado
        self.save(update_fields=["saldo_por_recaudar", "updated_at"])
    
    def puede_modificarse(self):
        """Verifica si el reconocimiento puede ser modificado"""
        return self.estado in [
            self.EstadoReconocimiento.RECONOCIDO,
            self.EstadoReconocimiento.RECAUDADO_PARCIAL
        ]
    
    @property
    def tiene_modificaciones(self):
        """Indica si el reconocimiento ha sido modificado"""
        return self.total_modificaciones != Decimal("0.00")


class ModificacionReconocimiento(models.Model):
    """
    Historial de modificaciones a Reconocimientos de Ingreso
    
    Permite registrar adiciones y reducciones al valor reconocido,
    manteniendo trazabilidad completa para auditoría.
    """
    
    class TipoModificacion(models.TextChoices):
        ADICION = "ADICION", "Adición"
        REDUCCION = "REDUCCION", "Reducción"
    
    reconocimiento = models.ForeignKey(
        IngresoReconocido,
        on_delete=models.CASCADE,
        related_name="modificaciones",
        verbose_name="Reconocimiento"
    )
    numero_modificacion = models.CharField(
        max_length=30,
        unique=True,
        verbose_name="Número de Modificación",
        help_text="Formato: MOD-REC-YYYY-NNNN-N"
    )
    fecha_modificacion = models.DateField(verbose_name="Fecha de Modificación")
    tipo = models.CharField(
        max_length=10,
        choices=TipoModificacion.choices,
        verbose_name="Tipo de Modificación"
    )
    valor_modificacion = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor de la Modificación",
        help_text="Siempre positivo; el tipo indica si suma o resta"
    )
    # Valores antes y después para auditoría
    valor_anterior = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        verbose_name="Valor Anterior"
    )
    valor_nuevo = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        verbose_name="Valor Nuevo"
    )
    # Justificación
    justificacion = models.TextField(
        verbose_name="Justificación",
        help_text="Motivo de la modificación (ej: Incremento presupuestal por resolución X)"
    )
    documento_soporte = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Documento Soporte",
        help_text="Número de resolución, acuerdo, o documento que respalda la modificación"
    )
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")
    created_by = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        related_name="modificaciones_reconocimiento_creadas",
        verbose_name="Modificado por"
    )
    
    class Meta:
        db_table = "modificacionreconocimiento"
        verbose_name = "Modificación de Reconocimiento"
        verbose_name_plural = "Modificaciones de Reconocimientos"
        ordering = ["-fecha_modificacion", "-created_at"]
        indexes = [
            models.Index(fields=["reconocimiento", "fecha_modificacion"]),
            models.Index(fields=["numero_modificacion"]),
        ]
    
    def __str__(self):
        signo = "+" if self.tipo == self.TipoModificacion.ADICION else "-"
        return f"{self.numero_modificacion}: {signo}${self.valor_modificacion:,.2f}"
