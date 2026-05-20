from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.db.models import Sum


class BaseAplicacionDescuento(models.TextChoices):
    VALOR_CONTRATO = 'VALOR_CONTRATO', 'Sobre valor del contrato'
    VALOR_PAGO     = 'VALOR_PAGO',     'Sobre valor del pago'


# Alias para retrocompatibilidad con el modelo existente ConfigEstampilla
BaseAplicacionEstampilla = BaseAplicacionDescuento


class TipoRetencion(models.TextChoices):
    RENTA   = 'RENTA',   'Retención en la Fuente (Renta)'
    ICA     = 'ICA',     'Reteica (Industria y Comercio)'
    IVA     = 'IVA',     'ReteIVA (Impuesto al Valor Agregado)'
    TIMBRE  = 'TIMBRE',  'Impuesto de Timbre'
    OTRO    = 'OTRO',    'Otra retención tributaria'


class TipoFestivo(models.TextChoices):
    """Tipos de festivos en el sistema"""
    NACIONAL_FIJO = 'NACIONAL_FIJO', 'Nacional - Fecha Fija'
    NACIONAL_EMILIANI = 'NACIONAL_EMILIANI', 'Nacional - Ley Emiliani'
    NACIONAL_PASCUA = 'NACIONAL_PASCUA', 'Nacional - Basado en Pascua'
    EMPRESA = 'EMPRESA', 'Festivo de Empresa'


class CodigoCentroCosto(models.TextChoices):
    ADMINISTRATIVO = 'ADM', 'Administrativo'
    ACUEDUCTO = 'ACU', 'Acueducto'
    ALCANTARILLADO = 'ALC', 'Alcantarillado'
    ASEO = 'ASE', 'Aseo'


CODIGOS_SERVICIO_PUBLICO = ['ACU', 'ALC', 'ASE']


class CentroCostoCatalogo(models.Model):
    codigo = models.CharField(
        max_length=10,
        choices=CodigoCentroCosto.choices,
        unique=True,
        verbose_name='Codigo'
    )
    nombre = models.CharField(max_length=100, verbose_name='Nombre')
    descripcion = models.TextField(blank=True, verbose_name='Descripcion')
    es_servicio_publico = models.BooleanField(
        default=False,
        verbose_name='Es Servicio Publico',
        help_text='True para ACU, ALC, ASE. False para ADM.'
    )
    orden = models.IntegerField(default=0, verbose_name='Orden')
    activo = models.BooleanField(default=True, verbose_name='Activo')

    class Meta:
        db_table = 'configuracion_centrocosto_catalogo'
        verbose_name = 'Centro de Costo (Catalogo)'
        verbose_name_plural = 'Centros de Costo (Catalogo)'
        ordering = ['orden', 'codigo']

    def __str__(self):
        return f'{self.codigo} - {self.nombre}'


class DistribucionCentroCostoVigencia(models.Model):
    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='distribuciones_centros_costo',
        verbose_name='Empresa'
    )
    vigencia = models.ForeignKey(
        'comun.VigenciaFiscal',
        on_delete=models.CASCADE,
        related_name='distribuciones_centros_costo',
        verbose_name='Vigencia Fiscal'
    )
    centro_costo = models.ForeignKey(
        CentroCostoCatalogo,
        on_delete=models.CASCADE,
        related_name='distribuciones',
        verbose_name='Centro de Costo',
        limit_choices_to={'es_servicio_publico': True}
    )
    activo = models.BooleanField(default=True, verbose_name='Servicio activo')
    porcentaje_aporte = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Porcentaje de Aporte (%)'
    )

    class Meta:
        db_table = 'configuracion_distribucion_centrocosto_vigencia'
        verbose_name = 'Distribucion Centro de Costo por Vigencia'
        verbose_name_plural = 'Distribuciones Centros de Costo por Vigencia'
        unique_together = [['empresa', 'vigencia', 'centro_costo']]
        ordering = ['centro_costo__orden']

    def __str__(self):
        return f'{self.empresa} | {self.vigencia.anio} | {self.centro_costo.codigo}: {self.porcentaje_aporte}%'

    def clean(self):
        super().clean()
        if not self.activo:
            self.porcentaje_aporte = 0
            return
        qs = DistribucionCentroCostoVigencia.objects.filter(
            empresa=self.empresa,
            vigencia=self.vigencia,
            activo=True
        ).exclude(pk=self.pk)
        total_otros = qs.aggregate(total=Sum('porcentaje_aporte'))['total'] or 0
        total = float(total_otros) + float(self.porcentaje_aporte)
        if total > 100:
            raise ValidationError(
                {'porcentaje_aporte': f'La suma de porcentajes excede el 100% ({total}%). Reduce el valor.'}
            )


