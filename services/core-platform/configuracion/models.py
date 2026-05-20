"""Modelos de configuración por empresa (TENANT).

Migrado desde `backend/apps/configuracion/models.py`.

Cambios B1:
- Sólo se copian los modelos centrales para `core-platform`:
    - `FestivoEmpresa`
    - `ResponsableSistema` + `ResponsableRolDocumento`
    - `ConfiguracionDiasLaboralesHistorial`
- Las FKs cross-servicio (`beneficiarios.Beneficiario`, `presupuestal.ResponsableDocumento`)
  se reemplazan por `*_id = BigIntegerField(null=True)` por ahora. B3 las convierte a UUID.
- `AsignacionResponsableDocumento` (snapshot inmutable) se difiere a B4 (requiere triggers).
- `CentroCostoCatalogo`, `DistribucionCentroCostoVigencia`, `ConfigEstampilla`,
  `ConfigRetencionTributaria` se difieren — pertenecen a otros servicios (cost-center,
  presupuestal, contabilidad).
- FK `empresa` → `tenants.Empresa`.
"""

from __future__ import annotations

import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


# ============================================================================
# Festivos por empresa
# ============================================================================

class TipoFestivo(models.TextChoices):
    NACIONAL_FIJO = "NACIONAL_FIJO", "Nacional - Fecha Fija"
    NACIONAL_EMILIANI = "NACIONAL_EMILIANI", "Nacional - Ley Emiliani"
    NACIONAL_PASCUA = "NACIONAL_PASCUA", "Nacional - Basado en Pascua"
    EMPRESA = "EMPRESA", "Festivo de Empresa"


class FestivoEmpresa(models.Model):
    """Festivos personalizados de la empresa (los nacionales vienen de gesprecon_commons)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(
        "tenants.Empresa", on_delete=models.CASCADE,
        related_name="festivos_personalizados", verbose_name="Empresa",
    )
    fecha = models.DateField(verbose_name="Fecha del festivo")
    nombre = models.CharField(max_length=100, verbose_name="Nombre del festivo")
    descripcion = models.TextField(blank=True, verbose_name="Descripción")
    es_recurrente = models.BooleanField(default=False, verbose_name="Es recurrente")
    activo = models.BooleanField(default=True, verbose_name="Activo")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "configuracion"
        db_table = "configuracion_festivo_empresa"
        verbose_name = "Festivo de Empresa"
        verbose_name_plural = "Festivos de Empresa"
        unique_together = [("empresa", "fecha")]
        ordering = ["fecha", "nombre"]

    def __str__(self) -> str:
        suffix = " (recurrente)" if self.es_recurrente else ""
        return f"{self.nombre}{suffix} - {self.fecha}"

    def clean(self) -> None:
        # Validar contra festivos nacionales usando gesprecon_commons (no monolito).
        from gesprecon_commons import (
            es_festivo_colombiano,
            obtener_nombre_festivo,
        )

        if es_festivo_colombiano(self.fecha):
            nombre_nacional = obtener_nombre_festivo(self.fecha) or "festivo nacional"
            raise ValidationError(
                {"fecha": f"Esta fecha ya es un {nombre_nacional} y no puede ser festivo de empresa."}
            )

        existe = (
            FestivoEmpresa.objects
            .filter(empresa_id=self.empresa_id, fecha=self.fecha)
            .exclude(pk=self.pk)
            .exists()
        )
        if existe:
            raise ValidationError(
                {"fecha": "Ya existe un festivo de empresa para esta fecha."}
            )


# ============================================================================
# Configuración de días laborales — historial
# ============================================================================

class ConfiguracionDiasLaboralesHistorial(models.Model):
    """Historial de cambios de configuración de días laborales de una empresa."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    HORARIO_CHOICES = [
        ("LUN_VIE", "Lunes a Viernes"),
        ("LUN_SAB", "Lunes a Sábado"),
        ("MAR_SAB", "Martes a Sábado"),
        ("PERSONALIZADO", "Personalizado"),
    ]

    empresa = models.ForeignKey(
        "tenants.Empresa", on_delete=models.CASCADE,
        related_name="historial_dias_laborales", verbose_name="Empresa",
    )
    tipo_horario = models.CharField(max_length=20, choices=HORARIO_CHOICES, verbose_name="Tipo de Horario")
    dias_laborales = models.JSONField(verbose_name="Configuración de Días Laborales")

    ajustar_pagos_primeros_dias = models.BooleanField(default=True)
    dia_limite_pago_mes = models.IntegerField(default=28)
    dia_inicio_rango_pago = models.IntegerField(default=25)
    dia_fin_rango_pago = models.IntegerField(default=30)

    fecha_inicio_vigencia = models.DateField(verbose_name="Fecha Inicio Vigencia")
    fecha_fin_vigencia = models.DateField(null=True, blank=True, verbose_name="Fecha Fin Vigencia")
    activo = models.BooleanField(default=True, verbose_name="Configuración Activa")
    created_at = models.DateTimeField(auto_now_add=True)
    motivo_cambio = models.TextField(blank=True, null=True, verbose_name="Motivo del Cambio")

    class Meta:
        app_label = "configuracion"
        db_table = "comun_configuracion_dias_laborales_historial"
        verbose_name = "Historial de Días Laborales"
        verbose_name_plural = "Historial de Días Laborales"
        ordering = ["-fecha_inicio_vigencia", "-created_at"]
        indexes = [
            models.Index(fields=["empresa", "activo"]),
            models.Index(fields=["empresa", "fecha_inicio_vigencia"]),
        ]

    def __str__(self) -> str:
        estado = "Vigente" if self.activo else f"Hasta {self.fecha_fin_vigencia}"
        return f"{self.empresa_id} - {self.tipo_horario} ({estado})"


