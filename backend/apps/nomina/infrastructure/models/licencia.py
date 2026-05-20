"""
Modelo LicenciaEmpleado - Licencias con Impacto Presupuestal
Modelo para gestionar licencias de empleados con cálculo de impacto presupuestal
Implementa 8 tipos de licencias colombianas con normativa específica
"""
from decimal import ROUND_HALF_UP, Decimal

from apps.comun.models import Empresa, VigenciaFiscal
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

# Constante reutilizada en proporciones día/mes (CST: 30 días contables/mes).
DIAS_MES_NOMINA = Decimal('30')
CENTAVO = Decimal('0.01')


def _proporcion(dias, salario_mensual) -> Decimal:
    """Calcula (dias / 30) * salario_mensual usando Decimal y redondeo HALF_UP.

    Se usa Decimal en TODA la cadena para preservar precisión contable
    (NICSP/CGN). Float está prohibido en cálculos monetarios.
    """
    if dias is None or salario_mensual is None:
        return Decimal('0.00')
    dias_dec = Decimal(str(dias))
    salario_dec = Decimal(str(salario_mensual))
    return ((dias_dec / DIAS_MES_NOMINA) * salario_dec).quantize(CENTAVO, rounding=ROUND_HALF_UP)


class TipoLicencia(models.TextChoices):
    """
    Tipos de Licencias según Normativa Colombiana

    Tipos implementados:
    1. MATERNIDAD: 126 días (18 semanas), EPS 100%, requiere reembolso
    2. PATERNIDAD: 14 días (2 semanas), EPS 100%, requiere reembolso
    3. ENFERMEDAD_GENERAL: Variable, Día 1-2 empleador 100%, Día 3+ EPS 66.67%
    4. ACCIDENTE_TRABAJO: Variable, ARL 100%, requiere reembolso
    5. ENFERMEDAD_LABORAL: Variable, ARL 100%, requiere reembolso
    6. NO_REMUNERADA: Máximo 30 días consecutivos, sin pago, reduce CDP/RP
    7. LUTO: 5 días, empleador 100%, no afecta CDP
    8. CALAMIDAD: Variable, empleador 100%, no afecta CDP

    Referencia normativa:
    - Código Sustantivo del Trabajo (Ley 1010 de 1990)
    - Decreto Ley 1295 de 2008 (incapacidades)
    - Decreto 1562 de 2005 (licencias no remuneradas)
    - Decreto 2231 de 2022 (teletrabajo, luto, calamidad)
    """
    MATERNIDAD = 'maternidad', 'Licencia de Maternidad (126 días)'
    PATERNIDAD = 'paternidad', 'Licencia de Paternidad (14 días)'
    ENFERMEDAD_GENERAL = 'enfermedad_general', 'Incapacidad Enfermedad General'
    ACCIDENTE_TRABAJO = 'accidente_trabajo', 'Accidente de Trabajo'
    ENFERMEDAD_LABORAL = 'enfermedad_laboral', 'Infermedad Laboral (ARL)'
    NO_REMUNERADA = 'no_remunerada', 'Licencia No Remunerada'
    LUTO = 'luto', 'Licencia de Luto (5 días)'
    CALAMIDAD = 'calamidad', 'Licencia por Calamidad Doméstica'


class FuentePago(models.TextChoices):
    """
    Fuentes de Pago para Licencias Remuneradas

    - EMPLEADOR: La entidad paga el 100% (LUTA, CALAMIDAD)
    - EPS: La EPS paga (ENFERMEDAD_GENERAL)
    - ARL: La ARL paga (ACCIDENTE_TRABAJO, ENFERMEDAD_LABORAL)
    - MIXTO_EPS: Mixto (empleador + EPS) para ENFERMEDAD_GENERAL
    - MIXTO_ARL: Mixto (empleador + ARL) para ENFERMEDAD_LABORAL
    - SIN_PAGO: No aplica (licencias no remuneradas)
    """
    EMPLEADOR = 'empleador', 'Pagado por Empleador (100%)'
    EPS = 'eps', 'Pagado por EPS'
    ARL = 'arl', 'Pagado por ARL'
    MIXTO_EPS = 'mixto_eps', 'Mixto Empleador + EPS'
    MIXTO_ARL = 'mixto_arl', 'Mixto Empleador + ARL'
    SIN_PAGO = 'sin_pago', 'Sin Pago (No Remunerada)'


