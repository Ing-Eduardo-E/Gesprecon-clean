"""
Modelo Django: VigenciaFiscal
Sistema de Gestión Presupuestal - GESPRECON
Multi-tenant con soporte para vigencias fiscales colombianas

Basado en Decreto 111 de 1996
"""
from django.db import models
from django.core.exceptions import ValidationError
from django.db.models import Q


class EstadoVigencia(models.TextChoices):
    """Estados de una vigencia fiscal"""
    ABIERTA = 'ABIERTA', 'Abierta'
    CERRADA = 'CERRADA', 'Cerrada'
    FUTURA = 'FUTURA', 'Futura'


class TipoPeriodo(models.TextChoices):
    """
    Tipo de periodo de la vigencia fiscal.

    Define la frecuencia con la que se crean PeriodoFacturacion dentro de la
    vigencia. No afecta al módulo presupuestal (que siempre opera sobre la
    vigencia anual completa según Decreto 111/1996).

    Valores:
    - ANUAL:    Presupuestal puro (personerías, alcaldías, concejos, etc.).
                No genera subdivisiones de facturación.
    - MENSUAL:  EICE con servicios públicos (acueducto, alcantarillado, aseo).
                Genera 12 PeriodoFacturacion / año (CRA Res. 943/2021 y Ley 142/1994).
                Es la única opción válida para empresas con servicios públicos.

    Nota: TRIMESTRAL y SEMESTRAL se conservan por compatibilidad histórica,
    pero no corresponden a la normativa CRA para servicios domiciliarios.
    """
    ANUAL      = 'ANUAL',      'Anual'
    MENSUAL    = 'MENSUAL',    'Mensual (12 periodos / año)'
    TRIMESTRAL = 'TRIMESTRAL', 'Trimestral (4 periodos / año) — legado'
    SEMESTRAL  = 'SEMESTRAL',  'Semestral (2 periodos / año) — legado'