class FestivoEmpresa(models.Model):
    """
    Festivos personalizados definidos por cada empresa.
    Los festivos nacionales se calculan automáticamente según Ley 51 de 1983.
    """
    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='festivos_personalizados',
        verbose_name='Empresa'
    )
    fecha = models.DateField(
        verbose_name='Fecha del festivo'
    )
    nombre = models.CharField(
        max_length=100,
        verbose_name='Nombre del festivo',
        help_text='Ej: Aniversario de la empresa, Día del empleado, etc.'
    )
    descripcion = models.TextField(
        blank=True,
        verbose_name='Descripción'
    )
    es_recurrente = models.BooleanField(
        default=False,
        verbose_name='Es recurrente',
        help_text='Si es True, se repite cada año en la misma fecha'
    )
    activo = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de creación'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de actualización'
    )

    class Meta:
        db_table = 'configuracion_festivo_empresa'
        verbose_name = 'Festivo de Empresa'
        verbose_name_plural = 'Festivos de Empresa'
        unique_together = [['empresa', 'fecha']]
        ordering = ['fecha', 'nombre']

    def __str__(self):
        recurrente_str = ' (recurrente)' if self.es_recurrente else ''
        return f"{self.nombre}{recurrente_str} - {self.fecha}"

    def clean(self):
        """Validar que no sea un festivo nacional"""
        from apps.comun.utils.festivos_colombianos import es_festivo_colombiano

        if es_festivo_colombiano(self.fecha):
            # Obtener el nombre del festivo nacional
            from apps.comun.utils.festivos_colombianos import obtener_nombre_festivo
            nombre_festivo = obtener_nombre_festivo(self.fecha) or 'festivo nacional'
            raise ValidationError({
                'fecha': f'Esta fecha ya es un {nombre_festivo} y no puede agregarse como festivo de empresa.'
            })

        # Validar que no exista otro festivo de empresa en la misma fecha para esta empresa
        existe = FestivoEmpresa.objects.filter(
            empresa=self.empresa,
            fecha=self.fecha
        ).exclude(pk=self.pk).exists()
        if existe:
            raise ValidationError({
                'fecha': 'Ya existe un festivo de empresa para esta fecha.'
            })


