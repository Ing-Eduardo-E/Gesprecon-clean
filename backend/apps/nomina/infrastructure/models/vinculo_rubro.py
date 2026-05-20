"""
Modelo VinculoRubroNomina - Vinculación de Conceptos de Nómina con Rubros Presupuestales
Modelo para vincular los conceptos de nómina con los rubros presupuestales del módulo presupuestal
"""
from apps.comun.models import Empresa, VigenciaFiscal
from django.db import models
from django.db.models import Q


class ConceptoNominaEnum(models.TextChoices):
    """
    Enumeración de Conceptos de Nómina

    Conceptos principales que requieren vinculación con rubros presupuestales
    Mínimo 7 conceptos obligatorios para operar nómina
    """
    # === SERVICIOS PERSONALES ===
    SALARIO_BASICO = 'salario_basico', 'Salario Básico'
    JORNAL = 'jornal', 'Jornal'
    HORAS_EXTRAS = 'horas_extras', 'Horas Extras'

    # === AUXILIOS Y SUBSIDIOS ===
    AUXILIO_TRANSPORTE = 'auxilio_transporte', 'Auxilio de Transporte'
    AUXILIO_ALIMENTACION = 'auxilio_alimentacion', 'Auxilio de Alimentación'
    AUXILIO_CONECTIVIDAD = 'auxilio_conectividad', 'Auxilio de Conectividad'

    # === PRESTACIONES SOCIALES ===
    PRIMA_SERVICIOS = 'prima_servicios', 'Prima de Servicios'
    PRIMA_NAVIDAD = 'prima_navidad', 'Prima de Navidad'
    VACACIONES = 'vacaciones', 'Vacaciones'
    CESANTIAS = 'cesantias', 'Cesantías'
    INTERESES_CESANTIAS = 'intereses_cesantias', 'Intereses de Cesantías'

    # === SEGURIDAD SOCIAL PATRONAL (PILA) ===
    APORTE_SALUD = 'aporte_salud', 'Aporte Patronal Salud (8.5%)'
    APORTE_PENSION = 'aporte_pension', 'Aporte Patronal Pensión (12%)'
    APORTE_ARL = 'aporte_arl', 'Aporte ARL (Riesgos Laborales)'

    # === PARAFISCALES ===
    APORTE_CCF = 'aporte_ccf', 'Aporte Caja de Compensación (4%)'
    APORTE_SENA = 'aporte_sena', 'Aporte SENA (0.5%)'
    APORTE_ICBF = 'aporte_icbf', 'Aporte ICBF (3%)'
    APORTE_ESAP = 'aporte_esap', 'Aporte ESAP (0.5%)'
    APORTE_MINEDU = 'aporte_minedu', 'Aporte Ministerio Educación (1%)'