class EstadoLicencia(models.TextChoices):
    """
    Estados de una Licencia de Empleado
    """
    SOLICITADA = 'solicitada', 'Solicitada'
    APROBADA = 'aprobada', 'Aprobada'
    ACTIVA = 'activa', 'Activa (en curso)'
    FINALIZADA = 'finalizada', 'Finalizada'
    RECHAZADA = 'rechazada', 'Rechazada'


class LicenciaEmpleado(models.Model):
    """
    Licencia de Empleado - Licencias con Impacto Presupuestal

    Implementa gestión de licencias colombianas con impacto en presupuesto:
    - 8 tipos de licencias con normativa específica
    - Cálculo automático de impacto presupuestal
    - Control de fechas y días
    - Soporte para reembolsos (EPS/ARL)
    - Integración con nómina para ajustes automáticos

    Características:
    - Vinculado a empleado y empresa
    - Días totales calculados automáticamente
    - Porcentaje de pago por fuente (empleador, EPS, ARL)
    - Estado con ciclo de vida (solicitada → aprobada → activa → finalizada)
    - Soporte médico/archivo adjunto
    - Reembolso vinculado para licencias que requieren reembolso

    Flujo:
    1. Empleado solicita licencia → ESTADO = SOLICITADA
    2. Jefe inmediato aprueba → ESTADO = APROBADA
    3. Licencia inicia → ESTADO = ACTIVA (fecha_inicio)
    4. Licencia termina → ESTADO = FINALIZADA (fecha_fin)
    5. Si aplica, se crea DocumentoReembolso
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
         Empresa,
        on_delete=models.CASCADE,
        related_name='licencias_empleado',
        verbose_name='Empresa',
        help_text='Empresa propietaria de la licencia'
    )

    vigencia = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.CASCADE,
        related_name='licencias_empleado',
        verbose_name='Vigencia Fiscal',
        help_text='Vigencia fiscal asociada'
    )

    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='licencias',
        verbose_name='Empleado',
        help_text='Empleado que solicita la licencia'
    )

    # ========================================
    # IDENTIFICACIÓN DE LA LICENCIA
    # ========================================
    tipo_licencia = models.CharField(
        max_length=25,
        choices=TipoLicencia.choices,
        verbose_name='Tipo de Licencia',
        help_text='Tipo de licencia según normativa colombiana'
    )

    fecha_inicio = models.DateField(
        verbose_name='Fecha de Inicio',
        help_text='Fecha de inicio de la licencia'
    )

    fecha_fin = models.DateField(
        verbose_name='Fecha de Finalización',
        help_text='Fecha de finalización de la licencia'
    )

    dias_total = models.IntegerField(
        verbose_name='Días Totales',
        help_text='Número total de días de la licencia'
    )

    # ========================================
    # CONFIGURACIÓN DE PAGO
    # ========================================
    es_remunerada = models.BooleanField(
        default=True,
        verbose_name='Remunerada',
        help_text='True si la licencia es remunerada (salario pago)'
    )

    porcentaje_pago = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=100.00,
        verbose_name='Porcentaje de Pago',
        help_text=(
            'Porcentaje del salario que paga cada fuente. '
            'Ej: 100% (empleador) o 66.67% (EPS día 3+)'
        )
    )

    fuente_pago = models.CharField(
        max_length=15,
        choices=FuentePago.choices,
        verbose_name='Fuente de Pago',
        help_text='Fuente de pago de la licencia'
    )

    # ========================================
    # ESTADO DE LA LICENCIA
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoLicencia.choices,
        default=EstadoLicencia.SOLICITADA,
        verbose_name='Estado',
        help_text='Estado actual de la licencia'
    )

    # ========================================
    # REEMBOLSOS (para licencias que aplican)
    # ========================================
    requiere_reembolso = models.BooleanField(
        default=False,
        verbose_name='Requiere Reembolso',
        help_text='True si la licencia requiere reembolso a EPS/ARL'
    )

    documento_reembolso = models.ForeignKey(
        'nomina.DocumentoReembolso',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='licencias',
        verbose_name='Documento de Reembolso',
        help_text='Documento de reembolso vinculado (si aplica)'
    )

    reembolso_solicitado = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Reembolso Solicitado',
        help_text='Valor de reembolso solicitado'
    )

    reembolso_recibido = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Reembolso Recibido',
        help_text='Valor de reembolso recibido'
    )

    # ========================================
    # SOPORTE MÉDICO Y ARCHIVOS
    # ========================================
    soporte_medico = models.FileField(
        upload_to='licencias/soportes_medicos/%Y/%m/',
        null=True,
        blank=True,
        verbose_name='Soporte Médico',
        help_text='Archivo PDF con soporte médico (certificado, orden, etc.)'
    )

    soporte_eps_arl = models.FileField(
        upload_to='licencias/soportes_eps_arl/%Y/%m/',
        null=True,
        blank=True,
        verbose_name='Soporte EPS/ARL',
        help_text='Archivo PDF con soporte de EPS/ARL (pago, recibo, etc.)'
    )

    # ========================================
    # OBSERVACIONES
    # ========================================
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones',
        help_text='Observaciones generales sobre la licencia'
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
    solicitado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='licencias_solicitadas',
        verbose_name='Solicitado Por',
        help_text='Usuario que solicitó la licencia'
    )

    aprobado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='licencias_aprobadas',
        verbose_name='Aprobado Por',
        help_text='Usuario que aprobó la licencia'
    )

    fecha_solicitud = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Solicitud',
        help_text='Fecha en que se solicitó la licencia'
    )

    fecha_aprobacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Aprobación',
        help_text='Fecha en que se aprobó la licencia'
    )

    fecha_finalizacion = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de Finalización',
        help_text='Fecha en que se finalizó la licencia'
    )

    class Meta:
        verbose_name = 'Licencia de Empleado'
        verbose_name_plural = 'Licencias de Empleados'
        db_table = 'licencias_empleados'
        ordering = ['-fecha_inicio']

        # Constraints
        indexes = [
            models.Index(fields=['empresa', 'empleado'], name='licencia_emp_empleado_idx'),
            models.Index(fields=['empleado', 'fecha_inicio'], name='licencia_emp_fecha_idx'),
            models.Index(fields=['estado'], name='licencia_estado_idx'),
            models.Index(fields=['fecha_inicio', 'fecha_fin'], name='licencia_fechas_idx'),
        ]

        # Validaciones
        constraints = [
            models.CheckConstraint(
                check=Q(dias_total__gt=0),
                name='licencia_dias_pos'
            ),
            models.CheckConstraint(
                check=Q(porcentaje_pago__gt=0) & Q(porcentaje_pago__lte=100),
                name='licencia_porc_val'
            ),
        ]

    def __str__(self):
        estado_display = self.get_estado_display()
        return f'{self.get_tipo_licencia_display()} - {self.empleado} - {estado_display}'

    # ========================================
    # PROPIEDADES CALCULADAS
    # ========================================

    @property
    def dias_calculados(self) -> int:
        """
        Calcula los días de la licencia

        Returns:
            int: Días calculados entre fecha_inicio y fecha_fin
        """
        if not self.fecha_inicio or not self.fecha_fin:
            return 0

        delta = self.fecha_fin - self.fecha_inicio
        return delta.days + 1  # Incluir ambos extremos

    @property
    def esta_activa(self) -> bool:
        """Indica si la licencia está activa"""
        return self.estado == EstadoLicencia.ACTIVA

    @property
    def esta_aprobada(self) -> bool:
        """Indica si la licencia está aprobada"""
        return self.estado in [EstadoLicencia.APROBADA, EstadoLicencia.ACTIVA, EstadoLicencia.FINALIZADA]

    @property
    def puede_activarse(self) -> bool:
        """Indica si la licencia puede activarse"""
        return self.estado == EstadoLicencia.APROBADA and self.fecha_inicio <= datetime.now().date()

    # ========================================
    # MÉTODOS DE NEGOCIO
    # ========================================

    def calcular_impacto_presupuestal(self, salario_mensual) -> dict:
        """
        Calcula el impacto presupuestal de la licencia.

        Args:
            salario_mensual: Decimal | int | str. Se acepta cualquier tipo
                convertible a Decimal, pero internamente todo el cálculo
                se realiza en Decimal para preservar precisión contable.

        Returns:
            dict: Impacto detallado por fuente de pago

        Estructura:
        {
            'tipo': 'REDUCCION' | 'PARCIAL' | 'REEMBOLSABLE' | 'EMPLEADOR',
            'valor_descuento': Decimal,  # Para NO_REMUNERADA
            'valor_empleador': Decimal,  # Días que paga empleador
            'valor_eps': Decimal,  # Días que paga EPS
            'valor_arl': Decimal,  # Días que paga ARL
            'afecta_cdp': bool,
            'requiere_reembolso': bool,
        }
        """
        from apps.nomina.infrastructure.models.licencia import TipoLicencia

        cero = Decimal('0.00')

        if self.tipo_licencia == TipoLicencia.NO_REMUNERADA:
            # Licencia no remunerada: descuento total en CDP/RP
            return {
                'tipo': 'REDUCCION',
                'valor_descuento': _proporcion(self.dias_total, salario_mensual),
                'valor_empleador': cero,
                'valor_eps': cero,
                'valor_arl': cero,
                'afecta_cdp': True,
                'requiere_reembolso': False,
            }

        elif self.tipo_licencia == TipoLicencia.MATERNIDAD:
            # Maternidad: 126 días, 100% pagado por empleador
            return {
                'tipo': 'EMPLEADOR',
                'valor_descuento': cero,
                'valor_empleador': _proporcion(self.dias_total, salario_mensual),
                'valor_eps': cero,
                'valor_arl': cero,
                'afecta_cdp': True,
                'requiere_reembolso': True,  # EPS reembolsa a empleador
            }

        elif self.tipo_licencia == TipoLicencia.PATERNIDAD:
            # Paternidad: 14 días, 100% pagado por empleador
            return {
                'tipo': 'EMPLEADOR',
                'valor_descuento': cero,
                'valor_empleador': _proporcion(self.dias_total, salario_mensual),
                'valor_eps': cero,
                'valor_arl': cero,
                'afecta_cdp': True,
                'requiere_reembolso': True,  # EPS reembolsa a empleador
            }

        elif self.tipo_licencia in [TipoLicencia.LUTO, TipoLicencia.CALAMIDAD]:
            # LUTO y CALAMIDAD: 100% pagado por empleador, no afecta CDP/RP
            # (La entidad asume el costo como gasto general)
            return {
                'tipo': 'EMPLEADOR',
                'valor_descuento': cero,
                'valor_empleador': _proporcion(self.dias_total, salario_mensual),
                'valor_eps': cero,
                'valor_arl': cero,
                'afecta_cdp': False,  # No afecta CDP/RP
                'requiere_reembolso': False,
            }

        elif self.tipo_licencia == TipoLicencia.ENFERMEDAD_GENERAL:
            # Enfermedad general: Día 1-2 empleador 100%, Día 3+ EPS 66.67%
            dias_empleador = min(2, self.dias_total)
            dias_eps = max(0, self.dias_total - 2)
            return {
                'tipo': 'PARCIAL',
                'valor_descuento': cero,
                'valor_empleador': _proporcion(dias_empleador, salario_mensual),
                'valor_eps': _proporcion(dias_eps, salario_mensual),
                'valor_arl': cero,
                'afecta_cdp': True,
                'requiere_reembolso': False,  # No requiere reembolso a empleador
            }

        elif self.tipo_licencia in [TipoLicencia.ACCIDENTE_TRABAJO, TipoLicencia.ENFERMEDAD_LABORAL]:
            # Accidente trabajo y enfermedad laboral: 100% ARL
            return {
                'tipo': 'REEMBOLSABLE',
                'valor_descuento': cero,
                'valor_empleador': cero,
                'valor_eps': cero,
                'valor_arl': _proporcion(self.dias_total, salario_mensual),  # 100% ARL
                'afecta_cdp': True,
                'requiere_reembolso': True,  # ARL reembolsa a empleador
            }

        else:
            # Caso no esperado
            raise ValueError(f'Tipo de licencia no implementado: {self.tipo_licencia}')

    def activar(self) -> None:
        """
        Activa la licencia

        Raises:
            ValidationError: Si la licencia no está aprobada
        """
        if self.estado != EstadoLicencia.APROBADA:
            raise ValidationError({
                'estado': f'Solo se pueden activar licencias en estado {EstadoLicencia.APROBADA}. '
                          f'Estado actual: {self.get_estado_display()}'
            })

        self.estado = EstadoLicencia.ACTIVA
        self.save()

    def finalizar(self) -> None:
        """
        Finaliza la licencia

        Raises:
            ValidationError: Si la licencia no está activa
        """
        if self.estado != EstadoLicencia.ACTIVA:
            raise ValidationError({
                'estado': f'Solo se pueden finalizar licencias en estado {EstadoLicencia.ACTIVA}. '
                          f'Estado actual: {self.get_estado_display()}'
            })

        from datetime import datetime
        self.estado = EstadoLicencia.FINALIZADA
        self.fecha_finalizacion = datetime.now()
        self.save()

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar fechas
        if not self.fecha_inicio:
            raise ValidationError({'fecha_inicio': 'La fecha de inicio es obligatoria'})

        if not self.fecha_fin:
            raise ValidationError({'fecha_fin': 'La fecha de finalización es obligatoria'})

        if self.fecha_fin < self.fecha_inicio:
            raise ValidationError({
                'fecha_fin': 'La fecha de finalización debe ser posterior a la fecha de inicio'
            })

        # Validar días positivos
        if self.dias_total <= 0:
            raise ValidationError({'dias_total': 'Los días totales deben ser mayores que 0'})

        # Validar que los días calculados coinciden con días_totales
        dias_calc = self.dias_calculados
        if dias_calc != self.dias_total:
            raise ValidationError({
                'dias_total': (
                    f'Los días calculados ({dias_calc}) no coinciden con '
                    f'los días totales ({self.dias_total}). '
                    f'Vefique fechas inicio ({self.fecha_inicio}) y fin ({self.fecha_fin}).'
                )
            })

        # Validar porcentaje de pago
        if self.porcentaje_pago <= 0 or self.porcentaje_pago > 100:
            raise ValidationError({
                'porcentaje_pago': 'El porcentaje de pago debe estar entre 1% y 100%'
            })

        # Validar fuente de pago según tipo de licencia
        self._validar_fuente_pago()

        # Validar reembolso si requiere
        if self.requiere_reembolso and not self.reembolso_solicitado:
            raise ValidationError({
                'reembolso_solicitado': 'Si la licencia requiere reembolso, debe especificar el valor solicitado'
            })

    def _validar_fuente_pago(self) -> None:
        """
        Valida que la fuente de pago sea correcta para el tipo de licencia

        Raises:
            ValidationError: Si la fuente de pago no es válida
        """
        from apps.nomina.infrastructure.models.licencia import FuentePago, TipoLicencia

        if self.tipo_licencia == TipoLicencia.ENFERMEDAD_GENERAL:
            # Enfermedad general: EPS o MIXTO_EPS
            fuentes_validas = [FuentePago.EPS, FuentePago.MIXTO_EPS]
            if self.fuente_pago not in fuentes_validas:
                raise ValidationError({
                    'fuente_pago': f'Para {self.get_tipo_licencia_display()}, la fuente debe ser {fuentes_validas}'
                })

        elif self.tipo_licencia in [TipoLicencia.ACCIDENTE_TRABAJO, TipoLicencia.ENFERMEDAD_LABORAL]:
            # ARL: Fuente debe ser ARL o MIXTO_ARL
            fuentes_validas = [FuentePago.ARL, FuentePago.MIXTO_ARL]
            if self.fuente_pago not in fuentes_validas:
                raise ValidationError({
                    'fuente_pago': f'Para {self.get_tipo_licencia_display()}, la fuente debe ser {fuentes_validas}'
                })

        elif self.tipo_licencia in [TipoLicencia.MATERNIDAD, TipoLicencia.PATERNIDAD]:
            # Maternidad/Paternidad: Empleador
            if self.fuente_pago != FuentePago.EMPLEADOR:
                raise ValidationError({
                    'fuente_pago': f'Para {self.get_tipo_licencia_display()}, la fuente debe ser {FuentePago.EMPLEADOR}'
                })

        elif self.tipo_licencia == TipoLicencia.NO_REMUNERADA:
            # No remunerada: Sin pago
            if self.fuente_pago != FuentePago.SIN_PAGO:
                raise ValidationError({
                    'fuente_pago': f'Para {self.get_tipo_licencia_display()}, la fuente debe ser {FuentePago.SIN_PAGO}'
                })