class VigenciaFiscal(models.Model):
    """
    Modelo de Vigencia Fiscal para sistema presupuestal colombiano

    Representa un anio fiscal de una empresa publica segun Decreto 111/1996.
    Cada empresa puede tener multiples vigencias (historico), pero solo
    UNA vigencia ABIERTA a la vez.

    Estados:
    - ABIERTA: Vigencia activa del anio en curso
    - CERRADA: Vigencia de anio anterior ya cerrada
    - FUTURA: Vigencia del anio siguiente (creada en nov-dic para planificacion)

    Constraints:
    - unique_together: (empresa, anio) - Una sola vigencia por anio
    - check: Solo UNA vigencia ABIERTA por empresa (validado en signal)
    - check: anio >= anio_base_vigencia de la empresa (o 2025 por defecto)
    """

    id = models.AutoField(primary_key=True)

    # Relacion con empresa
    empresa = models.ForeignKey(
        'Empresa',
        on_delete=models.CASCADE,
        related_name='vigencias',
        verbose_name='Empresa',
        help_text='Empresa a la que pertenece esta vigencia'
    )

    # Datos basicos
    anio = models.IntegerField(
        verbose_name='Anio',
        help_text='Anio fiscal de la vigencia (ej: 2025)'
    )

    estado = models.CharField(
        max_length=10,
        choices=EstadoVigencia.choices,
        default=EstadoVigencia.ABIERTA,
        verbose_name='Estado',
        help_text='Estado actual de la vigencia'
    )

    tipo_periodo = models.CharField(
        max_length=10,
        choices=TipoPeriodo.choices,
        default=TipoPeriodo.ANUAL,
        verbose_name='Tipo de Periodo',
        help_text=(
            'ANUAL: entidades sin servicios públicos (presupuestal puro). '
            'MENSUAL: EICE con acueducto/alcantarillado/aseo (CRA Res. 943/2021, Ley 142/1994).'
        )
    )

    # Fechas de control - USAR DateField (no DateTime) para fechas civiles
    fecha_apertura = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Apertura',
        help_text='Fecha en que se abrio la vigencia (01/01/anio)'
    )

    fecha_cierre = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Cierre',
        help_text='Fecha en que se cerro la vigencia (31/12/anio)'
    )

    # Rezago presupuestal (Decreto 111/1996)
    tiene_reservas = models.BooleanField(
        default=False,
        verbose_name='Tiene Reservas Presupuestales',
        help_text='Indica si quedan RP (Reservas Presupuestales) pendientes'
    )

    tiene_cuentas_pagar = models.BooleanField(
        default=False,
        verbose_name='Tiene Cuentas Por Pagar',
        help_text='Indica si quedan CPP (Cuentas Por Pagar) pendientes'
    )

    notas_cierre = models.TextField(
        blank=True,
        null=True,
        verbose_name='Notas de Cierre',
        help_text='Observaciones y notas del cierre de vigencia'
    )

    # Auditoria - mantener DateTimeField para estos campos (son timestamps)
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de creacion'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de actualizacion'
    )

    # Constante para dia de apertura de vigencia futura
    DIA_APERTURA_VIGENCIA_FUTURA = 10  # 10 de Diciembre

    class Meta:
        verbose_name = 'Vigencia Fiscal'
        verbose_name_plural = 'Vigencias Fiscales'
        db_table = 'vigencias_fiscales'
        ordering = ['-anio']  # Mas reciente primero

        # Constraint: Una sola vigencia por anio por empresa
        unique_together = [('empresa', 'anio')]

        # Indices para performance
        indexes = [
            models.Index(fields=['empresa', 'anio'], name='vigencias_empresa_anio_idx'),
            models.Index(fields=['empresa', 'estado'], name='vigencias_empresa_estado_idx'),
            models.Index(fields=['estado'], name='vigencias_estado_idx'),
        ]

        # Constraints
        constraints = [
            # Anio minimo 2025 (se validara dinamicamente segun empresa)
            models.CheckConstraint(
                check=Q(anio__gte=2025),
                name='vigencia_anio_minimo'
            ),
        ]

    def __str__(self):
        rezago_str = ''
        if self.tiene_rezago:
            rezago_parts = []
            if self.tiene_reservas:
                rezago_parts.append('RP')
            if self.tiene_cuentas_pagar:
                rezago_parts.append('CPP')
            rezago_str = f' (Rezago: {", ".join(rezago_parts)})'

        return f'Vigencia {self.anio} - {self.get_estado_display()} - {self.empresa.nombre}{rezago_str}'

    @property
    def esta_abierta(self) -> bool:
        """Indica si la vigencia esta abierta"""
        return self.estado == EstadoVigencia.ABIERTA

    @property
    def esta_cerrada(self) -> bool:
        """Indica si la vigencia esta cerrada"""
        return self.estado == EstadoVigencia.CERRADA

    @property
    def es_futura(self) -> bool:
        """Indica si la vigencia es futura"""
        return self.estado == EstadoVigencia.FUTURA

    @property
    def es_editable(self) -> bool:
        """Indica si la vigencia puede ser editada (solo ABIERTA)"""
        return self.esta_abierta

    @property
    def tiene_rezago(self) -> bool:
        """Indica si tiene rezago presupuestal (RP o CPP)"""
        return self.tiene_reservas or self.tiene_cuentas_pagar

    def get_anio_minimo(self):
        """
        Obtiene el anio minimo permitido para esta empresa.

        Returns:
            int: Anio minimo (anio_base_vigencia de la empresa o 2025)
        """
        if self.empresa and hasattr(self.empresa, 'anio_base_vigencia'):
            return self.empresa.anio_base_vigencia
        return 2025

    def clean(self):
        """Validaciones personalizadas"""
        super().clean()

        # Validaciones que aplican tanto al crear como al actualizar
        # 1. Validar fecha de cierre si esta cerrada
        if self.estado == EstadoVigencia.CERRADA and not self.fecha_cierre:
            raise ValidationError({
                'fecha_cierre': 'Una vigencia CERRADA debe tener fecha de cierre'
            })

        # 2. Validar fecha de apertura si esta abierta
        if self.estado == EstadoVigencia.ABIERTA and not self.fecha_apertura:
            raise ValidationError({
                'fecha_apertura': 'Una vigencia ABIERTA debe tener fecha de apertura'
            })

        # 3. Validar tipo_periodo vs tipo de empresa
        #    - Sin servicios públicos (presupuestal puro): obligatorio ANUAL
        #    - Con servicios públicos (EICE comercial): obligatorio MENSUAL
        #      (CRA Res. 943/2021 y Ley 142/1994 imponen facturación mensual)
        if self.empresa_id:
            empresa = self.empresa
            tiene_servicios_publicos = getattr(empresa, 'tiene_servicios_publicos', False)
            if not tiene_servicios_publicos and self.tipo_periodo != TipoPeriodo.ANUAL:
                raise ValidationError({
                    'tipo_periodo': (
                        'El módulo presupuestal requiere periodicidad ANUAL. '
                        'Solo las empresas EICE con servicios públicos usan otro tipo de periodo.'
                    )
                })
            if tiene_servicios_publicos and self.tipo_periodo not in (
                TipoPeriodo.MENSUAL, TipoPeriodo.TRIMESTRAL, TipoPeriodo.SEMESTRAL
            ):
                raise ValidationError({
                    'tipo_periodo': (
                        'Las EICE con servicios públicos deben usar MENSUAL '
                        '(acueducto, alcantarillado, aseo según CRA Res. 943/2021). '
                        'TRIMESTRAL y SEMESTRAL se aceptan solo por compatibilidad.'
                    )
                })

        # 3. Validar que no haya dos vigencias abiertas (adicional al signal)
        if self.estado == EstadoVigencia.ABIERTA:
            existe_otra_abierta = VigenciaFiscal.objects.filter(
                empresa=self.empresa,
                estado=EstadoVigencia.ABIERTA
            ).exclude(id=self.id).exists()

            if existe_otra_abierta:
                raise ValidationError({
                    'estado': f'Ya existe una vigencia ABIERTA para {self.empresa.nombre}. '
                              'Solo puede haber una vigencia activa por empresa.'
                })

        # Validaciones especificas para creacion o actualizacion
        if self.pk is None:  # Solo al crear nuevos registros
            from apps.comun.services.vigencia_validator import VigenciaValidator
            VigenciaValidator.validar_creacion(self.empresa, self.anio)

    def save(self, *args, **kwargs):
        """Override del save para ejecutar validaciones"""
        skip_validation = kwargs.pop('skip_validation', False)
        if not skip_validation:
            self.full_clean()
        super().save(*args, **kwargs)