class ConfigEstampilla(models.Model):
    """
    Estampillas fiscales configurables por entidad pública o EICE.
    Cada entidad define sus propias estampillas, tasas y cuentas contables.
    Ejemplos: ProUdenar 0.5%, ProCultura 2%, Adulto Mayor 4%, Deporte 2.5%
    """
    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='estampillas',
        verbose_name='Empresa'
    )
    nombre = models.CharField(
        max_length=100,
        verbose_name='Nombre de la estampilla',
        help_text='Ej: ProUdenar, ProCultura, Adulto Mayor, Deporte y Recreación'
    )
    descripcion = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Descripción'
    )
    tasa = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Tasa (%)',
        help_text='Porcentaje a retener. Ej: 0.5 para 0.5%, 2.0 para 2%'
    )
    base_aplicacion = models.CharField(
        max_length=20,
        choices=BaseAplicacionEstampilla.choices,
        default=BaseAplicacionEstampilla.VALOR_PAGO,
        verbose_name='Base de aplicación',
        help_text='Si se calcula sobre el valor total del contrato o sobre cada pago'
    )
    cuenta_contable = models.ForeignKey(
        'presupuestal.CatalogoContable',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='estampillas_config',
        verbose_name='Cuenta contable (pasivo)',
        help_text='Cuenta del PGC donde se registra la retención. Normalmente subcuenta de 2440.'
    )
    activa = models.BooleanField(
        default=True,
        verbose_name='Activa',
        help_text='Solo las estampillas activas se aplican en los pagos'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Fecha de actualización')

    class Meta:
        db_table = 'configuracion_estampilla'
        verbose_name = 'Estampilla fiscal'
        verbose_name_plural = 'Estampillas fiscales'
        unique_together = [['empresa', 'nombre']]
        ordering = ['nombre']

    def __str__(self):
        estado = 'activa' if self.activa else 'inactiva'
        return f"{self.nombre} ({self.tasa}%) — {self.empresa} [{estado}]"


class ConfigRetencionTributaria(models.Model):
    """
    Retenciones tributarias configurables por entidad.
    Aplicadas automáticamente al generar el asiento contable del PP.
    Ejemplos: Retención en la fuente renta 2.5%, ReteICA 0.5%, ReteIVA 15%.
    Cuentas RCP: renta/timbre → 2436, ReteIVA → 2445.
    """
    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='retenciones_tributarias',
        verbose_name='Empresa'
    )
    nombre = models.CharField(
        max_length=100,
        verbose_name='Nombre',
        help_text='Ej: Retención Renta Servicios, ReteICA Bogotá, ReteIVA'
    )
    tipo = models.CharField(
        max_length=10,
        choices=TipoRetencion.choices,
        default=TipoRetencion.RENTA,
        verbose_name='Tipo de retención'
    )
    descripcion = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Descripción'
    )
    tasa = models.DecimalField(
        max_digits=6,
        decimal_places=4,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Tasa (%)',
        help_text='Porcentaje a retener. Ej: 2.5 para 2.5%, 15 para 15%'
    )
    base_aplicacion = models.CharField(
        max_length=20,
        choices=BaseAplicacionDescuento.choices,
        default=BaseAplicacionDescuento.VALOR_PAGO,
        verbose_name='Base de aplicación'
    )
    cuenta_contable = models.ForeignKey(
        'presupuestal.CatalogoContable',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='retenciones_config',
        verbose_name='Cuenta contable (pasivo)',
        help_text='2436 para renta/timbre/ICA, 2445 para IVA'
    )
    activa = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Fecha de actualización')

    class Meta:
        db_table = 'configuracion_retencion_tributaria'
        verbose_name = 'Retención tributaria'
        verbose_name_plural = 'Retenciones tributarias'
        unique_together = [['empresa', 'nombre']]
        ordering = ['tipo', 'nombre']

    def __str__(self):
        estado = 'activa' if self.activa else 'inactiva'
        return f"{self.get_tipo_display()} — {self.nombre} ({self.tasa}%) [{estado}]"


# =============================================================================
# RESPONSABLES DEL SISTEMA — transversal a todos los módulos.
# Ver: ANALISIS_RESPONSABLES_SISTEMA.md (v2)
# =============================================================================
import hashlib

from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.utils import timezone


class TipoVinculo(models.TextChoices):
    EMPLEADO_PLANTA    = 'PLANTA',             'Empleado de Planta'
    PROVISIONAL        = 'PROVISIONAL',        'Empleado Provisional'
    TRABAJADOR_OFICIAL = 'TRABAJADOR_OFICIAL', 'Trabajador Oficial'
    OPS                = 'OPS',                'Contratista OPS'
    COMISION           = 'COMISION',           'Funcionario en Comisión'
    OTRO               = 'OTRO',               'Otro'


class TipoResponsable(models.TextChoices):
    # Autoridad
    REPRESENTANTE_LEGAL   = 'REPRESENTANTE_LEGAL',   'Representante Legal'
    ORDENADOR_GASTO       = 'ORDENADOR_GASTO',       'Ordenador del Gasto'
    ORDENADOR_DELEGADO    = 'ORDENADOR_DELEGADO',    'Ordenador del Gasto (Delegado)'
    # Financieros
    JEFE_PRESUPUESTO      = 'JEFE_PRESUPUESTO',      'Jefe de Presupuesto'
    CONTADOR              = 'CONTADOR',              'Contador'
    TESORERO              = 'TESORERO',              'Tesorero'
    REVISOR_FISCAL        = 'REVISOR_FISCAL',        'Revisor Fiscal'
    # Administrativos
    SECRETARIO_GENERAL    = 'SECRETARIO_GENERAL',    'Secretario General'
    JEFE_JURIDICO         = 'JEFE_JURIDICO',         'Jefe Jurídico / Contratación'
    SUPERVISOR_CONTRATOS  = 'SUPERVISOR_CONTRATOS',  'Supervisor de Contratos'
    JEFE_NOMINA           = 'JEFE_NOMINA',           'Jefe de Nómina'
    # Comerciales / Servicios públicos
    JEFE_CARTERA          = 'JEFE_CARTERA',          'Jefe de Cartera'
    RESPONSABLE_COMERCIAL = 'RESPONSABLE_COMERCIAL', 'Responsable Comercial'
    OTRO                  = 'OTRO',                  'Otro'


