"""Modelos del núcleo contable (PUC, comprobantes, asientos, períodos)."""

from __future__ import annotations

from decimal import Decimal

from django.db import models

from common.models import AuditedModel, TenantOwnedModel, TimestampedModel, UUIDPKModel


class Naturaleza(models.TextChoices):
    DEBITO = "DEBITO", "Débito"
    CREDITO = "CREDITO", "Crédito"


class EstadoComprobante(models.TextChoices):
    BORRADOR = "BORRADOR", "Borrador"
    CONTABILIZADO = "CONTABILIZADO", "Contabilizado"
    ANULADO = "ANULADO", "Anulado"


class EstadoPeriodo(models.TextChoices):
    ABIERTA = "ABIERTA", "Abierta"
    CERRADA = "CERRADA", "Cerrada"


class OrigenReferencia(models.TextChoices):
    MANUAL = "MANUAL", "Manual"
    PRESUPUESTO_OP = "PRESUPUESTO_OP", "Presupuesto — OP"
    PRESUPUESTO_PP = "PRESUPUESTO_PP", "Presupuesto — PP"
    PRESUPUESTO_INGRESO_REC = "PRESUPUESTO_INGRESO_REC", "Presupuesto — Ingreso reconocido"
    PRESUPUESTO_INGRESO_RECAUD = "PRESUPUESTO_INGRESO_RECAUD", "Presupuesto — Ingreso recaudado"
    NOMINA = "NOMINA", "Nómina"
    PROCUREMENT = "PROCUREMENT", "Procurement"
    CIERRE_ANUAL = "CIERRE_ANUAL", "Cierre anual"
    APERTURA = "APERTURA", "Apertura de vigencia"


# ----------------------------------------------------------------------
# Plan Único de Cuentas (PUC)
# ----------------------------------------------------------------------


class PlanCuentas(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    codigo = models.CharField(max_length=32)
    nombre = models.CharField(max_length=255)
    naturaleza = models.CharField(max_length=10, choices=Naturaleza.choices)
    nivel = models.PositiveSmallIntegerField(default=1)
    padre = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="hijas",
    )
    es_imputable = models.BooleanField(
        default=True,
        help_text="True si admite movimientos directos (cuenta hoja).",
    )
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "contabilidad_plan_cuentas"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "codigo"],
                name="cont_puc_tenant_codigo_uq",
            ),
        ]
        indexes = [
            models.Index(fields=["tenant_id", "codigo"], name="cont_puc_t_cod_idx"),
        ]
        ordering = ["codigo"]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.codigo} {self.nombre}"


# ----------------------------------------------------------------------
# Tipo de Comprobante
# ----------------------------------------------------------------------


class TipoComprobante(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    codigo = models.CharField(max_length=10)
    nombre = models.CharField(max_length=120)
    consecutivo_actual = models.PositiveIntegerField(default=0)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "contabilidad_tipo_comprobante"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "codigo"],
                name="cont_tipo_tenant_codigo_uq",
            ),
        ]
        ordering = ["codigo"]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.codigo} {self.nombre}"


# ----------------------------------------------------------------------
# Período contable
# ----------------------------------------------------------------------


class PeriodoContable(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    vigencia = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField()
    estado = models.CharField(
        max_length=10,
        choices=EstadoPeriodo.choices,
        default=EstadoPeriodo.ABIERTA,
    )
    fecha_apertura = models.DateField(null=True, blank=True)
    fecha_cierre = models.DateField(null=True, blank=True)
    cerrado_by = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "contabilidad_periodo"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "vigencia", "mes"],
                name="cont_periodo_tenant_vig_mes_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "vigencia", "mes"],
                name="cont_periodo_tvm_idx",
            ),
        ]
        ordering = ["vigencia", "mes"]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.vigencia}-{self.mes:02d} ({self.estado})"

    @property
    def esta_cerrada(self) -> bool:
        return self.estado == EstadoPeriodo.CERRADA


# ----------------------------------------------------------------------
# Configuración contable (singleton por tenant)
# ----------------------------------------------------------------------


