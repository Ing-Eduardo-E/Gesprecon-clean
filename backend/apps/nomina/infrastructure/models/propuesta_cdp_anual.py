"""
Modelo PropuestaCDPAnual - Propuesta de CDPs Anuales para Revisión
Modelo para gestionar propuestas de CDPs anuales antes de crearlos oficialmente
"""

from apps.comun.models import Empresa, VigenciaFiscal
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class TipoCDPAnual(models.TextChoices):
    """
    Tipos de CDPs Anuales para Nómina

    - SALARIOS_JORNALES: Para pagos de salarios y jornales
    - APORTES_PATRONALES: Para aportes patronales, parafiscales
    """
    SALARIOS_JORNALES = 'salarios_jornales', 'Salarios y Jornales'
    APORTES_PATRONALES = 'aportes_patronales', 'Aportes Patronales y Parafiscales'


class EstadoPropuestaCDP(models.TextChoices):
    """
    Estados de una Propuesta de CDP Anual
    """
    BORRADOR = 'borrador', 'Borrador (En Elaboración)'
    PARA_REVISION = 'para_revision', 'Para Revisión'
    APROBADA = 'aprobada', 'Aprobada (CDPs Creados)'
    RECHAZADA = 'rechazada', 'Rechazada'


class PropuestaCDPAnual(models.Model):
    """
    Propuesta de CDP Anual - Documento para Revisión

    Propuesta de CDPs anuales para nómina que permite revisar
    y validar los valores antes de crear los documentos oficiales.

    Características:
    - Propuesta con cálculos automáticos de valores
    - Desglose por centros de costos
    - Desglose por tipo de gasto
    - Estado de revisión (borrador → aprobada → CDPs creados)
    - Empleados considerados

    Flujo:
    1. Sistema genera propuesta automáticamente → ESTADO = BORRADOR
    2. Usuario revisa propuesta → ESTADO = PARA_REVISION
    3. Usuario aprueba propuesta → ESTADO = APROBADA
    4. Sistema crea CDPs oficiales → ESTADO = APROBADA
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='propuestas_cdp_anual',
        verbose_name='Empresa',
        help_text='Empresa propietaria de la propuesta'
    )

    vigencia = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.CASCADE,
        related_name='propuestas_cdp_anual',
        verbose_name='Vigencia Fiscal',
        help_text='Vigencia fiscal asociada'
    )

    # ========================================
    # IDENTIFICACIÓN
    # ========================================
    anio = models.IntegerField(
        verbose_name='Año',
        help_text='Año fiscal del CDP'
    )

    tipo_cdp = models.CharField(
        max_length=25,
        choices=TipoCDPAnual.choices,
        verbose_name='Tipo de CDP',
        help_text='Tipo de CDP (salarios o aportes)'
    )

    estado = models.CharField(
        max_length=20,
        choices=EstadoPropuestaCDP.choices,
        default=EstadoPropuestaCDP.BORRADOR,
        verbose_name='Estado',
        help_text='Estado de la propuesta'
    )

    # ========================================
    # VALORES DE LA PROPUESTA
    # ========================================
    valor_total_propuesto = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Total Propuesto',
        help_text='Valor total del CDP propuesto'
    )

    valor_salarios_jornales = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Salarios y Jornales',
        help_text='Valor para salarios y jornales'
    )

    valor_aportes_patronales = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Aportes Patronales',
        help_text='Valor para aportes patronales'
    )

    valor_parafiscales = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Parafiscales',
        help_text='Valor para parafiscales'
    )

    # ========================================
    # DISTRIBUCIÓN POR CENTROS DE COSTOS
    # ========================================
    distribucion_centros = models.JSONField(
        default=dict,
        verbose_name='Distribución por Centros',
        help_text='Distribución por centros de costos (JSON)'
    )

    # ========================================
    # EMPLEADOS CONSIDERADOS
    # ========================================
    num_empleados_considerados = models.IntegerField(
        default=0,
        verbose_name='Empleados Considerados',
        help_text='Número de empleados considerados en el cálculo'
    )

    empleados_ids = models.JSONField(
        default=list,
        verbose_name='IDs de Empleados',
        help_text='Lista de IDs de empleados considerados'
    )

    # ========================================
    # FECHAS Y CONTROL
    # ========================================
    fecha_propuesta = models.DateField(
        auto_now_add=True,
        verbose_name='Fecha de Propuesta',
        help_text='Fecha en que se generó la propuesta'
    )

    fecha_aprobacion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Aprobación',
        help_text='Fecha en que se aprobó la propuesta'
    )

    fecha_creacion_cdp = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Creación de CDP',
        help_text='Fecha en que se crearon los CDPs oficiales'
    )

    # ========================================
    # CDP OFICIAL CREADO
    # ========================================
    cdp_oficial_id = models.IntegerField(
        null=True,
        blank=True,
        verbose_name='ID del CDP Oficial',
        help_text='ID del CDP oficial creado desde esta propuesta'
    )

    # ========================================
    # OBSERVACIONES
    # ========================================
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones',
        help_text='Observaciones sobre la propuesta'
    )

    motivo_rechazo = models.TextField(
        blank=True,
        null=True,
        verbose_name='Motivo de Rechazo',
        help_text='Motivo de rechazo (si aplica)'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='propuestas_cdp_anual_creadas',
        verbose_name='Creado Por',
        help_text='Usuario que creó la propuesta'
    )

    aprobado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='propuestas_cdp_anual_aprobadas',
        verbose_name='Aprobado Por',
        help_text='Usuario que aprobó la propuesta'
    )

    class Meta:
        verbose_name = 'Propuesta de CDP Anual'
        verbose_name_plural = 'Propuestas de CDPs Anuales'
        db_table = 'propuestas_cdp_anual'
        ordering = ['-fecha_propuesta']

        # Constraints
        unique_together = [('empresa', 'vigencia', 'anio', 'tipo_cdp')]

        # Índices
        indexes = [
            models.Index(fields=['empresa', 'vigencia', 'anio'], name='prop_cdp_emp_vig_idx'),
            models.Index(fields=['estado'], name='prop_cdp_estado_idx'),
            models.Index(fields=['fecha_propuesta'], name='prop_cdp_fecha_idx'),
        ]

        # Validaciones
        constraints = [
            models.CheckConstraint(
                check=Q(valor_total_propuesto__gte=0),
                name='prop_cdp_val_total_no_neg'
            ),
            models.CheckConstraint(
                check=Q(num_empleados_considerados__gte=0),
                name='prop_cdp_num_emp_no_neg'
            ),
        ]

    def __str__(self):
        estado_display = self.get_estado_display()
        tipo_display = self.get_tipo_cdp_display()
        return f'Propuesta CDP {tipo_display} - {self.anio} - {estado_display}'

    # ========================================
    # PROPIEDADES CALCULADAS
    # ========================================

    @property
    def porcentaje_salarios_jornales(self) -> float:
        """
        Porcentaje de salarios y jornales sobre el total

        Returns:
            float: Porcentaje (0-100)
        """
        if self.valor_total_propuesto == 0:
            return 0.0
        return (self.valor_salarios_jornales / self.valor_total_propuesto) * 100

    @property
    def porcentaje_aportes_patronales(self) -> float:
        """
        Porcentaje de aportes patronales sobre el total

        Returns:
            float: Porcentaje (0-100)
        """
        if self.valor_total_propuesto == 0:
            return 0.0
        return (self.valor_aportes_patronales / self.valor_total_propuesto) * 100

    @property
    def porcentaje_parafiscales(self) -> float:
        """
        Porcentaje de parafiscales sobre el total

        Returns:
            float: Porcentaje (0-100)
        """
        if self.valor_total_propuesto == 0:
            return 0.0
        return (self.valor_parafiscales / self.valor_total_propuesto) * 100

    @property
    def esta_completa(self) -> bool:
        """
        Indica si la propuesta está completa

        Returns:
            bool: True si está completa
        """
        return (
            self.num_empleados_considerados > 0 and
            self.valor_total_propuesto > 0 and
            self.distribucion_centros
        )

    @property
    def puede_aprobarse(self) -> bool:
        """
        Indica si la propuesta puede aprobarse

        Returns:
            bool: True si puede aprobarse
        """
        return (
            self.estado == EstadoPropuestaCDP.PARA_REVISION and
            self.esta_completa
        )

    @property
    def cdps_creados(self) -> bool:
        """
        Indica si los CDPs oficiales ya fueron creados

        Returns:
            bool: True si los CDPs ya existen
        """
        return self.cdp_oficial_id is not None

    # ========================================
    # MÉTODOS DE NEGOCIO
    # ========================================

    def marcar_para_revision(self) -> None:
        """
        Marca la propuesta para revisión

        Raises:
            ValidationError: Si la propuesta no está completa
        """
        if not self.esta_completa:
            raise ValidationError({
                'estado': 'La propuesta debe estar completa para marcar para revisión. '
                          'Faltan empleados o valores.'
            })

        self.estado = EstadoPropuestaCDP.PARA_REVISION
        self.save()

    def aprobar_propuesta(self, usuario) -> None:
        """
        Aprueba la propuesta

        Args:
            usuario: Usuario que aprueba

        Raises:
            ValidationError: Si la propuesta no está para revisión
        """
        if self.estado != EstadoPropuestaCDP.PARA_REVISION:
            raise ValidationError({
                'estado': f'Solo se pueden aprobar propuestas en estado {EstadoPropuestaCDP.PARA_REVISION}. '
                          f'Estado actual: {self.get_estado_display()}'
            })

        if not self.esta_completa:
            raise ValidationError({
                'estado': 'La propuesta debe estar completa para aprobarse'
            })

        from datetime import date
        self.estado = EstadoPropuestaCDP.APROBADA
        self.aprobado_por = usuario
        self.fecha_aprobacion = date.today()
        self.save()

    def rechazar_propuesta(self, motivo: str, usuario) -> None:
        """
        Rechaza la propuesta

        Args:
            motivo: Motivo del rechazo
            usuario: Usuario que rechaza

        Raises:
            ValidationError: Si la propuesta ya está aprobada
        """
        if self.estado == EstadoPropuestaCDP.APROBADA:
            raise ValidationError({
                'estado': 'No se pueden rechazar propuestas ya aprobadas y con CDPs creados'
            })

        self.estado = EstadoPropuestaCDP.RECHAZADA
        self.motivo_rechazo = motivo
        self.aprobado_por = usuario
        self.save()

    def marcar_cdps_creados(self, cdp_id: int) -> None:
        """
        Marca que los CDPs oficiales fueron creados

        Args:
            cdp_id: ID del CDP oficial creado
        """
        self.cdp_oficial_id = cdp_id
        self.fecha_creacion_cdp = date.today()
        self.save()

    def obtener_distribucion_por_centro(self) -> dict:
        """
        Obtiene distribución por centro de costos

        Returns:
            dict: Distribución por centro
        """
        if not self.distribucion_centros:
            return {}

        return {
            centro: {
                'valor': datos.get('valor', 0),
                'porcentaje': datos.get('porcentaje', 0)
            }
            for centro, datos in self.distribucion_centros.items()
        }

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar año positivo
        if self.anio <= 0:
            raise ValidationError({'anio': 'El año debe ser positivo'})

        # Validar valores positivos
        if self.valor_total_propuesto < 0:
            raise ValidationError({'valor_total_propuesto': 'El valor total no puede ser negativo'})

        if self.valor_salarios_jornales < 0:
            raise ValidationError({'valor_salarios_jornales': 'El valor no puede ser negativo'})

        if self.valor_aportes_patronales < 0:
            raise ValidationError({'valor_aportes_patronales': 'El valor no puede ser negativo'})

        if self.valor_parafiscales < 0:
            raise ValidationError({'valor_parafiscales': 'El valor no puede ser negativo'})

        # Validar que la suma de componentes coincida con total
        suma_componentes = (
            self.valor_salarios_jornales +
            self.valor_aportes_patronales +
            self.valor_parafiscales
        )

        if abs(suma_componentes - self.valor_total_propuesto) > 0.01:
            raise ValidationError({
                'valor_total_propuesto': (
                    f'El valor total ({self.valor_total_propuesto}) no coincide con la suma de componentes '
                    f'({suma_componentes}). Deben ser iguales.'
                )
            })

        # Validar distribución por centros
        if self.distribucion_centros:
            suma_distribucion = sum(
                centro.get('valor', 0)
                for centro in self.distribucion_centros.values()
            )

            if abs(suma_distribucion - self.valor_total_propuesto) > 0.01:
                raise ValidationError({
                    'distribucion_centros': (
                        f'La suma de la distribución por centros ({suma_distribucion}) '
                        f'debe coincidir con el valor total ({self.valor_total_propuesto})'
                    )
                })

        # Validar número de empleados positivo
        if self.num_empleados_considerados < 0:
            raise ValidationError({
                'num_empleados_considerados': 'El número de empleados no puede ser negativo'
            })

        # Validar que lista de empleados coincida con número
        if self.empleados_ids and len(self.empleados_ids) != self.num_empleados_considerados:
            raise ValidationError({
                'empleados_ids': (
                    f'El número de IDs de empleados ({len(self.empleados_ids)}) '
                    f'debe coincidir con el número de empleados ({self.num_empleados_considerados})'
                )
            })