class RolEnDocumento(models.TextChoices):
    ELABORO     = 'ELABORO',     'Elaboró'
    REVISO      = 'REVISO',      'Revisó'
    APROBO      = 'APROBO',      'Aprobó'
    VISTO_BUENO = 'VISTO_BUENO', 'Visto Bueno'
    FIRMO       = 'FIRMO',       'Firmó'


class TipoDocumentoFirmable(models.TextChoices):
    """Catálogo de documentos firmables. Extender libremente sin romper nada."""
    # Presupuestal
    CDP = 'CDP', 'Certificado Disponibilidad Presupuestal'
    RP  = 'RP',  'Registro Presupuestal'
    OP  = 'OP',  'Obligación Presupuestal'
    PP  = 'PP',  'Pago Presupuestal'
    # Contabilidad
    COMPROBANTE_EGRESO = 'COMPROBANTE_EGRESO', 'Comprobante de Egreso'
    COMPROBANTE_PILA   = 'COMPROBANTE_PILA',   'Comprobante PILA'
    ESTADO_FINANCIERO  = 'ESTADO_FINANCIERO',  'Estado Financiero'
    INFORME_SSPD       = 'INFORME_SSPD',       'Informe SSPD'
    # Nómina
    COLILLA_NOMINA      = 'COLILLA_NOMINA',      'Colilla de Nómina'
    LIQUIDACION_LABORAL = 'LIQUIDACION_LABORAL', 'Liquidación Laboral'
    PRIMA_CESANTIAS     = 'PRIMA_CESANTIAS',     'Prima / Cesantías'
    NOMINA_DIAN         = 'NOMINA_DIAN',         'Nómina Electrónica DIAN'
    # Contratación
    ESTUDIO_PREVIO       = 'ESTUDIO_PREVIO',       'Estudio Previo'
    CONTRATO             = 'CONTRATO',             'Contrato / Minuta'
    ACTA_INICIO          = 'ACTA_INICIO',          'Acta de Inicio'
    INFORME_SUPERVISION  = 'INFORME_SUPERVISION',  'Informe de Supervisión'
    ACTA_LIQUIDACION_CTO = 'ACTA_LIQUIDACION_CTO', 'Acta de Liquidación de Contrato'
    # Comercial / Deudores
    FACTURA_COMERCIAL    = 'FACTURA_COMERCIAL',    'Factura de Servicios'
    ACUERDO_PAGO         = 'ACUERDO_PAGO',         'Acuerdo de Pago'
    RESOLUCION_TARIFARIA = 'RESOLUCION_TARIFARIA', 'Resolución Tarifaria'


class ResponsableSistemaManager(models.Manager):
    """Manager que fuerza el filtro multi-tenant y optimiza queries."""

    def for_request(self, request):
        empresa_id = getattr(getattr(request, 'user', None), 'empresa_id', None)
        if not empresa_id:
            raise PermissionDenied('Usuario sin empresa asignada')
        return self.filter(empresa_id=empresa_id).select_related('beneficiario')

    def activos_de(self, empresa, tipo_documento=None, rol=None):
        qs = self.filter(empresa=empresa, es_activo=True).select_related('beneficiario')
        if tipo_documento:
            qs = qs.filter(roles_documento__tipo_documento=tipo_documento)
        if rol:
            qs = qs.filter(roles_documento__rol=rol)
        return qs.distinct().order_by('orden_visualizacion', 'tipo_responsable')