class ConfiguracionContable(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    cuenta_caja = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="config_caja",
    )
    cuenta_banco = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="config_banco",
    )
    cuenta_gasto_general = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="config_gasto",
    )
    cuenta_gasto_nomina = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="config_gasto_nomina",
    )
    cuenta_por_pagar_nomina = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="config_por_pagar_nomina",
    )
    cuenta_aportes_patronales = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="config_aportes_patronales",
    )
    cuenta_por_pagar_pila = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="config_por_pagar_pila",
    )
    cuenta_por_pagar = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="config_por_pagar",
    )
    cuenta_ingresos = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="config_ingresos",
    )
    cuenta_por_cobrar = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="config_por_cobrar",
    )

    class Meta:
        db_table = "contabilidad_configuracion"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id"],
                name="cont_config_tenant_uq",
            ),
        ]


# ----------------------------------------------------------------------
# Comprobante contable + Asientos
# ----------------------------------------------------------------------


class ComprobanteContable(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    tipo = models.ForeignKey(
        TipoComprobante,
        on_delete=models.PROTECT,
        related_name="comprobantes",
    )
    numero = models.PositiveIntegerField()
    fecha = models.DateField()
    vigencia = models.PositiveIntegerField(db_index=True)
    mes = models.PositiveSmallIntegerField()
    periodo = models.ForeignKey(
        PeriodoContable,
        on_delete=models.PROTECT,
        related_name="comprobantes",
    )
    concepto = models.TextField()
    estado = models.CharField(
        max_length=20,
        choices=EstadoComprobante.choices,
        default=EstadoComprobante.BORRADOR,
        db_index=True,
    )

    origen_referencia = models.CharField(
        max_length=30,
        choices=OrigenReferencia.choices,
        default=OrigenReferencia.MANUAL,
    )
    origen_id = models.CharField(max_length=64, blank=True, default="")

    contabilizado_at = models.DateTimeField(null=True, blank=True)
    contabilizado_by = models.UUIDField(null=True, blank=True)
    anulado_at = models.DateTimeField(null=True, blank=True)
    anulado_by = models.UUIDField(null=True, blank=True)
    motivo_anulacion = models.TextField(blank=True, default="")

    class Meta:
        db_table = "contabilidad_comprobante"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "tipo", "numero", "vigencia"],
                name="cont_comp_tenant_tipo_num_vig_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "vigencia", "mes"],
                name="cont_comp_tvm_idx",
            ),
            models.Index(
                fields=["tenant_id", "estado"],
                name="cont_comp_estado_idx",
            ),
        ]
        ordering = ["-fecha", "-numero"]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.tipo.codigo}-{self.numero}/{self.vigencia}"

    # ---- Totales ----
    def total_debito(self) -> Decimal:
        return self.asientos.aggregate(s=models.Sum("debito"))["s"] or Decimal("0.00")

    def total_credito(self) -> Decimal:
        return self.asientos.aggregate(s=models.Sum("credito"))["s"] or Decimal("0.00")

    def diferencia(self) -> Decimal:
        return self.total_debito() - self.total_credito()


class TipoMovimientoLibro(models.TextChoices):
    NORMAL = "NORMAL", "Movimiento normal"
    REVERSO = "REVERSO", "Reverso por anulación"


class AsientoContable(UUIDPKModel, TenantOwnedModel, TimestampedModel):
    comprobante = models.ForeignKey(
        ComprobanteContable,
        on_delete=models.CASCADE,
        related_name="asientos",
    )
    cuenta = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        related_name="asientos",
    )
    debito = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    credito = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    detalle = models.CharField(max_length=500, blank=True, default="")
    tercero_id = models.UUIDField(null=True, blank=True)
    centro_costo_id = models.UUIDField(null=True, blank=True)
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "contabilidad_asiento"
        indexes = [
            models.Index(
                fields=["tenant_id", "comprobante"],
                name="cont_asiento_tc_idx",
            ),
            models.Index(
                fields=["tenant_id", "cuenta"],
                name="cont_asiento_tcuenta_idx",
            ),
        ]
        ordering = ["comprobante_id", "orden"]


# ----------------------------------------------------------------------
# Libros contables (F3.5.c)
# ----------------------------------------------------------------------


