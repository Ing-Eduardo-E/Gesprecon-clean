"""
Modelo Django: Comisión de Servicio (modelo principal del módulo de viáticos).

Flujo de estados:
BORRADOR → SOLICITADO → APROBADO → EN_COMISION → PENDIENTE_LEGALIZACION → LEGALIZADO
Cualquier estado pre-pago → ANULADO
"""
from django.db import models

from ...domain.enums.estado_comision import EstadoComision
from ...domain.enums.tipo_destino import TipoDestino, TipoTransporte


class ComisionServicio(models.Model):
    """Comisión de servicios con viáticos."""

    # ========================================
    # TENANT Y VIGENCIA
    # ========================================
    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='comisiones_servicio',
    )
    vigencia = models.ForeignKey(
        'comun.VigenciaFiscal',
        on_delete=models.CASCADE,
        related_name='comisiones_servicio',
    )

    # ========================================
    # IDENTIFICACIÓN
    # ========================================
    numero = models.CharField(max_length=20, help_text='Auto: COM-2026-001')

    # ========================================
    # EMPLEADO COMISIONADO (snapshots al momento de crear)
    # ========================================
    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.PROTECT,
        related_name='comisiones',
    )
    cargo_empleado = models.CharField(max_length=200)
    salario_base_empleado = models.DecimalField(max_digits=15, decimal_places=2)

    # ========================================
    # DESTINO
    # ========================================
    tipo_destino = models.CharField(
        max_length=20,
        choices=TipoDestino.CHOICES,
    )
    municipio_destino = models.CharField(max_length=200)
    departamento_destino = models.CharField(max_length=100)

    # ========================================
    # COMISIÓN
    # ========================================
    objeto_comision = models.TextField()
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    dias_comision = models.PositiveIntegerField()
    pernocta = models.BooleanField(default=True)

    # ========================================
    # CÁLCULO ECONÓMICO
    # ========================================
    valor_diario_viatico = models.DecimalField(max_digits=12, decimal_places=2)
    factor_pernoctacion = models.DecimalField(
        max_digits=3, decimal_places=2, default=1.00,
        help_text='1.00 si pernocta, 0.50 si no',
    )
    subtotal_viaticos = models.DecimalField(max_digits=15, decimal_places=2)

    # ========================================
    # TRANSPORTE (opcional, mismo rubro)
    # ========================================
    incluye_transporte = models.BooleanField(default=False)
    tipo_transporte = models.CharField(
        max_length=20,
        blank=True,
        choices=TipoTransporte.CHOICES,
    )
    valor_transporte = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # ========================================
    # TOTAL
    # ========================================
    valor_total = models.DecimalField(max_digits=15, decimal_places=2)

    # ========================================
    # ESTADO
    # ========================================
    estado = models.CharField(
        max_length=25,
        choices=EstadoComision.CHOICES,
        default=EstadoComision.BORRADOR,
    )

    # ========================================
    # DOCUMENTOS PRESUPUESTALES (patrón nómina)
    # ========================================
    cdp_viatico = models.ForeignKey(
        'presupuestal.CertificadoDisponibilidadPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='comisiones_viaticos',
    )
    rp_viatico = models.ForeignKey(
        'presupuestal.RegistroPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='comisiones_viaticos',
    )
    op_viatico = models.ForeignKey(
        'presupuestal.ObligacionPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='comisiones_viaticos',
    )
    pp_viatico = models.ForeignKey(
        'presupuestal.PagoPresupuestal',
        on_delete=models.SET_NULL, null=True, blank=True,
        related_name='comisiones_viaticos',
    )
    documentos_certificados = models.BooleanField(default=False)

    # ========================================
    # RESOLUCIÓN DE COMISIÓN
    # ========================================
    numero_resolucion = models.CharField(max_length=50, blank=True)
    fecha_resolucion = models.DateField(null=True, blank=True)

    # ========================================
    # LEGALIZACIÓN
    # ========================================
    fecha_retorno = models.DateField(null=True, blank=True)
    fecha_limite_legalizacion = models.DateField(null=True, blank=True)
    informe_ejecutivo = models.TextField(blank=True)
    legalizado_a_tiempo = models.BooleanField(null=True)
    valor_reintegro = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # ========================================
    # AUDITORÍA
    # ========================================
    solicitado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.PROTECT,
        related_name='comisiones_solicitadas',
    )
    aprobado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='comisiones_aprobadas',
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'viaticos_comision_servicio'
        ordering = ['-fecha_creacion']
        verbose_name = 'Comisión de servicio'
        verbose_name_plural = 'Comisiones de servicio'
        constraints = [
            models.UniqueConstraint(
                fields=['empresa', 'vigencia', 'numero'],
                name='uniq_comision_empresa_vigencia_numero',
            ),
        ]

    def __str__(self):
        return f"{self.numero} - {self.empleado} ({self.get_estado_display()})"

    def puede_transitar_a(self, nuevo_estado: str) -> bool:
        return EstadoComision.puede_transitar(self.estado, nuevo_estado)

    @property
    def es_editable(self) -> bool:
        return EstadoComision.es_editable(self.estado)