class ResponsableSistema(models.Model):
    """
    Persona institucional autorizada para firmar documentos.
    Ver ADR-001/002/003 en ANALISIS_RESPONSABLES_SISTEMA.md
    """
    empresa = models.ForeignKey(
        'comun.Empresa',
        on_delete=models.CASCADE,
        related_name='responsables_sistema',
        verbose_name='Empresa',
    )
    tipo_responsable = models.CharField(
        max_length=40,
        choices=TipoResponsable.choices,
        verbose_name='Tipo de responsable',
    )
    tipo_vinculo = models.CharField(
        max_length=30,
        choices=TipoVinculo.choices,
        default=TipoVinculo.EMPLEADO_PLANTA,
        verbose_name='Tipo de vínculo',
    )

    # Persona: vinculada a Beneficiarios o manual (XOR validado en clean)
    beneficiario = models.ForeignKey(
        'beneficiarios.Beneficiario',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='roles_responsable_sistema',
        verbose_name='Beneficiario',
    )
    nombre_manual = models.CharField(max_length=200, blank=True, verbose_name='Nombre (manual)')
    cargo_manual = models.CharField(max_length=200, blank=True, verbose_name='Cargo (manual)')

    # Datos profesionales (PII — proteger en serializers)
    numero_tarjeta_profesional = models.CharField(
        max_length=30, blank=True,
        verbose_name='Tarjeta profesional',
        help_text='Para contadores: T.P. expedida por la Junta Central de Contadores.',
    )

    # OPS
    numero_contrato_ops = models.CharField(max_length=50, blank=True)
    fecha_inicio_ops    = models.DateField(null=True, blank=True)
    fecha_fin_ops       = models.DateField(null=True, blank=True)

    # ---- Transición E2 → E6: ancla 1:1 con el modelo viejo ResponsableDocumento.
    # Permite sincronización idempotente durante doble escritura.
    # Se elimina en Etapa E6 cuando se borra el modelo viejo.
    legacy_responsable_documento = models.OneToOneField(
        'presupuestal.ResponsableDocumento',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='responsable_sistema_sincronizado',
        verbose_name='Origen legacy (transición)',
        help_text='Referencia al ResponsableDocumento viejo. Se elimina en E6.',
    )

    # Control
    es_activo = models.BooleanField(default=True)
    orden_visualizacion = models.PositiveIntegerField(default=0)
    observaciones = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ResponsableSistemaManager()

    class Meta:
        db_table = 'configuracion_responsable_sistema'
        verbose_name = 'Responsable del Sistema'
        verbose_name_plural = 'Responsables del Sistema'
        ordering = ['orden_visualizacion', 'tipo_responsable']
        indexes = [
            models.Index(fields=['empresa', 'es_activo', 'tipo_responsable']),
            models.Index(fields=['empresa', 'tipo_vinculo']),
        ]
        constraints = [
            models.CheckConstraint(
                check=Q(beneficiario__isnull=False) | ~Q(nombre_manual=''),
                name='responsable_tiene_persona',
            ),
        ]

    # ---- Validaciones ----
    def clean(self):
        if not self.beneficiario and not self.nombre_manual:
            raise ValidationError('Debe especificar un beneficiario o un nombre manual')
        if self.tipo_vinculo == TipoVinculo.OPS and self.fecha_inicio_ops and self.fecha_fin_ops:
            if self.fecha_inicio_ops > self.fecha_fin_ops:
                raise ValidationError('fecha_inicio_ops no puede ser posterior a fecha_fin_ops')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    # ---- Display helpers ----
    @property
    def nombre_completo(self) -> str:
        if self.beneficiario:
            return self.beneficiario.nombre_completo
        return self.nombre_manual or self.get_tipo_responsable_display()

    @property
    def cargo(self) -> str:
        if self.cargo_manual:
            return self.cargo_manual
        if self.beneficiario and getattr(self.beneficiario, 'cargo', None):
            return self.beneficiario.cargo
        return self.get_tipo_responsable_display()

    @property
    def contrato_ops_vigente(self) -> bool:
        if self.tipo_vinculo != TipoVinculo.OPS:
            return True
        hoy = timezone.localdate()
        if self.fecha_inicio_ops and hoy < self.fecha_inicio_ops:
            return False
        if self.fecha_fin_ops and hoy > self.fecha_fin_ops:
            return False
        return True

    def __str__(self):
        return f'{self.get_tipo_responsable_display()} — {self.nombre_completo}'


