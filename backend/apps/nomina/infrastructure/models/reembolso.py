"""
Modelos de Reembolso - Seguimiento Administrativo de Reembolsos EPS/ARL
Modelos para gestionar reembolsos de EPS/ARL a empleador por licencias
"""
from apps.comun.models import Empresa, VigenciaFiscal
from django.db import models
from django.db.models import Q, Sum


class TipoReembolso(models.TextChoices):
    """
    Tipos de Reembolso

    - EPS: Reembolso de EPS (maternidad, paternidad, enfermedad general)
    - ARL: Reembolso de ARL (accidente trabajo, enfermedad laboral)
    """
    EPS = 'eps', 'Reembolso de EPS'
    ARL = 'arl', 'Reembolso de ARL'


class EstadoDocumentoReembolso(models.TextChoices):
    """
    Estados de un Documento de Reembolso
    """
    PENDIENTE = 'pendiente', 'Pendiente de Envío'
    ENVIADO = 'enviado', 'Enviado a EPS/ARL'
    PARCIAL = 'parcial', 'Parcialmente Recibido'
    COMPLETADO = 'completado', 'Completado (Todo Recibido)'
    RECHAZADO = 'rechazado', 'Rechazado'


class DocumentoReembolso(models.Model):
    """
    Documento de Reembolso - Seguimiento Administrativo

    Documento que agrupa múltiples reembolsos de licencias (EPS/ARL)
    para seguimiento y control administrativo.

    Características:
    - Un documento por empresa-mes-año
    - Agrupa múltiples licencias
    - Estados de seguimiento
    - Valores totales solicitados y recibidos
    - Control de fechas y radicaciones
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='documentos_reembolso',
        verbose_name='Empresa',
        help_text='Empresa propietaria del documento'
    )

    vigencia = models.ForeignKey(
        VigenciaFiscal,
        on_delete=models.CASCADE,
        related_name='documentos_reembolso',
        verbose_name='Vigencia Fiscal',
        help_text='Vigencia fiscal asociada'
    )

    # ========================================
    # IDENTIFICACIÓN
    # ========================================
    anio = models.IntegerField(
        verbose_name='Año',
        help_text='Año fiscal del reembolso'
    )

    mes = models.IntegerField(
        verbose_name='Mes',
        help_text='Mes del reembolso (1-12)'
    )

    tipo_reembolso = models.CharField(
        max_length=10,
        choices=TipoReembolso.choices,
        verbose_name='Tipo de Reembolso',
        help_text='Tipo de reembolso (EPS o ARL)'
    )

    codigo_documento = models.CharField(
        max_length=50,
        db_index=True,
        unique=True,
        verbose_name='Código del Documento',
        help_text='Código único del documento (ej: REEM-2025-01-EPS-001)'
    )

    # ========================================
    # VALORES DEL DOCUMENTO
    # ========================================
    valor_total_solicitado = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Total Solicitado',
        help_text='Suma de todos los reembolsos solicitados'
    )

    valor_total_recibido = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        verbose_name='Valor Total Recibido',
        help_text='Suma de todos los reembolsos recibidos'
    )

    # ========================================
    # ESTADO Y CONTROL
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoDocumentoReembolso.choices,
        default=EstadoDocumentoReembolso.PENDIENTE,
        verbose_name='Estado',
        help_text='Estado actual del documento de reembolso'
    )

    # ========================================
    # FECHAS Y RADICACIONES
    # ========================================
    fecha_solicitud = models.DateField(
        verbose_name='Fecha de Solicitud',
        help_text='Fecha en que se crea el documento de reembolso'
    )

    fecha_envio = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Envío',
        help_text='Fecha en que se envía a EPS/ARL'
    )

    fecha_respuesta = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Respuesta',
        help_text='Fecha en que se recibe respuesta de EPS/ARL'
    )

    numero_radicado = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        verbose_name='Número Radicado',
        help_text='Número de radicado en EPS/ARL'
    )

    # ========================================
    # ENTIDAD DESTINO
    # ========================================
    entidad_destino = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name='Entidad Destino',
        help_text='Nombre de la entidad EPS/ARL a la que se envía'
    )

    # ========================================
    # OBSERVACIONES
    # ========================================
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones',
        help_text='Observaciones generales sobre el documento de reembolso'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    creado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documentos_reembolso_creados',
        verbose_name='Creado Por',
        help_text='Usuario que creó el documento'
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )

    class Meta:
        verbose_name = 'Documento de Reembolso'
        verbose_name_plural = 'Documentos de Reembolso'
        db_table = 'documentos_reembolso'
        ordering = ['-fecha_solicitud']

        # Constraints
        unique_together = [('empresa', 'vigencia', 'anio', 'mes', 'tipo_reembolso')]

        # Índices
        indexes = [
            models.Index(fields=['empresa', 'vigencia', 'anio', 'mes'], name='doc_reemb_emp_vig_idx'),
            models.Index(fields=['estado'], name='doc_reemb_estado_idx'),
            models.Index(fields=['fecha_solicitud'], name='doc_reemb_fecha_sol_idx'),
            models.Index(fields=['codigo_documento'], name='doc_reemb_cod_idx'),
        ]

        # Validaciones
        constraints = [
            models.CheckConstraint(
                check=Q(mes__gte=1) & Q(mes__lte=12),
                name='doc_reemb_mes_val'
            ),
            models.CheckConstraint(
                check=Q(valor_total_solicitado__gte=0) & Q(valor_total_recibido__gte=0),
                name='doc_reemb_val_no_neg'
            ),
        ]

    def __str__(self):
        estado_display = self.get_estado_display()
        return f'Reembolso {self.codigo_documento} - {self.anio}-{self.mes:02d} - {estado_display}'

    # ========================================
    # PROPIEDADES CALCULADAS
    # ========================================

    @property
    def num_licencias(self) -> int:
        """
        Cantidad de licencias en el documento

        Returns:
            int: Número de licencias
        """
        return self.detalles_reembolso.count()

    @property
    def valor_pendiente(self) -> float:
        """
        Valor pendiente de reembolso

        Returns:
            float: Valor solicitado - valor recibido
        """
        return float(self.valor_total_solicitado) - float(self.valor_total_recibido)

    @property
    def porcentaje_recibido(self) -> float:
        """
        Porcentaje del valor recibido

        Returns:
            float: Porcentaje recibido (0-100)
        """
        if self.valor_total_solicitado == 0:
            return 0.0
        return (self.valor_total_recibido / self.valor_total_solicitado) * 100

    # ========================================
    # MÉTODOS DE NEGOCIO
    # ========================================

    def agregar_licencia(self, licencia) -> None:
        """
        Agrega una licencia al documento de reembolso

        Args:
            licencia: LicenciaEmpleado a agregar
        """
        DetalleReembolso.objects.create(
            documento_reembolso=self,
            licencia=licencia,
            dias_reclamados=licencia.dias_total,
            valor_reclamado=licencia.reembolso_solicitado or 0,
            estado=EstadoDetalleReembolso.PENDIENTE
        )

        # Actualizar totales del documento
        self._actualizar_totales()

    def registrar_respuesta(self, valor_recibido, observaciones='', usuario=None) -> None:
        """
        Registra respuesta de EPS/ARL

        Args:
            valor_recibido: Valor recibido
            observaciones: Observaciones de la respuesta
            usuario: Usuario que registra la respuesta
        """
        self.valor_total_recibido = valor_recibido
        self.estado = EstadoDocumentoReembolso.COMPLETADO
        self.fecha_respuesta = datetime.now().date()

        if observaciones:
            self.observaciones = f'{self.observaciones or ""}\nRESPUESTA: {observaciones}'

        if usuario:
            # Marcar todos los detalles como GLOSADOS
            self.detalles_reembolso.update(estado=EstadoDetalleReembolso.GLOSADO)

        self.save()

    def _actualizar_totales(self) -> None:
        """
        Actualiza los totales del documento basado en detalles
        """
        from apps.nomina.infrastructure.models.reembolso import DetalleReembolso

        # Sumar valores de los detalles
        valores_detalles = DetalleReembolso.objects.filter(
            documento_reembolso=self
        ).aggregate(
            total_solicitado=Sum('valor_reclamado'),
            total_aprobado=Sum('valor_aprobado')
        )

        self.valor_total_solicitado = valores_detalles['total_solicitado'] or 0

        # Valor recibido: sumar solo los APROBADOS
        valor_recibido = DetalleReembolso.objects.filter(
            documento_reembolso=self,
            estado=EstadoDetalleReembolso.APROBADO
        ).aggregate(total=Sum('valor_aprobado'))['total'] or 0

        self.valor_total_recibido = valor_recibido

        # Actualizar estado según si hay todos los detalles completados
        todos_terminados = self.detalles_reembolso.exclude(
            estado=EstadoDetalleReembolso.GLOSADO
        ).count() == 0

        if todos_terminados and self.valor_total_recibido >= self.valor_total_solicitado:
            self.estado = EstadoDocumentoReembolso.COMPLETADO

        self.save()


class EstadoDetalleReembolso(models.TextChoices):
    """
    Estados de un Detalle de Reembolso
    """
    PENDIENTE = 'pendiente', 'Pendiente'
    APROBADO = 'aprobado', 'Aprobado (Total o Parcial)'
    RECHAZADO = 'rechazado', 'Rechazado'
    GLOSADO = 'glosado', 'Glosado (Aplicado al documento global)'


class DetalleReembolso(models.Model):
    """
    Detalle de Reembolso - Reembolso Individual por Licencia

    Reembolso individual de una licencia específica:
    - Vinculado a licencia y documento de reembolso
    - Seguimiento individual de estados
    - Valores solicitados y recibidos
    """

    id = models.AutoField(primary_key=True)

    # ========================================
    # RELACIONES
    # ========================================
    documento_reembolso = models.ForeignKey(
        DocumentoReembolso,
        on_delete=models.CASCADE,
        related_name='detalles_reembolso',
        verbose_name='Documento de Reembolso',
        help_text='Documento de reembolso al que pertenece'
    )

    licencia = models.ForeignKey(
        'nomina.LicenciaEmpleado',
        on_delete=models.CASCADE,
        related_name='detalles_reembolso',
        verbose_name='Licencia',
        help_text='Licencia asociada al reembolso'
    )

    empleado = models.ForeignKey(
        'nomina.Empleado',
        on_delete=models.CASCADE,
        related_name='detalles_reembolso',
        verbose_name='Empleado',
        help_text='Empleado de la licencia'
    )

    # ========================================
    # VALORES DEL REEMBOLSO
    # ========================================
    dias_reclamados = models.IntegerField(
        verbose_name='Días Reclamados',
        help_text='Días reclamados a EPS/ARL'
    )

    valor_reclamado = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        verbose_name='Valor Reclamado',
        help_text='Valor reclamado a EPS/ARL'
    )

    valor_aprobado = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=0,
        blank=True,
        null=True,
        verbose_name='Valor Aprobado',
        help_text='Valor aprobado por EPS/ARL'
    )

    # ========================================
    # ESTADO Y CONTROL
    # ========================================
    estado = models.CharField(
        max_length=15,
        choices=EstadoDetalleReembolso.choices,
        default=EstadoDetalleReembolso.PENDIENTE,
        verbose_name='Estado',
        help_text='Estado actual del detalle de reembolso'
    )

    # ========================================
    # OBSERVACIONES
    # ========================================
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones',
        help_text='Observaciones específicas del reembolso'
    )

    # ========================================
    # AUDITORÍA
    # ========================================
    fecha_respuesta = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Respuesta',
        help_text='Fecha de respuesta de EPS/ARL'
    )

    fecha_actualizacion = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de Actualización',
        help_text='Fecha de última actualización'
    )

    class Meta:
        verbose_name = 'Detalle de Reembolso'
        verbose_name_plural = 'Detalles de Reembolso'
        db_table = 'detalles_reembolso'
        ordering = ['licencia']

        # Índices
        indexes = [
            models.Index(fields=['documento_reembolso'], name='det_reemb_doc_idx'),
            models.Index(fields=['licencia'], name='det_reemb_licencia_idx'),
            models.Index(fields=['estado'], name='det_reemb_estado_idx'),
        ]

        # Validaciones
        constraints = [
            models.CheckConstraint(
                check=Q(dias_reclamados__gt=0),
                name='det_reemb_dias_pos'
            ),
            models.CheckConstraint(
                check=Q(valor_reclamado__gte=0) & Q(valor_aprobado__gte=0),
                name='det_reemb_val_no_neg'
            ),
        ]

    def __str__(self):
        estado_display = self.get_estado_display()
        return f'Reembolso {self.licencia.empleado} - {estado_display}'

    # ========================================
    # MÉTODOS DE INSTANCIA
    # ========================================

    def registrar_aprobacion(self, valor_aprobado, observaciones='') -> None:
        """
        Registra aprobación de EPS/ARL

        Args:
            valor_aprobado: Valor aprobado
            observaciones: Observaciones de la aprobación
        """
        from datetime import date
        self.valor_aprobado = valor_aprobado
        self.estado = EstadoDetalleReembolso.APROBADO
        self.fecha_respuesta = date.today()

        if observaciones:
            self.observaciones = observaciones

        self.save()

    def registrar_rechazo(self, observaciones) -> None:
        """
        Registra rechazo de EPS/ARL

        Args:
            observaciones: Motivo del rechazo
        """
        from datetime import date
        self.estado = EstadoDetalleReembolso.RECHAZADO
        self.fecha_respuesta = date.today()
        self.observaciones = f'RECHAZADO: {observaciones}'

        self.save()

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar días positivos
        if self.dias_reclamados <= 0:
            raise models.ValidationError({'dias_reclamados': 'Los días reclamados deben ser mayores que 0'})

        # Validar valor reclamado positivo
        if self.valor_reclamado <= 0:
            raise models.ValidationError({'valor_reclamado': 'El valor reclamado debe ser mayor que 0'})

        # Validar valor aprobado (si existe)
        if self.valor_aprobado is not None and self.valor_aprobado < 0:
            raise models.ValidationError({'valor_aprobado': 'El valor aprobado debe ser mayor o igual a 0'})

        # Validar que valor aprobado no exceda valor reclamado
        if self.valor_aprobado is not None and self.valor_aprobado > self.valor_reclamado:
            raise models.ValidationError({
                'valor_aprobado': 'El valor aprobado no puede exceder el valor reclamado'
            })
