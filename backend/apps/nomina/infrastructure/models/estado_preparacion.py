"""
Modelo EstadoPreparacionNomina - Control de Pasos Previos de Nómina
Modelo de banderas de control para garantizar que se cumplan los pasos obligatorios
antes de procesar la nómina (CDPs anuales y aprobación mensual)
"""
from apps.comun.models import Empresa, VigenciaFiscal
from django.db import models


class PasoPreparacion(models.TextChoices):
    """
    Pasos de preparación obligatorios antes de procesar nómina
    """
    PASO_1_BENEFICIARIOS = 'paso_1_beneficiarios', 'Paso 1: Beneficiarios Creados'
    PASO_2_PARAMETROS = 'paso_2_parametros', 'Paso 2: Parámetros Generales'
    PASO_3_RUBROS = 'paso_3_rubros', 'Paso 3: Rubros Vinculados'


class EstadoPreparacionNomina(models.Model):
    """
    Estado de Preparación de Nómina - Banderas de Control

    Implementa control de 3 pasos obligatorios antes de procesar nómina:
    1. PASO 1: Crear al menos 1 empleado con datos completos
    2. PASO 2: Configurar parámetros generales (SMLMV, auxilio transporte, etc.)
    3. PASO 3: Vincular rubros presupuestales a conceptos de nómina

    Características:
    - Un registro por empresa-vigencia-año
    - Banderas booleanas para cada paso
    - Fechas y usuarios que completaron cada paso
    - Cálculo automático de porcentaje completado
    - Validaciones para generar CDPs y aprobar nómina

    Flujo:
    1. Usuario inicia vigencia → EstadoPreparacion creado con todos los pasos en False
    2. Usuario completa Paso 1 → paso_1_beneficiarios_creados = True
    3. Usuario completa Paso 2 → paso_2_parametros_generales = True
    4. Usuario completa Paso 3 → paso_3_rubros_vinculados = True
    5. Usuario genera CDPs anuales → cdps_anuales_creados = True
    6. Usuario puede aprobar nómina mensual → si todos los pasos están completos
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='estados_preparacion_nomina',
        verbose_name='Empresa',
        help_text='Empresa propietaria del estado de preparación'
    )

    vigencia = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.CASCADE,
        related_name='estados_preparacion_nomina',
        verbose_name='Vigencia Fiscal',
        help_text='Vigencia fiscal asociada'
    )

    # ========================================
    # IDENTIFICACIÓN
    # ========================================
    anio = models.IntegerField(
        verbose_name='Año',
        help_text='Año fiscal de preparación'
    )

    # ========================================
    # BANDERAS DE PASOS OBLIGATORIOS
    # ========================================
    paso_1_beneficiarios_creados = models.BooleanField(
        default=False,
        verbose_name='Paso 1: Beneficiarios Creados',
        help_text=(
            'True si existe al menos 1 empleado activo con datos completos. '
            'Requiere: nombre, documento, cargo, salario, centro de costos, etc.'
        )
    )

    paso_2_parametros_generales = models.BooleanField(
        default=False,
        verbose_name='Paso 2: Parámetros Generales',
        help_text=(
            'True si están configurados los parámetros generales de nómina. '
            'Requiere: salario mínimo, auxilio transporte, subsidio alimentación, '
            'auxilio conectividad.'
        )
    )

    paso_3_rubros_vinculados = models.BooleanField(
        default=False,
        verbose_name='Paso 3: Rubros Vinculados',
        help_text=(
            'True si los conceptos de nómina están vinculados a rubros presupuestales. '
            'Requiere: al menos 7 conceptos vinculados (salario, salud, pensión, etc.) '
            'con saldo suficiente en el rubro.'
        )
    )

    # ========================================
    # BANDERAS DE ESTADO DE GENERACIÓN
    # ========================================
    cdps_anuales_creados = models.BooleanField(
        default=False,
        verbose_name='CDPs Anuales Creados',
        help_text='True si se han generado los CDPs anuales (salarios + aportes)'
    )

    # ========================================
    # CONTROL DE FECHAS Y USUARIOS POR PASO
    # ========================================
    paso_1_completado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pasos_1_completados',
        verbose_name='Paso 1 Completado Por',
        help_text='Usuario que completó el paso 1'
    )

    paso_1_fecha_completado = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha Paso 1 Completado',
        help_text='Fecha en que se completó el paso 1'
    )

    paso_2_completado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pasos_2_completados',
        verbose_name='Paso 2 Completado Por',
        help_text='Usuario que completó el paso 2'
    )

    paso_2_fecha_completado = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha Paso 2 Completado',
        help_text='Fecha en que se completó el paso 2'
    )

    paso_3_completado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pasos_3_completados',
        verbose_name='Paso 3 Completado Por',
        help_text='Usuario que completó el paso 3'
    )

    paso_3_fecha_completado = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha Paso 3 Completado',
        help_text='Fecha en que se completó el paso 3'
    )

    cdps_completado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cdps_completados',
        verbose_name='CDPs Completado Por',
        help_text='Usuario que generó los CDPs anuales'
    )

    cdps_fecha_completado = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha CDPs Completado',
        help_text='Fecha en que se generaron los CDPs anuales'
    )

    # ========================================
    # OBSERVACIONES
    # ========================================
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones',
        help_text='Observaciones generales sobre el estado de preparación'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de Actualización'
    )

    class Meta:
        verbose_name = 'Estado de Preparación de Nómina'
        verbose_name_plural = 'Estados de Preparación de Nómina'
        db_table = 'estados_preparacion_nomina'
        ordering = ['-anio']

        # Constraints
        unique_together = [('empresa', 'vigencia', 'anio')]

        # Índices
        indexes = [
            models.Index(fields=['empresa', 'vigencia', 'anio'], name='est_prep_emp_vig_idx'),
            models.Index(fields=['anio'], name='est_prep_anio_idx'),
        ]

    def __str__(self):
        porcentaje = self.porcentaje_completado
        return f'Estado Preparación {self.anio} - {porcentaje:.0f}% - {self.empresa.nombre}'

    # ========================================
    # PROPIEDADES CALCULADAS
    # ========================================

    @property
    def esta_preparada(self) -> bool:
        """
        Indica si la nómina está completamente preparada

        Returns:
            bool: True si los 3 pasos están completos
        """
        return (
            self.paso_1_beneficiarios_creados and
            self.paso_2_parametros_generales and
            self.paso_3_rubros_vinculados
        )

    @property
    def porcentaje_completado(self) -> float:
        """
        Calcula el porcentaje de preparación completado

        Returns:
            float: Porcentaje completado (0-100)
        """
        pasos_completados = 0
        if self.paso_1_beneficiarios_creados:
            pasos_completados += 1
        if self.paso_2_parametros_generales:
            pasos_completados += 1
        if self.paso_3_rubros_vinculados:
            pasos_completados += 1

        return (pasos_completados / 3) * 100

    @property
    def siguiente_paso(self) -> str:
        """
        Identifica el siguiente paso a completar

        Returns:
            str: Nombre del siguiente paso o 'PREPARADA' si está completa
        """
        if not self.paso_1_beneficiarios_creados:
            return 'PASO_1_BENEFICIARIOS'
        if not self.paso_2_parametros_generales:
            return 'PASO_2_PARAMETROS'
        if not self.paso_3_rubros_vinculados:
            return 'PASO_3_RUBROS'
        return 'PREPARADA'

    @property
    def puede_generar_cdps(self) -> bool:
        """
        Indica si se pueden generar los CDPs anuales

        Returns:
            bool: True si los 3 pasos están completos y aún no se han generado CDPs
        """
        return self.esta_preparada and not self.cdps_anuales_creados

    @property
    def puede_aprobar_nomina(self) -> bool:
        """
        Indica si se puede aprobar nómina mensual

        Returns:
            bool: True si los 3 pasos están completos y CDPs anuales existen
        """
        return self.esta_preparada and self.cdps_anuales_creados

    # ========================================
    # MÉTODOS DE NEGOCIO
    # ========================================

    def completar_paso(self, paso: str, usuario) -> None:
        """
        Marca un paso como completado

        Args:
            paso: Código del paso (PASO_1_BENEFICIARIOS, PASO_2_PARAMETROS, PASO_3_RUBROS)
            usuario: Usuario que completa el paso

        Raises:
            ValueError: Si el paso no es válido
        """
        from apps.comun.utils.timezone_utils import get_colombia_datetime_now

        pasos_validos = [
            PasoPreparacion.PASO_1_BENEFICIARIOS,
            PasoPreparacion.PASO_2_PARAMETROS,
            PasoPreparacion.PASO_3_RUBROS
        ]

        if paso not in pasos_validos:
            raise ValueError(f'Paso inválido: {paso}. Debe ser uno de {pasos_validos}')

        if paso == PasoPreparacion.PASO_1_BENEFICIARIOS:
            self.paso_1_beneficiarios_creados = True
            self.paso_1_completado_por = usuario
            self.paso_1_fecha_completado = get_colombia_datetime_now()

        elif paso == PasoPreparacion.PASO_2_PARAMETROS:
            self.paso_2_parametros_generales = True
            self.paso_2_completado_por = usuario
            self.paso_2_fecha_completado = get_colombia_datetime_now()

        elif paso == PasoPreparacion.PASO_3_RUBROS:
            self.paso_3_rubros_vinculados = True
            self.paso_3_completado_por = usuario
            self.paso_3_fecha_completado = get_colombia_datetime_now()

        self.save()

    def marcar_cdps_creados(self, usuario) -> None:
        """
        Marca los CDPs anuales como creados

        Args:
            usuario: Usuario que generó los CDPs

        Raises:
            ValueError: Si la nómina no está preparada
        """
        if not self.esta_preparada:
            raise ValueError(
                'No se pueden marcar CDPs como creados. '
                'La nómina no está completamente preparada.'
            )

        from apps.comun.utils.timezone_utils import get_colombia_datetime_now
        self.cdps_anuales_creados = True
        self.cdps_completado_por = usuario
        self.cdps_fecha_completado = get_colombia_datetime_now()
        self.save()

    def reiniciar(self, usuario, motivo: str = '') -> None:
        """
        Reinicia el estado de preparación (todos los pasos a False)

        Args:
            usuario: Usuario que reinicia el estado
            motivo: Motivo del reinicio
        """
        from apps.comun.utils.timezone_utils import get_colombia_datetime_now

        self.paso_1_beneficiarios_creados = False
        self.paso_2_parametros_generales = False
        self.paso_3_rubros_vinculados = False
        self.cdps_anuales_creados = False

        # No limpiamos fechas y usuarios de pasos anteriores (historia)
        # Solo actualizamos observaciones

        nuevo_observaciones = f'REINICIADO ({get_colombia_datetime_now().strftime("%Y-%m-%d %H:%M")}): {motivo}\n{self.observaciones or ""}'
        self.observaciones = nuevo_observaciones
        self.save()

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar año positivo
        if self.anio < 2025:
            raise models.ValidationError({
                'anio': 'El año debe ser 2025 o superior'
            })
