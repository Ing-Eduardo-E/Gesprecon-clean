"""Modelo Empresa (TenantMixin) + Domain.

Migrado desde `backend/apps/comun/models/empresa.py`.

Cambios B1 (mínimos, NO toca IDs — eso va en B3):
- `Empresa` hereda de `django_tenants.models.TenantMixin` → añade `schema_name`.
- Se elimina `logotipo = ImageField` (manejo de media va a S3 más adelante).
  Se reemplaza por `logotipo_url = URLField`.
- Se elimina `vigencia_actual = ForeignKey('VigenciaFiscal')` (cross-schema con tenant
  app `vigencias` no es directo; B4 expondrá el dato via property/endpoint).
- Se elimina `save()` que importaba `apps.comun.models.VigenciaFiscal`.
- Se elimina creación automática de `ConfiguracionDiasLaboralesHistorial` en `save()`
  (esa lógica se reintroducirá en B4 mediante service explícito).
- Se conserva `clean()` con validaciones de negocio sin imports cross-monolito.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django_tenants.models import DomainMixin, TenantMixin


class TipoEmpresa(models.TextChoices):
    PUBLICA = "PUBLICA", "Empresa Pública Descentralizada"
    EICE = "EICE", "Empresa Industrial y Comercial del Estado"


class SubtipoEntidad(models.TextChoices):
    ALCALDIA = "ALCALDIA", "Alcaldía Municipal"
    PERSONERIA = "PERSONERIA", "Personería Municipal"
    CONCEJO = "CONCEJO", "Concejo Municipal"
    ASAMBLEA = "ASAMBLEA", "Asamblea Departamental"
    GOBERNACION = "GOBERNACION", "Gobernación Departamental"
    CONTRALORIA = "CONTRALORIA", "Contraloría"
    EICE_ACUEDUCTO = "EICE_ACUEDUCTO", "EICE - Acueducto"
    EICE_ALCANTARILLADO = "EICE_ALCANTARILLADO", "EICE - Alcantarillado"
    EICE_ASEO = "EICE_ASEO", "EICE - Aseo"
    EICE_GAS = "EICE_GAS", "EICE - Gas Natural"
    EICE_ENERGIA = "EICE_ENERGIA", "EICE - Energía Eléctrica"
    EICE_MULTIPLE = "EICE_MULTIPLE", "EICE - Servicios Múltiples"


class TipoEntidadPresupuestal(models.TextChoices):
    DESCENTRALIZADA = "DESCENTRALIZADA", "Entidad Descentralizada del Orden Territorial"
    EICE = "EICE", "Empresa Industrial y Comercial del Estado"


class DepartamentoColombia(models.TextChoices):
    NARINO = "NARINO", "Nariño"
    CUNDINAMARCA = "CUNDINAMARCA", "Cundinamarca"
    ANTIOQUIA = "ANTIOQUIA", "Antioquia"
    VALLE_DEL_CAUCA = "VALLE_DEL_CAUCA", "Valle del Cauca"
    ATLANTICO = "ATLANTICO", "Atlántico"
    BOLIVAR = "BOLIVAR", "Bolívar"
    SANTANDER = "SANTANDER", "Santander"
    BOYACA = "BOYACA", "Boyacá"
    TOLIMA = "TOLIMA", "Tolima"
    HUILA = "HUILA", "Huila"


class Empresa(TenantMixin):
    """Empresa = tenant de Gesprecon. Cada empresa tiene su schema PostgreSQL."""

    # django-tenants requiere `schema_name` (lo añade TenantMixin).
    auto_create_schema = True
    auto_drop_schema = False

    # ---- PK UUID (B3) ----
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # ---- Información básica ----
    nombre = models.CharField(max_length=200, unique=True, verbose_name="Nombre de la Empresa")
    razon_social = models.CharField(
        max_length=250, blank=True,
        verbose_name="Razón Social o Sigla",
        help_text="Nombre oficial completo de la empresa",
    )
    nit = models.CharField(
        max_length=15, unique=True,
        validators=[RegexValidator(r"^\d{9,12}-\d$", "Formato: 123456789-1")],
        verbose_name="NIT",
        help_text="NIT con formato: 123456789-1",
    )

    # ---- Tipo / subtipo ----
    tipo = models.CharField(
        max_length=10, choices=TipoEmpresa.choices,
        default=TipoEmpresa.PUBLICA, verbose_name="Tipo de Empresa",
    )
    subtipo_entidad = models.CharField(
        max_length=30, choices=SubtipoEntidad.choices,
        blank=True, default="", verbose_name="Subtipo de Entidad",
    )
    tipo_entidad_presupuestal = models.CharField(
        max_length=20, choices=TipoEntidadPresupuestal.choices,
        default=TipoEntidadPresupuestal.DESCENTRALIZADA,
        verbose_name="Tipo Entidad Presupuestal",
    )

    # ---- Ubicación ----
    departamento = models.CharField(
        max_length=20, choices=DepartamentoColombia.choices,
        default=DepartamentoColombia.CUNDINAMARCA, verbose_name="Departamento",
    )
    ciudad = models.CharField(max_length=100, verbose_name="Ciudad/Municipio", default="Bogotá D.C.")
    direccion = models.TextField(blank=True, verbose_name="Dirección")
    codigo_dane_municipio = models.CharField(
        max_length=10, blank=True, verbose_name="Código DANE Municipio",
        help_text="Código DANE del municipio (ej: 11001 para Bogotá)",
    )

    # ---- Contacto ----
    email = models.EmailField(unique=True, verbose_name="Email corporativo")
    telefono = models.CharField(
        max_length=15, blank=True,
        validators=[RegexValidator(r"^\+?[\d\s\-\(\)]{7,15}$")],
        verbose_name="Teléfono principal",
    )

    # ---- Representación legal ----
    representante_legal = models.CharField(max_length=200, blank=True, verbose_name="Representante Legal")
    cargo_representante = models.CharField(max_length=100, blank=True, verbose_name="Cargo del Representante")

    # ---- Servicios públicos (EICE) ----
    servicios = models.JSONField(default=list, blank=True, verbose_name="Servicios Públicos")
    nuid = models.CharField(max_length=20, blank=True, null=True, unique=True, verbose_name="NUID")
    nups = models.CharField(max_length=20, blank=True, null=True, unique=True, verbose_name="NUPS")

    # ---- Imagen corporativa (URL en lugar de ImageField — B1) ----
    logotipo_url = models.URLField(blank=True, default="", verbose_name="URL del Logotipo")

    # ---- Control y auditoría ----
    activa = models.BooleanField(default=True, verbose_name="Empresa Activa")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # ---- Licencias ----
    fecha_activacion_licencia = models.DateTimeField(null=True, blank=True)
    fecha_vencimiento_licencia = models.DateTimeField(null=True, blank=True)
    dias_licencia = models.IntegerField(default=365)

    # ---- Vigencia base ----
    anio_base_vigencia = models.IntegerField(default=2025, verbose_name="Año Base de Vigencias")

    # ---- Configuración de días laborales (a nivel de empresa, SHARED) ----
    dias_laborales = models.JSONField(default=dict, blank=True, verbose_name="Días Laborales")

    HORARIO_LUNES_VIERNES = "LUN_VIE"
    HORARIO_LUNES_SABADO = "LUN_SAB"
    HORARIO_MARTES_SABADO = "MAR_SAB"
    HORARIO_PERSONALIZADO = "PERSONALIZADO"
    HORARIO_CHOICES = [
        (HORARIO_LUNES_VIERNES, "Lunes a Viernes"),
        (HORARIO_LUNES_SABADO, "Lunes a Sábado"),
        (HORARIO_MARTES_SABADO, "Martes a Sábado"),
        (HORARIO_PERSONALIZADO, "Personalizado"),
    ]
    tipo_horario = models.CharField(
        max_length=20, choices=HORARIO_CHOICES, default=HORARIO_LUNES_VIERNES,
        verbose_name="Tipo de Horario Laboral",
    )
    ajustar_pagos_primeros_dias = models.BooleanField(default=True)
    dia_limite_pago_mes = models.IntegerField(default=28)
    dia_inicio_rango_pago = models.IntegerField(default=25)
    dia_fin_rango_pago = models.IntegerField(default=30)

    if TYPE_CHECKING:
        def get_tipo_display(self) -> str: ...
        def get_departamento_display(self) -> str: ...
        def get_subtipo_entidad_display(self) -> str: ...

    class Meta:
        app_label = "tenants"
        verbose_name = "Empresa"
        verbose_name_plural = "Empresas"
        db_table = "empresas"
        ordering = ["nombre"]
        indexes = [
            models.Index(fields=["tipo"], name="empresas_tipo_idx"),
            models.Index(fields=["activa"], name="empresas_activa_idx"),
            models.Index(fields=["departamento", "ciudad"], name="empresas_ubicacion_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.get_tipo_display()}) - {self.ciudad}"

    _EICE_SPD_SUBTIPOS = frozenset({
        "EICE_ACUEDUCTO", "EICE_ALCANTARILLADO", "EICE_ASEO",
        "EICE_GAS", "EICE_ENERGIA", "EICE_MULTIPLE",
    })

    @property
    def regimen_contractual(self) -> str:
        if self.subtipo_entidad in self._EICE_SPD_SUBTIPOS:
            return "DERECHO_PRIVADO_SPD"
        return "ESTATUTO_GENERAL"

    @property
    def es_eice(self) -> bool:
        return self.tipo == TipoEmpresa.EICE

    @property
    def es_publica(self) -> bool:
        return self.tipo == TipoEmpresa.PUBLICA

    @property
    def usa_bpin(self) -> bool:
        return self.subtipo_entidad in (SubtipoEntidad.ALCALDIA, SubtipoEntidad.GOBERNACION)

    @property
    def razon_social_o_nombre(self) -> str:
        return self.razon_social or self.nombre

    def clean(self) -> None:
        super().clean()

        if self.tipo == TipoEmpresa.EICE:
            if not self.nuid:
                raise ValidationError({"nuid": "NUID es obligatorio para empresas EICE"})
            if "ASEO" in (self.servicios or []) and not self.nups:
                raise ValidationError(
                    {"nups": "NUPS es obligatorio para empresas EICE que prestan servicio de aseo"}
                )
        elif self.tipo == TipoEmpresa.PUBLICA:
            if self.nuid:
                raise ValidationError({"nuid": "NUID no aplica para Empresas Públicas Descentralizadas"})
            if self.nups:
                raise ValidationError({"nups": "NUPS no aplica para Empresas Públicas Descentralizadas"})

        if self.nit:
            parts = self.nit.split("-")
            if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
                raise ValidationError({"nit": "NIT debe tener formato: 123456789-1"})

        if self.tipo == TipoEmpresa.EICE and self.servicios:
            servicios_validos = {"ACUEDUCTO", "ALCANTARILLADO", "ASEO", "GAS", "ENERGIA", "TELECOMUNICACIONES"}
            for servicio in self.servicios:
                if servicio not in servicios_validos:
                    raise ValidationError(
                        {"servicios": f'Servicio "{servicio}" no es válido. Válidos: {sorted(servicios_validos)}'}
                    )


class EmpresaDomain(DomainMixin):
    """Dominio HTTP de una empresa.

    django-tenants resuelve el tenant a partir del Host header. Ej:
        demo.gesprecon.localhost  → Empresa(schema_name='demo')
    """

    # ---- PK UUID (B3) ----
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        app_label = "tenants"
        verbose_name = "Dominio de Empresa"
        verbose_name_plural = "Dominios de Empresa"
        db_table = "empresas_dominios"