class ResponsableRolDocumento(models.Model):
    """
    M:N — preserva la granularidad documento×rol que existía como
    columnas `rol_en_X` en el modelo viejo.
    """
    responsable = models.ForeignKey(
        ResponsableSistema,
        on_delete=models.CASCADE,
        related_name='roles_documento',
    )
    tipo_documento = models.CharField(max_length=40, choices=TipoDocumentoFirmable.choices)
    rol = models.CharField(max_length=20, choices=RolEnDocumento.choices)
    orden = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'configuracion_responsable_rol_documento'
        ordering = ['tipo_documento', 'orden']
        constraints = [
            models.UniqueConstraint(
                fields=['responsable', 'tipo_documento', 'rol'],
                name='uniq_responsable_doc_rol',
            ),
        ]
        indexes = [
            models.Index(fields=['tipo_documento', 'rol']),
        ]

    def __str__(self):
        return f'{self.responsable_id} {self.tipo_documento}/{self.rol}'


class AsignacionResponsableDocumentoManager(models.Manager):
    def crear_snapshot(self, *, responsable, modulo, tipo_documento,
                       documento_numero, rol, empresa, documento_id=None):
        """Único punto autorizado de creación. Hash se calcula en save()."""
        return self.create(
            responsable=responsable,
            empresa=empresa,
            nombre=responsable.nombre_completo,
            cargo=responsable.cargo,
            tipo_responsable=responsable.tipo_responsable,
            tipo_vinculo=responsable.tipo_vinculo,
            modulo=modulo,
            tipo_documento=tipo_documento,
            documento_numero=documento_numero,
            documento_id=documento_id,
            rol=rol,
        )


class AsignacionResponsableDocumento(models.Model):
    """
    Snapshot inmutable de quién firmó qué documento.
    UPDATE/DELETE bloqueados a nivel ORM (y vía trigger PostgreSQL).
    """
    responsable = models.ForeignKey(
        ResponsableSistema,
        on_delete=models.SET_NULL,
        null=True,
        related_name='asignaciones_documentos',
    )
    empresa = models.ForeignKey('comun.Empresa', on_delete=models.PROTECT)

    # Snapshot
    nombre = models.CharField(max_length=200)
    cargo = models.CharField(max_length=200)
    tipo_responsable = models.CharField(max_length=40)
    tipo_vinculo = models.CharField(max_length=30, blank=True)

    # Documento
    modulo = models.CharField(max_length=30)
    tipo_documento = models.CharField(max_length=40, choices=TipoDocumentoFirmable.choices)
    documento_numero = models.CharField(max_length=50)
    documento_id = models.IntegerField(null=True, blank=True)

    rol = models.CharField(max_length=20, choices=RolEnDocumento.choices)

    hash_integridad = models.CharField(max_length=64, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = AsignacionResponsableDocumentoManager()

    class Meta:
        db_table = 'configuracion_asignacion_responsable_doc'
        ordering = ['-created_at']
        default_permissions = ('add', 'view')  # ni change ni delete
        indexes = [
            models.Index(fields=['empresa', 'modulo', 'tipo_documento', 'documento_numero']),
            models.Index(fields=['responsable', '-created_at']),
        ]

    def _payload_hash(self) -> str:
        partes = [
            self.nombre or '', self.cargo or '',
            self.tipo_responsable or '', self.tipo_vinculo or '',
            self.modulo or '', self.tipo_documento or '',
            self.documento_numero or '', str(self.documento_id or ''),
            self.rol or '',
        ]
        return hashlib.sha256('|'.join(partes).encode('utf-8')).hexdigest()

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionDenied('AsignacionResponsableDocumento es inmutable (no UPDATE)')
        self.hash_integridad = self._payload_hash()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionDenied('AsignacionResponsableDocumento es inmutable (no DELETE)')

    def verificar_integridad(self) -> bool:
        return self.hash_integridad == self._payload_hash()

    def __str__(self):
        return f'{self.tipo_documento} {self.documento_numero} · {self.rol} · {self.nombre}'
