"""
Modelo Django para IngresoProyectado
"""
from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal


class IngresoProyectado(models.Model):
    """
    Presupuesto de ingresos proyectado por rubro
    Equivalente a PAC (Presupuesto Anual de Caja) para ingresos
    """
    
    class EstadoProyeccion(models.TextChoices):
        PROYECTADO = "PROYECTADO", "Proyectado"
        AJUSTADO = "AJUSTADO", "Ajustado"
        CERRADO = "CERRADO", "Cerrado"
    
    empresa = models.ForeignKey(
        "comun.Empresa",
        on_delete=models.CASCADE,
        related_name="ingresos_proyectados",
        verbose_name="Empresa"
    )
    vigencia = models.ForeignKey(
        "comun.VigenciaFiscal",
        on_delete=models.CASCADE,
        related_name="ingresos_proyectados",
        verbose_name="Vigencia"
    )
    rubro_ingreso = models.ForeignKey(
        "presupuestal.RubroPresupuestal",
        on_delete=models.CASCADE,
        related_name="proyecciones",
        verbose_name="Rubro de Ingreso"
    )
    valor_proyectado = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Valor Proyectado"
    )
    valor_reconocido = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Valor Reconocido"
    )
    valor_recaudado = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Valor Recaudado"
    )
    saldo_por_reconocer = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Saldo por Reconocer"
    )
    saldo_por_recaudar = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Saldo por Recaudar"
    )
    estado = models.CharField(
        max_length=20,
        choices=EstadoProyeccion.choices,
        default=EstadoProyeccion.PROYECTADO,
        verbose_name="Estado"
    )
    observaciones = models.TextField(blank=True, null=True, verbose_name="Observaciones")
    
    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Creación")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Fecha de Actualización")
    created_by = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        related_name="ingresos_proyectados_creados",
        verbose_name="Creado por"
    )
    updated_by = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        related_name="ingresos_proyectados_actualizados",
        verbose_name="Actualizado por"
    )
    
    class Meta:
        db_table = "ingresoproyectado"
        verbose_name = "Ingreso Proyectado"
        verbose_name_plural = "Ingresos Proyectados"
        ordering = ["vigencia", "rubro_ingreso__codigo_completo"]
        unique_together = [["empresa", "vigencia", "rubro_ingreso"]]
        indexes = [
            models.Index(fields=["empresa", "vigencia"]),
            models.Index(fields=["rubro_ingreso", "estado"]),
        ]
    
    def __str__(self):
        return f"{self.rubro_ingreso.codigo} - {self.vigencia.anio}: ${self.valor_proyectado:,.2f}"
    
    def actualizar_saldos(self):
        """Recalcula saldos automáticamente"""
        self.saldo_por_reconocer = self.valor_proyectado - self.valor_reconocido
        self.saldo_por_recaudar = self.valor_reconocido - self.valor_recaudado
        self.save(update_fields=["saldo_por_reconocer", "saldo_por_recaudar", "updated_at"])