class LibroDiario(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    comprobante = models.ForeignKey(
        ComprobanteContable,
        on_delete=models.PROTECT,
        related_name="lineas_diario",
    )
    asiento = models.ForeignKey(
        AsientoContable,
        on_delete=models.PROTECT,
        related_name="lineas_diario",
    )
    cuenta = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        related_name="lineas_diario",
    )
    fecha = models.DateField(db_index=True)
    vigencia = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField()
    debito = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    credito = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    detalle = models.CharField(max_length=500, blank=True, default="")
    tercero_id = models.UUIDField(null=True, blank=True)
    centro_costo_id = models.UUIDField(null=True, blank=True)
    tipo_movimiento = models.CharField(
        max_length=10,
        choices=TipoMovimientoLibro.choices,
        default=TipoMovimientoLibro.NORMAL,
        db_index=True,
    )
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "contabilidad_libro_diario"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "asiento", "tipo_movimiento"],
                name="cont_diario_asiento_tipo_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "vigencia", "mes"],
                name="cont_diario_tvm_idx",
            ),
            models.Index(
                fields=["tenant_id", "cuenta", "fecha"],
                name="cont_diario_cuenta_fecha_idx",
            ),
            models.Index(
                fields=["tenant_id", "comprobante"],
                name="cont_diario_compr_idx",
            ),
        ]
        ordering = ["fecha", "comprobante_id", "orden"]


class LibroMayor(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    cuenta = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        related_name="mayor",
    )
    vigencia = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField()
    debitos = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    creditos = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    saldo = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        db_table = "contabilidad_libro_mayor"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "cuenta", "vigencia", "mes"],
                name="cont_mayor_cuenta_periodo_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "vigencia", "mes"],
                name="cont_mayor_tvm_idx",
            ),
            models.Index(
                fields=["tenant_id", "cuenta"],
                name="cont_mayor_cuenta_idx",
            ),
        ]
        ordering = ["vigencia", "mes", "cuenta_id"]


class LibroAuxiliarBancos(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    cuenta = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        related_name="aux_bancos",
    )
    comprobante = models.ForeignKey(
        ComprobanteContable,
        on_delete=models.PROTECT,
        related_name="aux_bancos",
    )
    asiento = models.ForeignKey(
        AsientoContable,
        on_delete=models.PROTECT,
        related_name="aux_bancos",
    )
    fecha = models.DateField(db_index=True)
    vigencia = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField()
    debito = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    credito = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    detalle = models.CharField(max_length=500, blank=True, default="")
    tercero_id = models.UUIDField(null=True, blank=True)
    tipo_movimiento = models.CharField(
        max_length=10,
        choices=TipoMovimientoLibro.choices,
        default=TipoMovimientoLibro.NORMAL,
        db_index=True,
    )

    class Meta:
        db_table = "contabilidad_aux_bancos"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "asiento", "tipo_movimiento"],
                name="cont_aux_bancos_asiento_tipo_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "cuenta", "fecha"],
                name="cont_aux_b_cuenta_fecha_idx",
            ),
            models.Index(
                fields=["tenant_id", "vigencia", "mes"],
                name="cont_aux_b_tvm_idx",
            ),
        ]
        ordering = ["fecha", "comprobante_id"]


class LibroAuxiliarCaja(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    cuenta = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        related_name="aux_caja",
    )
    comprobante = models.ForeignKey(
        ComprobanteContable,
        on_delete=models.PROTECT,
        related_name="aux_caja",
    )
    asiento = models.ForeignKey(
        AsientoContable,
        on_delete=models.PROTECT,
        related_name="aux_caja",
    )
    fecha = models.DateField(db_index=True)
    vigencia = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField()
    debito = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    credito = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    detalle = models.CharField(max_length=500, blank=True, default="")
    tercero_id = models.UUIDField(null=True, blank=True)
    tipo_movimiento = models.CharField(
        max_length=10,
        choices=TipoMovimientoLibro.choices,
        default=TipoMovimientoLibro.NORMAL,
        db_index=True,
    )

    class Meta:
        db_table = "contabilidad_aux_caja"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "asiento", "tipo_movimiento"],
                name="cont_aux_caja_asiento_tipo_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "cuenta", "fecha"],
                name="cont_aux_c_cuenta_fecha_idx",
            ),
            models.Index(
                fields=["tenant_id", "vigencia", "mes"],
                name="cont_aux_c_tvm_idx",
            ),
        ]
        ordering = ["fecha", "comprobante_id"]


# ======================================================================
# F3.5.d — Estados Financieros (NICSP / CGN)
# ======================================================================


class MarcoNormativo(models.TextChoices):
    GOBIERNO = "GOBIERNO", "Entidad de gobierno (Res. 414/2014)"
    EICE = "EICE", "Empresa que no cotiza — EICE (Res. 533/2015)"
    LIQUIDACION = "LIQUIDACION", "Entidad en liquidación"