# ============================================================================
# Responsables del sistema (firmantes autorizados)
# ============================================================================

class TipoVinculo(models.TextChoices):
    EMPLEADO_PLANTA = "PLANTA", "Empleado de Planta"
    PROVISIONAL = "PROVISIONAL", "Empleado Provisional"
    TRABAJADOR_OFICIAL = "TRABAJADOR_OFICIAL", "Trabajador Oficial"
    OPS = "OPS", "Contratista OPS"
    COMISION = "COMISION", "Funcionario en Comisión"
    OTRO = "OTRO", "Otro"


class TipoResponsable(models.TextChoices):
    REPRESENTANTE_LEGAL = "REPRESENTANTE_LEGAL", "Representante Legal"
    ORDENADOR_GASTO = "ORDENADOR_GASTO", "Ordenador del Gasto"
    ORDENADOR_DELEGADO = "ORDENADOR_DELEGADO", "Ordenador del Gasto (Delegado)"
    JEFE_PRESUPUESTO = "JEFE_PRESUPUESTO", "Jefe de Presupuesto"
    CONTADOR = "CONTADOR", "Contador"
    TESORERO = "TESORERO", "Tesorero"
    REVISOR_FISCAL = "REVISOR_FISCAL", "Revisor Fiscal"
    SECRETARIO_GENERAL = "SECRETARIO_GENERAL", "Secretario General"
    JEFE_JURIDICO = "JEFE_JURIDICO", "Jefe Jurídico / Contratación"
    SUPERVISOR_CONTRATOS = "SUPERVISOR_CONTRATOS", "Supervisor de Contratos"
    JEFE_NOMINA = "JEFE_NOMINA", "Jefe de Nómina"
    JEFE_CARTERA = "JEFE_CARTERA", "Jefe de Cartera"
    RESPONSABLE_COMERCIAL = "RESPONSABLE_COMERCIAL", "Responsable Comercial"
    OTRO = "OTRO", "Otro"


class RolEnDocumento(models.TextChoices):
    ELABORO = "ELABORO", "Elaboró"
    REVISO = "REVISO", "Revisó"
    APROBO = "APROBO", "Aprobó"
    VISTO_BUENO = "VISTO_BUENO", "Visto Bueno"
    FIRMO = "FIRMO", "Firmó"


class TipoDocumentoFirmable(models.TextChoices):
    # Presupuestal
    CDP = "CDP", "Certificado Disponibilidad Presupuestal"
    RP = "RP", "Registro Presupuestal"
    OP = "OP", "Obligación Presupuestal"
    PP = "PP", "Pago Presupuestal"
    # Contabilidad
    COMPROBANTE_EGRESO = "COMPROBANTE_EGRESO", "Comprobante de Egreso"
    COMPROBANTE_PILA = "COMPROBANTE_PILA", "Comprobante PILA"
    ESTADO_FINANCIERO = "ESTADO_FINANCIERO", "Estado Financiero"
    INFORME_SSPD = "INFORME_SSPD", "Informe SSPD"
    # Nómina
    COLILLA_NOMINA = "COLILLA_NOMINA", "Colilla de Nómina"
    LIQUIDACION_LABORAL = "LIQUIDACION_LABORAL", "Liquidación Laboral"
    PRIMA_CESANTIAS = "PRIMA_CESANTIAS", "Prima / Cesantías"
    NOMINA_DIAN = "NOMINA_DIAN", "Nómina Electrónica DIAN"
    # Contratación
    ESTUDIO_PREVIO = "ESTUDIO_PREVIO", "Estudio Previo"
    CONTRATO = "CONTRATO", "Contrato / Minuta"
    ACTA_INICIO = "ACTA_INICIO", "Acta de Inicio"
    INFORME_SUPERVISION = "INFORME_SUPERVISION", "Informe de Supervisión"
    ACTA_LIQUIDACION_CTO = "ACTA_LIQUIDACION_CTO", "Acta de Liquidación de Contrato"
    # Comercial
    FACTURA_COMERCIAL = "FACTURA_COMERCIAL", "Factura de Servicios"
    ACUERDO_PAGO = "ACUERDO_PAGO", "Acuerdo de Pago"
    RESOLUCION_TARIFARIA = "RESOLUCION_TARIFARIA", "Resolución Tarifaria"


