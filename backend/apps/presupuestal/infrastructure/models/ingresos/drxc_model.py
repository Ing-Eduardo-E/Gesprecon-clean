"""
Modelo DRXC - Documento de Recaudo por Clasificar
Registro temporal de ingresos pendientes de clasificación presupuestal.

Flujo: Extracto bancario → DRXC → Clasificación → IngresoRecaudado
"""
from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from decimal import Decimal


class EstadoDRXC(models.TextChoices):
    PENDIENTE = "PENDIENTE", "Pendiente de Clasificar"
    CLASIFICADO_PARCIAL = "CLASIFICADO_PARCIAL", "Clasificado Parcialmente"
    CLASIFICADO = "CLASIFICADO", "Clasificado Totalmente"
    ANULADO = "ANULADO", "Anulado"


class OrigenRecaudo(models.TextChoices):
    EXTRACTO_BANCARIO = "EXTRACTO_BANCARIO", "Extracto Bancario"
    CONSIGNACION = "CONSIGNACION", "Consignación Directa"
    TRANSFERENCIA = "TRANSFERENCIA", "Transferencia Electrónica"
    PSE = "PSE", "Pago PSE"
    EFECTIVO = "EFECTIVO", "Recaudo en Efectivo"
    OTRO = "OTRO", "Otro"


class DocumentoRecaudoPorClasificar(models.Model):
    """
    DRXC - Documento de Recaudo por Clasificar (DRXC-YYYY-NNNN)
    Cuando la entidad recibe dinero pero no puede identificar inmediatamente
    a qué rubro de ingreso corresponde, se crea un DRXC. Luego se clasifica
    vinculándolo a un IngresoReconocido y generando un IngresoRecaudado.
    """

    empresa = models.ForeignKey(
        "comun.Empresa",
        on_delete=models.CASCADE,
        related_name="drxc_documentos",
        verbose_name="Empresa",
    )
    vigencia = models.ForeignKey(
        "comun.VigenciaFiscal",
        on_delete=models.CASCADE,
        related_name="drxc_documentos",
        verbose_name="Vigencia",
    )
    numero_drxc = models.CharField(
        max_length=20,
        verbose_name="Número DRXC",
        help_text="Formato: DRXC-YYYY-NNNN",
    )
    fecha_recaudo = models.DateField(verbose_name="Fecha de Recaudo")
    fecha_registro = models.DateField(
        auto_now_add=True,
        verbose_name="Fecha de Registro",
    )
    valor_total = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor Total",
    )
    valor_clasificado = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Valor Clasificado",
    )
    valor_pendiente = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Valor Pendiente",
    )
    estado = models.CharField(
        max_length=25,
        choices=EstadoDRXC.choices,
        default=EstadoDRXC.PENDIENTE,
        verbose_name="Estado",
    )
    origen_recaudo = models.CharField(
        max_length=25,
        choices=OrigenRecaudo.choices,
        verbose_name="Origen del Recaudo",
    )
    referencia_bancaria = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Referencia Bancaria",
    )
    cuenta_bancaria = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Cuenta Bancaria",
    )
    entidad_bancaria = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Entidad Bancaria",
    )
    tercero_nombre = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="Nombre del Tercero",
    )
    tercero_identificacion = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Identificación del Tercero",
    )
    concepto = models.TextField(
        blank=True,
        verbose_name="Concepto",
    )
    observaciones = models.TextField(
        blank=True,
        verbose_name="Observaciones",
    )
    registrado_por = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.PROTECT,
        related_name="drxc_registrados",
        verbose_name="Registrado por",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "presupuestal_drxc"
        verbose_name = "Documento de Recaudo por Clasificar"
        verbose_name_plural = "Documentos de Recaudo por Clasificar"
        ordering = ["-fecha_recaudo", "-numero_drxc"]
        constraints = [
            models.UniqueConstraint(
                fields=["empresa", "numero_drxc"],
                name="unique_drxc_empresa",
            )
        ]

    def __str__(self):
        return f"{self.numero_drxc} - ${self.valor_total:,.2f} ({self.get_estado_display()})"

    def save(self, *args, **kwargs):
        self.valor_pendiente = self.valor_total - self.valor_clasificado
        if not self.numero_drxc:
            self.numero_drxc = self._generar_numero()
        super().save(*args, **kwargs)

    def _generar_numero(self):
        from django.utils import timezone

        anio = self.vigencia.anio if self.vigencia_id else timezone.now().year
        ultimo = (
            DocumentoRecaudoPorClasificar.objects.filter(
                empresa=self.empresa,
                numero_drxc__startswith=f"DRXC-{anio}-",
            )
            .order_by("-numero_drxc")
            .first()
        )
        if ultimo:
            try:
                ultimo_num = int(ultimo.numero_drxc.split("-")[-1])
                nuevo_num = ultimo_num + 1
            except (ValueError, IndexError):
                nuevo_num = 1
        else:
            nuevo_num = 1
        return f"DRXC-{anio}-{nuevo_num:04d}"

    def clasificar_parcial(self, valor):
        """Clasifica parcial o totalmente el DRXC"""
        if self.estado == EstadoDRXC.ANULADO:
            raise ValidationError("No se puede clasificar un DRXC anulado")
        if self.estado == EstadoDRXC.CLASIFICADO:
            raise ValidationError("El DRXC ya está completamente clasificado")
        if valor <= Decimal("0.00"):
            raise ValidationError("El valor a clasificar debe ser mayor a cero")
        if valor > self.valor_pendiente:
            raise ValidationError(
                f"El valor a clasificar (${valor:,.2f}) excede el pendiente (${self.valor_pendiente:,.2f})"
            )
        self.valor_clasificado += valor
        self.valor_pendiente = self.valor_total - self.valor_clasificado
        if self.valor_pendiente == Decimal("0.00"):
            self.estado = EstadoDRXC.CLASIFICADO
        else:
            self.estado = EstadoDRXC.CLASIFICADO_PARCIAL
        self.save()

    def anular(self, motivo=""):
        """Anula el DRXC si no tiene clasificaciones"""
        if self.estado == EstadoDRXC.ANULADO:
            raise ValidationError("El DRXC ya está anulado")
        if self.valor_clasificado > Decimal("0.00"):
            raise ValidationError(
                "No se puede anular un DRXC que ya tiene clasificaciones. "
                "Primero anule las clasificaciones existentes."
            )
        self.estado = EstadoDRXC.ANULADO
        if motivo:
            self.observaciones = f"{self.observaciones}\n[ANULADO] {motivo}".strip()
        self.save()