class VinculoRubroNomina(models.Model):
    """
    Vinculo Rubro Nomina - Mapeo de Conceptos a Rubros Presupuestales

    Implementa la vinculación entre conceptos de nómina y rubros presupuestales:
    - 1 vinculo = 1 concepto nómina ↔ 1 rubro presupuestal
    - Permite configuración por vigencia fiscal
    - Porcentaje de aplicación para distribuir montos
    - Control de activación/inactivación
    - Validación de saldo en rubro presupuestal

    Características:
    - Un registro por empresa-vigencia-concepto
    - Soporte para entidades públicas y EICE
    - Activación para habilitar/deshabilitar conceptos
    - Porcentaje de aplicación (para conceptos que se distribuyen)

    Flujo:
    1. Usuario configura parámetros generales (Paso 2)
    2. Usuario vincula 7+ conceptos a rubros con saldo
    3. Sistema valida que se cumpla el Paso 3
    4. Usuario puede generar CDPs anuales
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='vinculos_rubros_nomina',
        verbose_name='Empresa',
        help_text='Empresa propietaria del vínculo'
    )

    vigencia = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.CASCADE,
        related_name='vinculos_rubros_nomina',
        verbose_name='Vigencia Fiscal',
        help_text='Vigencia fiscal asociada'
    )

    rubro_presupuestal = models.ForeignKey(
        'presupuestal.RubroPresupuestal',
        on_delete=models.PROTECT,
        related_name='vinculos_nomina',
        verbose_name='Rubro Presupuestal',
        help_text='Rubro presupuestal vinculado'
    )

    # ========================================
    # IDENTIFICACIÓN DEL CONCEPTO
    # ========================================
    concepto_nomina = models.CharField(
        max_length=30,
        choices=ConceptoNominaEnum.choices,
        verbose_name='Concepto de Nómina',
        help_text='Concepto de nómina vinculado'
    )

    codigo_concepto = models.CharField(
        max_length=50,
        db_index=True,
        verbose_name='Código Concepto',
        help_text='Código del concepto de nómina (ej: SAL_BAS, AUX_TRAN)'
    )

    nombre_concepto = models.CharField(
        max_length=255,
        verbose_name='Nombre Concepto',
        help_text='Nombre descriptivo del concepto de nómina'
    )

    # ========================================
    # CONFIGURACIÓN DEL VÍNCULO
    # ========================================
    porcentaje_aplicacion = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=100.00,
        verbose_name='Porcentaje de Aplicación',
        help_text=(
            'Porcentaje de aplicación del concepto sobre el rubro. '
            '100% por defecto. Para conceptos que se distribuyen entre múltiples rubros.'
        )
    )

    activo = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='True si el vínculo está activo para el cálculo de nómina'
    )

    # ========================================
    # OBSERVACIONES
    # ========================================
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones',
        help_text='Observaciones generales sobre el vínculo'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='vinculos_rubros_creados',
        verbose_name='Creado Por',
        help_text='Usuario que creó el vínculo'
    )

    modificado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='vinculos_rubros_modificados',
        verbose_name='Modificado Por',
        help_text='Usuario que modificó el vínculo por última vez'
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    fecha_modificacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de Modificación'
    )

    class Meta:
        verbose_name = 'Vinculo Rubro Nómina'
        verbose_name_plural = 'Vínculos Rubros Nómina'
        db_table = 'vinculos_rubros_nomina'
        ordering = ['concepto_nomina']

        # Constraints
        unique_together = [('empresa', 'vigencia', 'concepto_nomina')]

        # Índices
        indexes = [
            models.Index(fields=['empresa', 'vigencia', 'concepto_nomina'], name='vinc_rub_emp_vig_idx'),
            models.Index(fields=['rubro_presupuestal'], name='vinc_rub_rubro_idx'),
            models.Index(fields=['activo'], name='vinc_rub_act_idx'),
            models.Index(fields=['codigo_concepto'], name='vinc_rub_cod_idx'),
        ]

        # Validaciones
        constraints = [
            models.CheckConstraint(
                check=Q(porcentaje_aplicacion__gt=0) & Q(porcentaje_aplicacion__lte=100),
                name='vinc_rub_porc_val'
            ),
        ]

    def __str__(self):
        estado = 'ACTIVO' if self.activo else 'INACTIVO'
        return f'{self.get_concepto_nomina_display()} - {self.rubro_presupuestal} - {estado}'

    # ========================================
    # MÉTODOS DE CLASE
    # ========================================

    @classmethod
    def conceptos_requeridos(cls) -> list:
        """
        Obtiene la lista de conceptos mínimos requeridos

        Returns:
            list: Lista de códigos de conceptos mínimos (7 conceptos)
        """
        return [
            ConceptoNominaEnum.SALARIO_BASICO,
            ConceptoNominaEnum.AUXILIO_TRANSPORTE,
            ConceptoNominaEnum.APORTE_SALUD,
            ConceptoNominaEnum.APORTE_PENSION,
            ConceptoNominaEnum.APORTE_ARL,
            ConceptoNominaEnum.APORTE_CCF,
            ConceptoNominaEnum.APORTE_ICBF,
        ]

    @classmethod
    def conceptos_servicios_personales(cls) -> list:
        """
        Obtiene conceptos de Servicios Personales

        Returns:
            list: Lista de conceptos de servicios personales
        """
        return [
            ConceptoNominaEnum.SALARIO_BASICO,
            ConceptoNominaEnum.JORNAL,
            ConceptoNominaEnum.HORAS_EXTRAS,
        ]

    @classmethod
    def conceptos_prestaciones_sociales(cls) -> list:
        """
        Obtiene conceptos de Prestaciones Sociales

        Returns:
            list: Lista de conceptos de prestaciones sociales
        """
        return [
            ConceptoNominaEnum.PRIMA_SERVICIOS,
            ConceptoNominaEnum.PRIMA_NAVIDAD,
            ConceptoNominaEnum.VACACIONES,
            ConceptoNominaEnum.CESANTIAS,
            ConceptoNominaEnum.INTERESES_CESANTIAS,
        ]

    @classmethod
    def conceptos_seguridad_social(cls) -> list:
        """
        Obtiene conceptos de Seguridad Social Patronal (PILA)

        Returns:
            list: Lista de conceptos de seguridad social
        """
        return [
            ConceptoNominaEnum.APORTE_SALUD,
            ConceptoNominaEnum.APORTE_PENSION,
            ConceptoNominaEnum.APORTE_ARL,
        ]

    @classmethod
    def conceptos_parafiscales(cls) -> list:
        """
        Obtiene conceptos de Parafiscales

        Returns:
            list: Lista de conceptos parafiscales
        """
        return [
            ConceptoNominaEnum.APORTE_CCF,
            ConceptoNominaEnum.APORTE_SENA,
            ConceptoNominaEnum.APORTE_ICBF,
            ConceptoNominaEnum.APORTE_ESAP,
            ConceptoNominaEnum.APORTE_MINEDU,
        ]

    # ========================================
    # MÉTODOS DE INSTANCIA
    # ========================================

    def validar_rubro_activo(self) -> None:
        """
        Valida que el rubro presupuestal esté activo

        Raises:
            ValueError: Si el rubro no está activo
        """
        if not self.rubro_presupuestal.activo:
            raise ValueError(
                f'El rubro presupuestal {self.rubro_presupuestal.codigo} '
                f'está inactivo. No se puede vincular conceptos a rubros inactivos.'
            )

    def obtener_saldo_rubro(self) -> float:
        """
        Obtiene el saldo disponible del rubro presupuestal

        Returns:
            float: Saldo disponible en el rubro
        """
        # El modelo RubroPresupuestal debería tener una propiedad saldo_disponible
        # Por ahora, retornamos un valor de ejemplo
        if hasattr(self.rubro_presupuestal, 'saldo_disponible'):
            return float(self.rubro_presupuestal.saldo_disponible)
        return 0.0

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar porcentaje de aplicación
        if self.porcentaje_aplicacion <= 0 or self.porcentaje_aplicacion > 100:
            raise models.ValidationError({
                'porcentaje_aplicacion': 'El porcentaje de aplicación debe estar entre 1% y 100%'
            })

        # Validar que el rubro exista y esté activo
        if self.rubro_presupuestal:
            self.validar_rubro_activo()
