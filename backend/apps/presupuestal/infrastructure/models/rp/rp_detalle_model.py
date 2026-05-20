"""
Modelos de detalles de RP (Registro Presupuestal)

- RPDetalleCDP: Relación entre RP y CDPs (un RP puede tener múltiples CDPs)
- RPDetalleRubro: Distribución de valores entre rubros presupuestales dentro de un RP
- CronogramaPago: Cronograma de pagos del RP (cuotas de pago)
"""

from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.autenticacion.models import Usuario
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal, EstadoOP


class RPDetalleCDP(models.Model):
    """
    Detalle de CDP en un RP (relación multiCDP)

    Un RP puede tener múltiples CDPs. Este modelo registra cuánto de cada
    CDP se utiliza en el RP.

    Ejemplo:
    - RP contratista: $4,200,000
    - CDP1: $3,000,000
    - CDP2: $1,200,000
    - RPDetalleCDP1: RP->CDP1 ($3,000,000)
    - RPDetalleCDP2: RP->CDP2 ($1,200,000)
    """

    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)

    # === RELACIONES ===
    rp = models.ForeignKey(
        'RegistroPresupuestal',
        on_delete=models.CASCADE,
        related_name='cdps',
        verbose_name='Registro Presupuestal'
    )

    cdp = models.ForeignKey(
        CertificadoDisponibilidadPresupuestal,
        on_delete=models.PROTECT,
        related_name='rps_detalles',
        verbose_name='CDP'
    )

    cdp_detalle = models.ForeignKey(
        'presupuestal.CDPDetalle',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='rps_vinculados',
        verbose_name='Detalle del CDP',
        help_text='Detalle específico del CDP al que está vinculado este RP. '
                  'Principalmente para EICE donde cada RP se vincula a un detalle por centro.'
    )

    # === VALORES ===
    valor_comprometido = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor Comprometido',
        help_text='Cantidad del CDP utilizada en este RP'
    )

    valor_disponible_cdp = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Disponible del CDP',
        help_text='Saldo disponible en el CDP al momento de crear este detalle'
    )

    # === AUDITORÍA ===
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    created_by = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rp_detalles_cdp_creados',
        verbose_name='Creado Por'
    )

    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_rp_detalle_cdp'
        verbose_name = 'Detalle CDP en RP'
        verbose_name_plural = 'Detalles CDP en RP'
        unique_together = [['rp', 'cdp']]
        indexes = [
            models.Index(fields=['rp', 'cdp']),
            models.Index(fields=['cdp']),
        ]

    def __str__(self):
        return f"RP {self.rp.numero_rp} - CDP {self.cdp.numero_cdp} (${self.valor_comprometido})"

    def clean(self):
        """Validaciones"""
        super().clean()

        if self.valor_comprometido <= 0:
            raise ValidationError({
                'valor_comprometido': 'El valor debe ser mayor a cero'
            })

        # Validar que no exceda el saldo disponible del CDP
        if self.cdp and self.valor_comprometido > self.cdp.disponible:
            raise ValidationError({
                'valor_comprometido': f'El valor solicitado excede el disponible en el CDP. '
                                    f'Disponible: ${self.cdp.disponible}'
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class RPDetalleRubro(models.Model):
    """
    Distribución de valores del RP entre rubros presupuestales

    Un RP puede distribuir su valor entre múltiples rubros presupuestales.
    Este modelo registra la distribución.

    Ejemplo:
    - RP: $4,200,000
    - Rubro1: $2,500,000
    - Rubro2: $1,700,000
    """

    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)

    # === RELACIONES ===
    rp = models.ForeignKey(
        'RegistroPresupuestal',
        on_delete=models.CASCADE,
        related_name='detalles_rubro',
        verbose_name='Registro Presupuestal'
    )

    rubro_presupuestal = models.ForeignKey(
        'presupuestal.RubroPresupuestal',
        on_delete=models.PROTECT,
        related_name='rps_detalles',
        verbose_name='Rubro Presupuestal'
    )

    # === VALORES ===
    valor = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor Distribuido',
        help_text='Porción del RP asignada a este rubro'
    )

    porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name='Porcentaje',
        help_text='Porcentaje del RP asignado a este rubro'
    )

    # === AUDITORÍA ===
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    created_by = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rp_detalles_rubro_creados',
        verbose_name='Creado Por'
    )

    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_rp_detalle_rubro'
        verbose_name = 'Detalle Rubro en RP'
        verbose_name_plural = 'Detalles Rubro en RP'
        unique_together = [['rp', 'rubro_presupuestal']]
        indexes = [
            models.Index(fields=['rp']),
            models.Index(fields=['rubro_presupuestal']),
        ]

    def __str__(self):
        return f"RP {self.rp.numero_rp} - Rubro {self.rubro_presupuestal.codigo_completo}"

    @property
    def disponible_rubro(self) -> Decimal:
        """Saldo disponible en el rubro"""
        return self.rubro_presupuestal.disponible

    def clean(self):
        """Validaciones"""
        super().clean()

        if self.valor <= 0:
            raise ValidationError({
                'valor': 'El valor debe ser mayor a cero'
            })

        if self.porcentaje < 0 or self.porcentaje > 100:
            raise ValidationError({
                'porcentaje': 'El porcentaje debe estar entre 0 y 100'
            })

        # NOTA: No validamos disponibilidad del rubro aquí porque el RP hereda rubros
        # de los CDPs asociados, que ya comprometieron esos rubros. El RP solo registra
        # la distribución de rubros, no hace un nuevo compromiso presupuestal.
        # La validación de disponibilidad se hace al crear los CDPs, no al crear RPs.

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)