class ResponsableSistema(models.Model):
    """Persona institucional autorizada para firmar documentos.

    En el monolito tiene FK a `beneficiarios.Beneficiario`. En core-platform es un
    UUIDField crudo (cross-servicio, resuelto en B4 vía cliente SDK de partners-service).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    empresa = models.ForeignKey(
        "tenants.Empresa", on_delete=models.CASCADE,
        related_name="responsables_sistema", verbose_name="Empresa",
    )
    tipo_responsable = models.CharField(max_length=40, choices=TipoResponsable.choices)
    tipo_vinculo = models.CharField(
        max_length=30, choices=TipoVinculo.choices,
        default=TipoVinculo.EMPLEADO_PLANTA,
    )

    # Cross-servicio: en lugar de FK a partners-service.Beneficiario, UUID crudo.
    beneficiario_id = models.UUIDField(null=True, blank=True)

    nombre_manual = models.CharField(max_length=200, blank=True)
    cargo_manual = models.CharField(max_length=200, blank=True)

    numero_tarjeta_profesional = models.CharField(max_length=30, blank=True)
    numero_contrato_ops = models.CharField(max_length=50, blank=True)
    fecha_inicio_ops = models.DateField(null=True, blank=True)
    fecha_fin_ops = models.DateField(null=True, blank=True)

    es_activo = models.BooleanField(default=True)
    orden_visualizacion = models.PositiveIntegerField(default=0)
    observaciones = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "configuracion"
        db_table = "configuracion_responsable_sistema"
        verbose_name = "Responsable del Sistema"
        verbose_name_plural = "Responsables del Sistema"
        ordering = ["orden_visualizacion", "tipo_responsable"]
        indexes = [
            models.Index(fields=["empresa", "es_activo", "tipo_responsable"]),
            models.Index(fields=["empresa", "tipo_vinculo"]),
        ]
        constraints = [
            models.CheckConstraint(
                check=Q(beneficiario_id__isnull=False) | ~Q(nombre_manual=""),
                name="responsable_tiene_persona",
            ),
        ]

    def clean(self) -> None:
        if not self.beneficiario_id and not self.nombre_manual:
            raise ValidationError("Debe especificar un beneficiario_id o un nombre manual.")
        if (
            self.tipo_vinculo == TipoVinculo.OPS
            and self.fecha_inicio_ops and self.fecha_fin_ops
            and self.fecha_inicio_ops > self.fecha_fin_ops
        ):
            raise ValidationError("fecha_inicio_ops no puede ser posterior a fecha_fin_ops.")

    @property
    def contrato_ops_vigente(self) -> bool:
        if self.tipo_vinculo != TipoVinculo.OPS:
            return True
        hoy = timezone.localdate()
        if self.fecha_inicio_ops and hoy < self.fecha_inicio_ops:
            return False
        return not (self.fecha_fin_ops and hoy > self.fecha_fin_ops)

    def __str__(self) -> str:
        nombre = self.nombre_manual or f"beneficiario_id={self.beneficiario_id}"
        return f"{self.get_tipo_responsable_display()} — {nombre}"


class ResponsableRolDocumento(models.Model):
    """M:N entre Responsable y (tipo_documento, rol). Reemplaza columnas rol_en_X del legado."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    responsable = models.ForeignKey(
        ResponsableSistema, on_delete=models.CASCADE, related_name="roles_documento",
    )
    tipo_documento = models.CharField(max_length=40, choices=TipoDocumentoFirmable.choices)
    rol = models.CharField(max_length=20, choices=RolEnDocumento.choices)
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        app_label = "configuracion"
        db_table = "configuracion_responsable_rol_documento"
        ordering = ["tipo_documento", "orden"]
        constraints = [
            models.UniqueConstraint(
                fields=["responsable", "tipo_documento", "rol"],
                name="uniq_responsable_doc_rol",
            ),
        ]
        indexes = [models.Index(fields=["tipo_documento", "rol"])]

    def __str__(self) -> str:
        return f"{self.responsable_id} {self.tipo_documento}/{self.rol}"