class TipoEstadoFinanciero(models.TextChoices):
    SITUACION_FINANCIERA = "SITUACION_FINANCIERA", "Estado de Situación Financiera"
    RESULTADOS = "RESULTADOS", "Estado de Resultados"
    ECPN = "ECPN", "Estado de Cambios en el Patrimonio Neto"
    EFE = "EFE", "Estado de Flujos de Efectivo"
    BALANCE_COMPROBACION = "BALANCE_COMPROBACION", "Balance de Comprobación"
    NOTAS = "NOTAS", "Notas a los Estados Financieros"


class TipoNota(models.TextChoices):
    GENERAL = "GENERAL", "Nota general"
    POLITICA = "POLITICA", "Política contable"
    DETALLE = "DETALLE", "Detalle de cuenta"
    EVENTO_POSTERIOR = "EVENTO_POSTERIOR", "Evento posterior al cierre"
    JUICIO = "JUICIO", "Juicios y estimaciones"


class ParametrizacionEntidad(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Datos institucionales + marco normativo aplicable (singleton por tenant)."""

    razon_social = models.CharField(max_length=255)
    nit = models.CharField(max_length=20)
    codigo_entidad_cgn = models.CharField(max_length=20, blank=True, default="")
    marco_normativo = models.CharField(
        max_length=20,
        choices=MarcoNormativo.choices,
        default=MarcoNormativo.GOBIERNO,
    )
    moneda_funcional = models.CharField(max_length=3, default="COP")
    periodo_contable_meses = models.PositiveSmallIntegerField(default=12)
    cuenta_resultado_ejercicio = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="parametrizacion_resultado",
        help_text="Cuenta donde se cierra el resultado del ejercicio (típicamente 3110).",
    )
    activa = models.BooleanField(default=True)

    class Meta:
        db_table = "contabilidad_parametrizacion_entidad"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id"],
                name="cont_param_tenant_uq",
            ),
        ]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.razon_social} ({self.marco_normativo})"


class PoliticaContable(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Políticas contables del marco NICSP/CGN aplicable al tenant."""

    codigo = models.CharField(max_length=20)
    titulo = models.CharField(max_length=255)
    contenido = models.TextField()
    referencia_normativa = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Ej: NICSP 1, Res. 414/2014, NICSP 13",
    )
    cuentas_afectadas = models.ManyToManyField(
        PlanCuentas,
        blank=True,
        related_name="politicas",
    )
    vigente_desde = models.DateField()
    vigente_hasta = models.DateField(null=True, blank=True)
    activa = models.BooleanField(default=True)

    class Meta:
        db_table = "contabilidad_politica_contable"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "codigo"],
                name="cont_politica_tenant_codigo_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "activa"],
                name="cont_politica_t_act_idx",
            ),
        ]
        ordering = ["codigo"]