class ClasificacionDRXC(models.Model):
    """
    Tabla puente entre DRXC e IngresoRecaudado.
    Cada clasificación vincula un monto del DRXC a un rubro de ingreso
    y opcionalmente genera un IngresoRecaudado.
    """

    drxc = models.ForeignKey(
        DocumentoRecaudoPorClasificar,
        on_delete=models.CASCADE,
        related_name="clasificaciones",
        verbose_name="DRXC",
    )
    rubro_ingreso = models.ForeignKey(
        "presupuestal.RubroPresupuestal",
        on_delete=models.PROTECT,
        related_name="clasificaciones_drxc",
        verbose_name="Rubro de Ingreso",
    )
    ingreso_reconocido = models.ForeignKey(
        "presupuestal.IngresoReconocido",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="clasificaciones_drxc",
        verbose_name="Ingreso Reconocido",
    )
    ingreso_recaudado = models.ForeignKey(
        "presupuestal.IngresoRecaudado",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="clasificaciones_drxc",
        verbose_name="Ingreso Recaudado Generado",
    )
    valor = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor Clasificado",
    )
    observaciones = models.TextField(
        blank=True,
        verbose_name="Observaciones",
    )
    clasificado_por = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.PROTECT,
        related_name="clasificaciones_drxc",
        verbose_name="Clasificado por",
    )
    fecha_clasificacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de Clasificación",
    )

    class Meta:
        db_table = "presupuestal_clasificacion_drxc"
        verbose_name = "Clasificación DRXC"
        verbose_name_plural = "Clasificaciones DRXC"
        ordering = ["-fecha_clasificacion"]

    def __str__(self):
        return (
            f"Clasificación {self.drxc.numero_drxc} → "
            f"{self.rubro_ingreso.codigo_completo} (${self.valor:,.2f})"
        )
