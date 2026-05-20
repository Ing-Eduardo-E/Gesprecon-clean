"""
Modelo ResponsableDocumento - GESPRECON
Gestión de responsables de firma de documentos presupuestales (CDP, RP, Obligaciones, Pagos)
"""
from django.db import models
from apps.comun.models import Empresa
from apps.beneficiarios.models import Beneficiario


class TipoResponsable(models.TextChoices):
    """Tipos de responsables de documentos del sistema"""
    ORDENADOR = 'ORDENADOR', 'Ordenador del Gasto'
    CONTADOR = 'CONTADOR', 'Contador'
    TESORERO = 'TESORERO', 'Tesorero'
    JEFE_PRESUPUESTO = 'JEFE_PRESUPUESTO', 'Jefe de Presupuesto'
    REVISOR_FISCAL = 'REVISOR_FISCAL', 'Revisor Fiscal'
    SECRETARIO_GENERAL = 'SECRETARIO_GENERAL', 'Secretario General'
    SUPERVISOR = 'SUPERVISOR', 'Supervisor de Contratos'
    JEFE_NOMINA = 'JEFE_NOMINA', 'Jefe de Nómina'
    GERENTE = 'GERENTE', 'Gerente / Director'
    OTRO = 'OTRO', 'Otro'


class RolEnDocumento(models.TextChoices):
    """Roles que puede tener un responsable en documentos"""
    ELABORO = 'ELABORO', 'Elaboró'
    REVISO = 'REVISO', 'Revisó'
    APROBO = 'APROBO', 'Aprobó'
    VISTO_BUENO = 'VISTO_BUENO', 'Visto Bueno'


class ResponsableDocumento(models.Model):
    """
    Modelo para gestionar responsables de firma en documentos presupuestales
    Permite asignar diferentes personas a los roles de firma de CDP, RP, Obligaciones y Pagos
    """

    # ===== MULTI-TENANT =====
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='responsables_documentos',
        verbose_name="Empresa"
    )

    # ===== TIPO DE RESPONSABLE =====
    tipo_responsable = models.CharField(
        max_length=30,
        choices=TipoResponsable.choices,
        verbose_name="Tipo de responsable"
    )

    # ===== INFORMACIÓN DEL RESPONSABLE =====
    # Opción 1: Referencia a beneficiario existente
    beneficiario = models.ForeignKey(
        Beneficiario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='roles_responsable',
        verbose_name="Beneficiario"
    )

    # Opción 2: Datos manuales (si no está en beneficiarios)
    nombre_manual = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        verbose_name="Nombre (manual)"
    )
    cargo_manual = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Cargo (manual)"
    )

    # ===== ROLES EN DOCUMENTOS — PRESUPUESTAL =====
    rol_en_cdp = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en CDP"
    )
    rol_en_rp = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en RP"
    )
    rol_en_obligacion = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Obligación"
    )
    rol_en_pago = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Pago"
    )

    # ===== ROLES EN DOCUMENTOS — CONTABILIDAD =====
    rol_en_comprobante_egreso = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Comprobante de Egreso"
    )
    rol_en_comprobante_pila = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Comprobante PILA"
    )

    # ===== ROLES EN DOCUMENTOS — NÓMINA =====
    rol_en_nomina = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Colilla de Nómina"
    )
    rol_en_liquidacion_laboral = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Liquidación Laboral"
    )
    rol_en_prima_cesantias = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Prima y Cesantías"
    )

    # ===== ROLES EN DOCUMENTOS — CONTRATACIÓN =====
    rol_en_estudio_previo = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Estudio Previo"
    )
    rol_en_contrato = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Contrato / Minuta"
    )
    rol_en_acta_inicio = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Acta de Inicio"
    )
    rol_en_informe_supervision = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Informe de Supervisión"
    )
    rol_en_acta_liquidacion_contrato = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Acta de Liquidación de Contrato"
    )

    # ===== ROLES EN DOCUMENTOS — COMERCIAL =====
    rol_en_factura_comercial = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Factura de Servicios"
    )
    rol_en_acuerdo_pago = models.CharField(
        max_length=20,
        choices=RolEnDocumento.choices,
        blank=True,
        null=True,
        verbose_name="Rol en Acuerdo de Pago"
    )

    # ===== CONTROL =====
    es_activo = models.BooleanField(
        default=True,
        verbose_name="Está activo"
    )
    orden_visualizacion = models.PositiveIntegerField(
        default=0,
        verbose_name="Orden de visualización"
    )
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name="Observaciones"
    )

    # ===== AUDITORÍA =====
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de creación")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Fecha de actualización")

    class Meta:
        db_table = 'presupuestal_responsable_documento'
        verbose_name = 'Responsable de documento'
        verbose_name_plural = 'Responsables de documentos'
        ordering = ['tipo_responsable', 'orden_visualizacion']

    def __str__(self):
        nombre = self.nombre_completo
        return f"{self.get_tipo_responsable_display()} - {nombre}"

    @property
    def nombre_completo(self):
        """Obtiene el nombre completo del responsable"""
        if self.beneficiario:
            return self.beneficiario.nombre_completo
        return self.nombre_manual or 'Sin nombre'

    @property
    def cargo(self):
        """Obtiene el cargo del responsable"""
        if self.beneficiario:
            return self.beneficiario.cargo or self.cargo_manual
        return self.cargo_manual

    def clean(self):
        """Validación: debe tener beneficiario o nombre_manual"""
        from django.core.exceptions import ValidationError
        if not self.beneficiario and not self.nombre_manual:
            raise ValidationError(
                'Debe especificar un beneficiario o un nombre manual'
            )

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