class NotaEstadosFinancieros(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Notas a los estados financieros (estructura jerárquica)."""

    numero = models.PositiveIntegerField()
    titulo = models.CharField(max_length=255)
    contenido = models.TextField()
    tipo = models.CharField(
        max_length=30,
        choices=TipoNota.choices,
        default=TipoNota.GENERAL,
    )
    tipo_estado_financiero = models.CharField(
        max_length=30,
        choices=TipoEstadoFinanciero.choices,
        default=TipoEstadoFinanciero.SITUACION_FINANCIERA,
    )
    vigencia = models.PositiveIntegerField()
    padre = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="hijas",
    )
    cuentas_referenciadas = models.ManyToManyField(
        PlanCuentas,
        blank=True,
        related_name="notas",
    )
    politica = models.ForeignKey(
        PoliticaContable,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="notas",
    )

    class Meta:
        db_table = "contabilidad_nota_eeff"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "vigencia", "numero"],
                name="cont_nota_tenant_vig_num_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "vigencia"],
                name="cont_nota_tv_idx",
            ),
            models.Index(
                fields=["tenant_id", "tipo_estado_financiero"],
                name="cont_nota_tipo_idx",
            ),
        ]
        ordering = ["vigencia", "numero"]


# ======================================================================
# F3.5.e — Activos fijos + depreciación (NICSP 13)
# ======================================================================


class CategoriaActivo(models.TextChoices):
    MUEBLES = "MUEBLES", "Muebles y enseres"
    EQUIPOS = "EQUIPOS", "Equipos de cómputo"
    VEHICULOS = "VEHICULOS", "Vehículos"
    EDIFICIOS = "EDIFICIOS", "Edificios y construcciones"
    TERRENOS = "TERRENOS", "Terrenos"


class EstadoActivo(models.TextChoices):
    ACTIVO = "ACTIVO", "Activo"
    BAJA = "BAJA", "Dado de baja"


CATEGORIAS_NO_DEPRECIABLES = {CategoriaActivo.TERRENOS}


class ActivoFijo(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    codigo = models.CharField(max_length=32)
    nombre = models.CharField(max_length=255)
    categoria = models.CharField(max_length=20, choices=CategoriaActivo.choices)
    fecha_adquisicion = models.DateField()
    costo_historico = models.DecimalField(max_digits=18, decimal_places=2)
    vida_util_meses = models.PositiveIntegerField(default=0)
    valor_residual = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0.00"),
    )

    cuenta_activo = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        related_name="activos_fijos",
    )
    cuenta_depreciacion_acumulada = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activos_depreciacion_acumulada",
    )
    cuenta_gasto_depreciacion = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="activos_gasto_depreciacion",
    )

    depreciacion_acumulada = models.DecimalField(
        max_digits=20, decimal_places=2, default=Decimal("0.00"),
    )
    estado = models.CharField(
        max_length=10,
        choices=EstadoActivo.choices,
        default=EstadoActivo.ACTIVO,
        db_index=True,
    )
    fecha_baja = models.DateField(null=True, blank=True)
    motivo_baja = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "contabilidad_activo_fijo"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "codigo"],
                name="cont_activo_tenant_cod_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "categoria"],
                name="cont_activo_t_cat_idx",
            ),
            models.Index(
                fields=["tenant_id", "estado"],
                name="cont_activo_t_est_idx",
            ),
        ]
        ordering = ["codigo"]

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.codigo} {self.nombre}"

    @property
    def es_depreciable(self) -> bool:
        return (
            self.categoria not in CATEGORIAS_NO_DEPRECIABLES
            and self.vida_util_meses > 0
            and self.estado == EstadoActivo.ACTIVO
        )


class DepreciacionMensual(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    activo = models.ForeignKey(
        ActivoFijo,
        on_delete=models.PROTECT,
        related_name="depreciaciones",
    )
    vigencia = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField()
    valor_depreciacion = models.DecimalField(max_digits=18, decimal_places=2)
    valor_acumulado = models.DecimalField(max_digits=20, decimal_places=2)
    asiento_contable = models.ForeignKey(
        ComprobanteContable,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="depreciaciones",
    )

    class Meta:
        db_table = "contabilidad_depreciacion_mensual"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "activo", "vigencia", "mes"],
                name="cont_dep_activo_periodo_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "vigencia", "mes"],
                name="cont_dep_tvm_idx",
            ),
        ]
        ordering = ["vigencia", "mes", "activo_id"]


# ======================================================================
# F3.5.f — Integración nómina contable
# ======================================================================


class TipoEgresoNomina(models.TextChoices):
    INDIVIDUAL = "INDIVIDUAL", "Individual"
    PLANILLA_PILA = "PLANILLA_PILA", "Planilla PILA"
    CONSOLIDADO = "CONSOLIDADO", "Consolidado"


class ComprobanteEgresoNomina(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    tipo = models.CharField(max_length=20, choices=TipoEgresoNomina.choices)
    periodo_nomina_id = models.UUIDField(db_index=True)
    fecha_pago = models.DateField()
    vigencia = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField()

    total_devengado = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    total_deducciones = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    total_aportes_patronales = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    total_pagar = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))

    comprobante_contable = models.ForeignKey(
        ComprobanteContable,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="egresos_nomina",
    )
    snapshot_periodo = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "contabilidad_egreso_nomina"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "periodo_nomina_id"],
                name="cont_egreso_nom_periodo_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "vigencia", "mes"],
                name="cont_egreso_nom_tvm_idx",
            ),
        ]
        ordering = ["-fecha_pago"]


class FirmanteComprobanteEgreso(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    comprobante = models.ForeignKey(
        ComprobanteEgresoNomina,
        on_delete=models.CASCADE,
        related_name="firmantes",
    )
    nombre = models.CharField(max_length=255)
    cargo = models.CharField(max_length=120)
    orden_firma = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "contabilidad_firmante_egreso"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "comprobante", "orden_firma"],
                name="cont_firmante_orden_uq",
            ),
        ]
        ordering = ["orden_firma"]


class DetalleEgresoNomina(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    comprobante = models.ForeignKey(
        ComprobanteEgresoNomina,
        on_delete=models.CASCADE,
        related_name="detalles",
    )
    empleado_id = models.UUIDField(db_index=True)
    nombre_empleado = models.CharField(max_length=255, blank=True, default="")
    devengado = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    deduccion = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    aporte_patronal = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        db_table = "contabilidad_detalle_egreso_nomina"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "comprobante", "empleado_id"],
                name="cont_det_egreso_emp_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "empleado_id"],
                name="cont_det_egreso_emp_idx",
            ),
        ]
        ordering = ["comprobante_id", "empleado_id"]


class ComprobantePagoPILA(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    periodo_nomina_id = models.UUIDField(db_index=True)
    fecha_pago = models.DateField()
    vigencia = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField()
    total_ibc = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    total_aportes = models.DecimalField(max_digits=20, decimal_places=2, default=Decimal("0.00"))
    comprobante_contable = models.ForeignKey(
        ComprobanteContable,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="pilas",
    )
    snapshot_periodo = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "contabilidad_pago_pila"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "periodo_nomina_id"],
                name="cont_pila_periodo_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "vigencia", "mes"],
                name="cont_pila_tvm_idx",
            ),
        ]
        ordering = ["-fecha_pago"]


class DetalleEmpleadoPILA(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    comprobante_pila = models.ForeignKey(
        ComprobantePagoPILA,
        on_delete=models.CASCADE,
        related_name="detalles",
    )
    empleado_id = models.UUIDField(db_index=True)
    ibc = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    salud = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    pension = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    arl = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))
    parafiscales = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0.00"))

    class Meta:
        db_table = "contabilidad_detalle_pila"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "comprobante_pila", "empleado_id"],
                name="cont_det_pila_emp_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "empleado_id"],
                name="cont_det_pila_emp_idx",
            ),
        ]
        ordering = ["comprobante_pila_id", "empleado_id"]


# ======================================================================
# F3.5.h — Reportes regulatorios CGN: CHIP, BDME, ECIC
# ======================================================================


class TipoReporteCGN(models.TextChoices):
    CHIP_ICPC = "CHIP_ICPC", "CHIP — ICPC (Información Contable Pública)"
    BDME = "BDME", "Boletín Deudores Morosos del Estado"
    ECIC = "ECIC", "Evaluación Control Interno Contable"
    CAMBIOS = "CAMBIOS", "Cambios Relevantes"


class EstadoReporte(models.TextChoices):
    PENDIENTE = "PENDIENTE", "Pendiente"
    GENERADO = "GENERADO", "Generado"
    ENVIADO = "ENVIADO", "Enviado"
    ACEPTADO = "ACEPTADO", "Aceptado"
    RECHAZADO = "RECHAZADO", "Rechazado"


class DeudorMorosoBDME(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Deudor moroso reportable al BDME (Ley 901/2004).

    Umbral: 5 SMLMV o > 6 meses según normatividad.
    """

    tercero_id = models.UUIDField(db_index=True)
    nombre_tercero = models.CharField(max_length=255, blank=True, default="")
    identificacion = models.CharField(max_length=32, blank=True, default="")
    valor_mora = models.DecimalField(max_digits=20, decimal_places=2)
    dias_vencidos = models.PositiveIntegerField(default=0)
    supera_umbral = models.BooleanField(default=False, db_index=True)
    vigencia = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField()

    class Meta:
        db_table = "contabilidad_deudor_bdme"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "tercero_id", "vigencia", "mes"],
                name="cont_bdme_tenant_terc_vm_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "vigencia", "mes"],
                name="cont_bdme_tvm_idx",
            ),
        ]
        ordering = ["-vigencia", "-mes", "tercero_id"]