class EstadoCronograma(models.TextChoices):
    """Estados del cronograma de pagos"""
    PENDIENTE = 'PENDIENTE', 'Pendiente de Generar OP'
    OP_GENERADA = 'OP_GENERADA', 'OP Generada'
    PAGADA = 'PAGADA', 'Pagada'
    VENCIDA = 'VENCIDA', 'Vencida sin OP'
    ANULADA = 'ANULADA', 'Anulada'
    # Estados legacy (mantener compatibilidad)
    PLANIFICADO = 'PLANIFICADO', 'Planificado'
    PROGRAMADO = 'PROGRAMADO', 'Programado'
    PAGADO = 'PAGADO', 'Pagado'
    CANCELADO = 'CANCELADO', 'Cancelado'


class CronogramaPago(models.Model):
    """
    Cronograma de pagos del RP

    Define las cuotas de pago del contrato. Cada cuota genera una obligación
    presupuestal cuando se vence.

    Ejemplo:
    - RP: $4,200,000 a 12 meses
    - Cuota 1 (Enero): $350,000
    - Cuota 2 (Febrero): $350,000
    - ... etc
    """

    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)

    # === RELACIONES ===
    rp = models.ForeignKey(
        'RegistroPresupuestal',
        on_delete=models.CASCADE,
        related_name='cronograma_pagos',
        verbose_name='Registro Presupuestal'
    )

    # === INFORMACIÓN DE CUOTA ===
    numero_cuota = models.PositiveIntegerField(
        verbose_name='Número de Cuota'
    )

    valor_cuota = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor de la Cuota'
    )

    porcentaje_cuota = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name='Porcentaje de la Cuota',
        help_text='Porcentaje del RP que representa esta cuota'
    )

    descripcion = models.TextField(
        blank=True,
        null=True,
        verbose_name='Descripción',
        help_text='Descripción de la cuota (ej: Adelanto, Mensualidad 1, etc.)'
    )

    # === FECHAS ===
    fecha_pago_programada = models.DateField(
        verbose_name='Fecha de Pago Programada'
    )

    fecha_pago_real = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Pago Real'
    )

    # === ESTADO ===
    estado = models.CharField(
        max_length=20,
        choices=EstadoCronograma.choices,
        default=EstadoCronograma.PENDIENTE,
        verbose_name='Estado'
    )

    # === OBLIGACIÓN ASOCIADA ===
    obligacion = models.OneToOneField(
        'presupuestal.ObligacionPresupuestal',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cronograma_vinculado',
        verbose_name='Obligación Asociada',
        help_text='Obligación presupuestal generada para esta cuota'
    )
    
    # === METADATOS DE GESTIÓN ===
    fecha_generacion_op = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha Generación OP',
        help_text='Fecha y hora en que se generó la OP asociada'
    )
    
    # === SNAPSHOT DE CONFIGURACIÓN DE DÍAS LABORALES ===
    # Guarda la configuración de días laborales vigente al momento de crear el cronograma
    # Esto permite que cambios futuros en la configuración de la empresa no afecten
    # los cronogramas ya creados
    config_dias_laborales_snapshot = models.JSONField(
        null=True,
        blank=True,
        verbose_name='Snapshot Config Días Laborales',
        help_text='Configuración de días laborales vigente al crear este cronograma. '
                  'Incluye: dias_laborales, dia_inicio_rango_pago, dia_fin_rango_pago, etc.'
    )

    # === AUDITORÍA ===
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    created_by = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cronograma_pagos_creados',
        verbose_name='Creado Por'
    )

    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_cronograma_pago'
        verbose_name = 'Cronograma de Pago'
        verbose_name_plural = 'Cronogramas de Pago'
        ordering = ['numero_cuota']
        indexes = [
            models.Index(fields=['rp', 'numero_cuota']),
            models.Index(fields=['fecha_pago_programada']),
        ]
        unique_together = [['rp', 'numero_cuota']]

    def __str__(self):
        return f"Cuota {self.numero_cuota} - RP {self.rp.numero_rp} (${self.valor_cuota})"

    @property
    def esta_vencida(self) -> bool:
        """Verifica si la cuota está vencida"""
        if self.estado in [EstadoCronograma.PAGADO, EstadoCronograma.CANCELADO]:
            return False
        return timezone.now().date() > self.fecha_pago_programada

    @property
    def dias_hasta_pago(self) -> int:
        """Calcula días hasta el pago programado"""
        hoy = timezone.now().date()
        if hoy > self.fecha_pago_programada:
            return 0
        return (self.fecha_pago_programada - hoy).days

    @property
    def config_dias_laborales(self) -> dict:
        """
        Retorna la configuración de días laborales del snapshot o la actual de la empresa.
        Prioriza el snapshot para mantener consistencia histórica.
        """
        if self.config_dias_laborales_snapshot:
            return self.config_dias_laborales_snapshot.get('dias_laborales', {})
        
        # Fallback: usar configuración actual de la empresa
        if self.rp and self.rp.empresa:
            return self.rp.empresa.get_dias_laborales_config()
        
        # Default: Lunes a Viernes
        return {
            'lunes': True, 'martes': True, 'miercoles': True,
            'jueves': True, 'viernes': True, 'sabado': False, 'domingo': False
        }
    
    @property
    def rango_pago_config(self) -> tuple:
        """
        Retorna el rango de días de pago (dia_inicio, dia_fin) desde el snapshot.
        """
        if self.config_dias_laborales_snapshot:
            return (
                self.config_dias_laborales_snapshot.get('dia_inicio_rango_pago', 25),
                self.config_dias_laborales_snapshot.get('dia_fin_rango_pago', 30)
            )
        
        # Fallback: usar configuración actual de la empresa
        if self.rp and self.rp.empresa:
            return (
                getattr(self.rp.empresa, 'dia_inicio_rango_pago', 25),
                getattr(self.rp.empresa, 'dia_fin_rango_pago', 30)
            )
        
        return (25, 30)  # Default

    def guardar_snapshot_configuracion(self):
        """
        Guarda un snapshot de la configuración de días laborales actual de la empresa.
        Debe llamarse al crear el cronograma para preservar la configuración vigente.
        """
        from apps.comun.utils import crear_snapshot_configuracion
        
        if self.rp and self.rp.empresa:
            empresa = self.rp.empresa
            self.config_dias_laborales_snapshot = crear_snapshot_configuracion(
                config_dias_laborales=empresa.get_dias_laborales_config(),
                dia_inicio_rango=getattr(empresa, 'dia_inicio_rango_pago', 25),
                dia_fin_rango=getattr(empresa, 'dia_fin_rango_pago', 30),
                ajustar_pagos_primeros_dias=empresa.ajustar_pagos_primeros_dias,
                dia_limite_pago_mes=empresa.dia_limite_pago_mes
            )

    def generar_obligacion(self, usuario: Usuario) -> ObligacionPresupuestal:
        """
        Genera una Obligación Presupuestal a partir de esta cuota
        Esta obligación será de tipo 'Cuota de Cronograma'
        """
        if self.obligacion_id:
            raise ValidationError('Esta cuota ya tiene una obligación asociada')

        if self.estado in [EstadoCronograma.PAGADO, EstadoCronograma.CANCELADO]:
            raise ValidationError('No se puede generar obligación de una cuota ya pagada')

        # Generar número de OP (con lógica similar a la del ViewSet)
        vigencia = self.rp.vigencia_fiscal
        ultimo = ObligacionPresupuestal.objects.filter(
            empresa=self.rp.empresa, vigencia_fiscal=vigencia
        ).order_by('-id').first()
        
        if ultimo:
            numero = int(ultimo.numero_op.split('-')[-1]) + 1
        else:
            numero = 1
            
        numero_op = f"OP-{vigencia}-{numero:04d}"

        # Crear la obligación
        obligacion = ObligacionPresupuestal.objects.create(
            rp=self.rp,
            empresa=self.rp.empresa,
            vigencia_fiscal=vigencia,
            numero_op=numero_op,
            documento_tipo='ACTA_RECEPCION',  # Tipo por defecto para cuotas
            documento_numero=f'CUOTA-{self.numero_cuota}',
            documento_fecha=timezone.now().date(),
            objeto_obligacion=f"Cuota {self.numero_cuota} de RP {self.rp.numero_rp}: {self.descripcion or ''}",
            valor_total=self.valor_cuota,
            estado=EstadoOP.ELABORADA,
            created_by=usuario
        )
        
        # Vincular y guardar
        self.obligacion_id = obligacion.id
        self.save()
        
        return obligacion

    def marcar_pagada(self, fecha_pago: timezone.datetime.date = None) -> None:
        """Marca la cuota como pagada"""
        if self.estado == EstadoCronograma.PAGADO:
            raise ValidationError('Esta cuota ya está pagada')

        self.estado = EstadoCronograma.PAGADO
        self.fecha_pago_real = fecha_pago or timezone.now().date()
        self.save()

    def clean(self):
        """Validaciones"""
        super().clean()

        if self.valor_cuota <= 0:
            raise ValidationError({
                'valor_cuota': 'El valor de la cuota debe ser mayor a cero'
            })

        if self.porcentaje_cuota < 0 or self.porcentaje_cuota > 100:
            raise ValidationError({
                'porcentaje_cuota': 'El porcentaje debe estar entre 0 y 100'
            })

        if self.numero_cuota <= 0:
            raise ValidationError({
                'numero_cuota': 'El número de cuota debe ser mayor a cero'
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