def _ecic_default_respuestas() -> dict:
    return {f"p{n}": "" for n in range(1, 33)}


class EvaluacionECIC(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Evaluación de Control Interno Contable — Res. 193/2016 CGN.

    32 preguntas con respuesta numérica (0-5) + valoración cualitativa.
    """

    vigencia = models.PositiveIntegerField()
    respuestas = models.JSONField(default=_ecic_default_respuestas)
    puntaje_total = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal("0.00"),
    )
    valoracion_cualitativa = models.CharField(max_length=20, blank=True, default="")
    observaciones = models.TextField(blank=True, default="")

    class Meta:
        db_table = "contabilidad_eval_ecic"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "vigencia"],
                name="cont_ecic_tenant_vig_uq",
            ),
        ]
        ordering = ["-vigencia"]


class CambioRelevanteCGN(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Cambio relevante reportable al CGN (Cap. III Régimen Contable Público)."""

    vigencia = models.PositiveIntegerField()
    descripcion = models.TextField()
    justificacion = models.TextField()
    fecha = models.DateField()

    class Meta:
        db_table = "contabilidad_cambio_relevante"
        indexes = [
            models.Index(
                fields=["tenant_id", "vigencia"],
                name="cont_cambio_tv_idx",
            ),
        ]
        ordering = ["-vigencia", "-fecha"]


class ReporteGenerado(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Registro de generación / envío de un reporte regulatorio CGN."""

    tipo_reporte = models.CharField(
        max_length=20, choices=TipoReporteCGN.choices, db_index=True,
    )
    vigencia = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField(null=True, blank=True)
    estado = models.CharField(
        max_length=15,
        choices=EstadoReporte.choices,
        default=EstadoReporte.PENDIENTE,
        db_index=True,
    )
    archivo = models.FileField(upload_to="cgn/", null=True, blank=True)
    hash_contenido = models.CharField(max_length=64, blank=True, default="")
    payload = models.JSONField(default=dict, blank=True)
    generado_at = models.DateTimeField(null=True, blank=True)
    enviado_at = models.DateTimeField(null=True, blank=True)
    respuesta_cgn = models.TextField(blank=True, default="")

    class Meta:
        db_table = "contabilidad_reporte_generado"
        indexes = [
            models.Index(
                fields=["tenant_id", "tipo_reporte", "vigencia"],
                name="cont_repgen_tipo_vig_idx",
            ),
        ]
        ordering = ["-vigencia", "-mes", "tipo_reporte"]


class CalendarioReportes(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Calendario de fechas de vencimiento para reportes CGN."""

    tipo_reporte = models.CharField(max_length=20, choices=TipoReporteCGN.choices)
    vigencia = models.PositiveIntegerField()
    mes = models.PositiveSmallIntegerField(null=True, blank=True)
    fecha_vencimiento = models.DateField()
    notas = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "contabilidad_calendario_reportes"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "tipo_reporte", "vigencia", "mes"],
                name="cont_cal_tipo_vig_mes_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "fecha_vencimiento"],
                name="cont_cal_fecha_idx",
            ),
        ]
        ordering = ["fecha_vencimiento"]


# ======================================================================
# F3.5.i — SIA (Contraloría) + SUI (SSPD)
# ======================================================================


class TipoValorSUI(models.TextChoices):
    MONTO = "MONTO", "Monto (Decimal)"
    CANTIDAD = "CANTIDAD", "Cantidad (entero)"
    TEXTO = "TEXTO", "Texto"


class TaxonomiaSUI(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Catálogo de códigos del Sistema Único de Información (SUI - SSPD)."""

    codigo_sui = models.CharField(max_length=32)
    descripcion = models.CharField(max_length=500)
    tipo_valor = models.CharField(
        max_length=10,
        choices=TipoValorSUI.choices,
        default=TipoValorSUI.MONTO,
    )
    formulario = models.CharField(max_length=20, blank=True, default="")
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "contabilidad_taxonomia_sui"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "codigo_sui"],
                name="cont_tax_sui_tenant_cod_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "formulario"],
                name="cont_tax_sui_form_idx",
            ),
        ]
        ordering = ["codigo_sui"]


class ReglaMapeoPUC(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Regla JSON reutilizable para filtrar movimientos en el mapeo SUI."""

    codigo = models.CharField(max_length=32)
    descripcion = models.CharField(max_length=255, blank=True, default="")
    expresion = models.JSONField(default=dict)

    class Meta:
        db_table = "contabilidad_regla_mapeo_puc"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "codigo"],
                name="cont_regla_mapeo_tenant_cod_uq",
            ),
        ]
        ordering = ["codigo"]


class MapeoTaxonomiaSUI(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Asociación código SUI ↔ cuenta PUC con regla opcional."""

    codigo_sui = models.ForeignKey(
        TaxonomiaSUI,
        on_delete=models.PROTECT,
        related_name="mapeos",
    )
    cuenta_puc = models.ForeignKey(
        PlanCuentas,
        on_delete=models.PROTECT,
        related_name="mapeos_sui",
    )
    regla = models.ForeignKey(
        ReglaMapeoPUC,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="mapeos",
    )
    factor = models.DecimalField(
        max_digits=8, decimal_places=4, default=Decimal("1.0000"),
        help_text="Multiplicador aplicado al saldo de la cuenta PUC.",
    )
    signo_invertido = models.BooleanField(default=False)

    class Meta:
        db_table = "contabilidad_mapeo_taxonomia_sui"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "codigo_sui", "cuenta_puc"],
                name="cont_map_sui_tax_cuenta_uq",
            ),
        ]
        indexes = [
            models.Index(
                fields=["tenant_id", "codigo_sui"],
                name="cont_map_sui_cod_idx",
            ),
        ]
        ordering = ["codigo_sui_id", "cuenta_puc_id"]


# ======================================================================
# F3.5.j — XBRL R414 + IFE trimestral
# ======================================================================


class TipoValorXBRL(models.TextChoices):
    MONTO = "MONTO", "Monto (Decimal)"
    TEXTO = "TEXTO", "Texto"


class EstadoEnvioReporte(models.TextChoices):
    GENERADO = "GENERADO", "Generado"
    ENVIADO = "ENVIADO", "Enviado"
    ACEPTADO = "ACEPTADO", "Aceptado"
    RECHAZADO = "RECHAZADO", "Rechazado"


class ReglaXBRL(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    """Regla de cálculo para un código XBRL R414.

    `expresion` admite:
    - {"cuentas": ["1105", "1110"]}       → prefijos de PUC a sumar
    - {"signo_invertido": true, "factor": 1}
    """

    codigo_xbrl = models.CharField(max_length=64)
    descripcion = models.CharField(max_length=500)
    tipo_valor = models.CharField(
        max_length=10,
        choices=TipoValorXBRL.choices,
        default=TipoValorXBRL.MONTO,
    )
    expresion = models.JSONField(default=dict)
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = "contabilidad_regla_xbrl"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "codigo_xbrl"],
                name="cont_xbrl_tenant_cod_uq",
            ),
        ]
        ordering = ["codigo_xbrl"]


class XBRLGenerado(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    vigencia = models.PositiveIntegerField()
    trimestre = models.PositiveSmallIntegerField()
    archivo = models.FileField(upload_to="xbrl/", null=True, blank=True)
    hash_sha256 = models.CharField(max_length=64, blank=True, default="")
    payload = models.JSONField(default=dict, blank=True)
    estado = models.CharField(
        max_length=15,
        choices=EstadoEnvioReporte.choices,
        default=EstadoEnvioReporte.GENERADO,
    )
    enviado_at = models.DateTimeField(null=True, blank=True)
    respuesta = models.TextField(blank=True, default="")

    class Meta:
        db_table = "contabilidad_xbrl_generado"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "vigencia", "trimestre"],
                name="cont_xbrl_gen_tvt_uq",
            ),
        ]
        ordering = ["-vigencia", "-trimestre"]


class IFEGenerado(UUIDPKModel, TenantOwnedModel, TimestampedModel, AuditedModel):
    vigencia = models.PositiveIntegerField()
    trimestre = models.PositiveSmallIntegerField()
    archivo = models.FileField(upload_to="ife/", null=True, blank=True)
    hash_sha256 = models.CharField(max_length=64, blank=True, default="")
    payload = models.JSONField(default=dict, blank=True)
    estado = models.CharField(
        max_length=15,
        choices=EstadoEnvioReporte.choices,
        default=EstadoEnvioReporte.GENERADO,
    )
    enviado_at = models.DateTimeField(null=True, blank=True)
    respuesta = models.TextField(blank=True, default="")

    class Meta:
        db_table = "contabilidad_ife_generado"
        constraints = [
            models.UniqueConstraint(
                fields=["tenant_id", "vigencia", "trimestre"],
                name="cont_ife_gen_tvt_uq",
            ),
        ]
        ordering = ["-vigencia", "-trimestre"]
