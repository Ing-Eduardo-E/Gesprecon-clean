from decimal import Decimal, ROUND_HALF_UP
from django.db import models
from django.core.exceptions import ValidationError, PermissionDenied
from django.utils import timezone
from apps.comun.models import Empresa
from .suscriptor import Suscriptor
from .concepto import ConceptoFacturacion


class EstadoFactura(models.TextChoices):
    PRELIQUIDADA = 'PRELIQUIDADA', 'Preliquidación'
    LIQUIDADA = 'LIQUIDADA', 'Liquidación Definitiva'
    PAGADA = 'PAGADA', 'Pagada'
    ANULADA = 'ANULADA', 'Anulada'


class Factura(models.Model):
    """
    Encabezado de la factura comercial de servicios públicos.

    Soporta ciclo completo: Preliquidación → Liquidación → Pago → Anulación
    Cumple normativa CRA y requisitos de auditoría AEGR.
    """
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='facturas_comerciales'
    )
    suscriptor = models.ForeignKey(
        Suscriptor,
        on_delete=models.CASCADE,
        related_name='facturas'
    )

    # Identificación
    numero_factura = models.CharField(
        max_length=50,
        unique=True,
        help_text="Número único de factura"
    )

    # Periodo
    periodo_facturacion = models.CharField(
        max_length=7,
        help_text="YYYY-MM (mantener por compatibilidad)"
    )
    periodo_facturacion_obj = models.ForeignKey(
        'PeriodoFacturacion',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='facturas',
        help_text="Referencia al periodo de facturación"
    )

    # Fechas
    fecha_emision = models.DateField()
    fecha_vencimiento = models.DateField()

    # Montos
    total_facturado = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )
    saldo_pendiente = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    # Arrastre de saldos (FASE 1: Mora e Intereses)
    saldo_anterior = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Saldo pendiente de facturas anteriores (capital)"
    )
    intereses_mora = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        help_text="Intereses calculados por mora de facturas anteriores"
    )

    # Campos calculados de mora (para optimización y reportes)
    dias_mora = models.IntegerField(
        default=0,
        editable=False,
        help_text="Días de mora calculados (cache)"
    )
    intereses_calculados = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        editable=False,
        help_text="Intereses acumulados sobre esta factura (cache)"
    )

    # Estado y tipo
    estado = models.CharField(
        max_length=20,
        choices=EstadoFactura.choices,
        default=EstadoFactura.PRELIQUIDADA,
        help_text="Estado actual de la factura"
    )
    tipo_facturacion = models.CharField(
        max_length=30,
        default='NORMAL',
        help_text="NORMAL, AJUSTE, CORRECCION"
    )

    # Compatibilidad (mantener campo)
    pagada = models.BooleanField(
        default=False,
        help_text="Deprecated: usar estado == PAGADA"
    )

    # Relación preliquidación ↔ definitiva
    factura_preliquidacion = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='factura_definitiva',
        help_text="Preliquidación de origen (si aplica)"
    )

    # Snapshot de tarifas (JSON)
    tarifa_snapshot = models.JSONField(
        default=dict,
        blank=True,
        help_text="Parámetros y tarifas usadas en el cálculo"
    )

    # Auditoría estándar
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)
    created_by = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='facturas_creadas'
    )
    updated_by = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='facturas_actualizadas'
    )

    # Transiciones de estado - Liquidación
    fecha_liquidacion = models.DateField(null=True, blank=True)
    liquidado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='facturas_liquidadas'
    )

    # Transiciones de estado - Anulación
    fecha_anulacion = models.DateField(null=True, blank=True)
    anulado_por = models.ForeignKey(
        'autenticacion.Usuario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='facturas_anuladas'
    )
    motivo_anulacion = models.TextField(blank=True, null=True)

    # Notas de ajuste
    notas_ajuste = models.TextField(
        blank=True,
        null=True,
        help_text="Modificaciones hechas en preliquidación"
    )

    class Meta:
        db_table = 'comercial_factura'
        verbose_name = 'Factura'
        verbose_name_plural = 'Facturas'
        indexes = [
            models.Index(fields=['empresa', 'periodo_facturacion']),
            models.Index(fields=['suscriptor', 'estado']),
            models.Index(fields=['estado', 'fecha_emision']),
            models.Index(fields=['numero_factura']),
            # Índice para consultas de cartera vencida (FASE 1)
            models.Index(fields=['suscriptor', 'estado', 'fecha_vencimiento']),
            models.Index(fields=['empresa', 'saldo_pendiente']),
        ]

    def __str__(self):
        return f"{self.numero_factura} - {self.suscriptor.nuid} - {self.get_estado_display()}"

    def save(self, *args, **kwargs):
        # Sincronizar campo pagada con estado (compatibilidad)
        if self.estado == EstadoFactura.PAGADA:
            self.pagada = True
        super().save(*args, **kwargs)

    @property
    def puede_editarse(self):
        """Solo editable en estado PRELIQUIDADA"""
        return self.estado == EstadoFactura.PRELIQUIDADA

    @property
    def puede_liquidar(self):
        """Indica si puede convertirse a liquidación definitiva"""
        return self.estado == EstadoFactura.PRELIQUIDADA

    @property
    def esta_anulada(self):
        """Indica si la factura está anulada"""
        return self.estado == EstadoFactura.ANULADA

    # ==================== FASE 1: Métodos de Mora e Intereses ====================

    def calcular_intereses_mora(self, fecha_calculo=None):
        """
        Calcula intereses de mora acumulados para esta factura.

        Fórmula (Ley 142/1994 Art. 140):
            Intereses = saldo_pendiente × (tasa_mensual/100) × (días_mora/30)

        Args:
            fecha_calculo: Fecha de corte (default: hoy)

        Returns:
            Decimal: Intereses calculados con 2 decimales

        Examples:
            >>> factura.saldo_pendiente = Decimal('100000')
            >>> factura.fecha_vencimiento = date(2025, 1, 1)
            >>> # Calcular al 31 de enero (30 días de mora)
            >>> intereses = factura.calcular_intereses_mora(date(2025, 1, 31))
            >>> # Con tasa 1.5% mensual: 100000 * 0.015 * 1 = 1500
            >>> assert intereses == Decimal('1500.00')
        """
        # Solo se calculan intereses sobre facturas liquidadas
        if self.estado != EstadoFactura.LIQUIDADA:
            return Decimal('0.00')

        # Solo facturas con saldo pendiente generan intereses
        if self.saldo_pendiente <= 0:
            return Decimal('0.00')

        fecha_calculo = fecha_calculo or timezone.now().date()

        # No hay mora si no ha vencido
        if fecha_calculo <= self.fecha_vencimiento:
            return Decimal('0.00')

        # Calcular días de mora
        dias_mora = (fecha_calculo - self.fecha_vencimiento).days

        # Convertir días a meses (base 30 días/mes)
        meses_mora = Decimal(dias_mora) / Decimal('30')

        # Obtener tasa de mora de parámetros
        from .parametros_facturacion import ParametrosFacturacion
        try:
            parametros = ParametrosFacturacion.objects.get(empresa=self.empresa)
            tasa_mensual = parametros.tasa_interes_mora_mensual
        except ParametrosFacturacion.DoesNotExist:
            # Si no hay parámetros, no aplicar intereses
            return Decimal('0.00')

        # Calcular intereses
        intereses = self.saldo_pendiente * (tasa_mensual / Decimal('100')) * meses_mora

        # Redondear a 2 decimales
        return intereses.quantize(Decimal('0.01'))

    @property
    def total_adeudado(self):
        """
        Total adeudado incluyendo intereses de mora.

        Returns:
            Decimal: saldo_pendiente + intereses acumulados
        """
        return self.saldo_pendiente + self.calcular_intereses_mora()

    @property
    def esta_en_mora(self):
        """
        Verifica si la factura está vencida con saldo pendiente.

        Returns:
            bool: True si está en mora
        """
        return (
            self.estado == EstadoFactura.LIQUIDADA and
            self.saldo_pendiente > 0 and
            timezone.now().date() > self.fecha_vencimiento
        )

    def actualizar_cache_mora(self, fecha_calculo=None):
        """
        Actualiza los campos de cache (dias_mora, intereses_calculados).

        Útil para reportes y consultas optimizadas.

        Args:
            fecha_calculo: Fecha de corte (default: hoy)
        """
        fecha_calculo = fecha_calculo or timezone.now().date()

        if self.esta_en_mora:
            self.dias_mora = (fecha_calculo - self.fecha_vencimiento).days
            self.intereses_calculados = self.calcular_intereses_mora(fecha_calculo)
        else:
            self.dias_mora = 0
            self.intereses_calculados = Decimal('0.00')

        # No llamar save() para evitar recursión - el llamador debe hacerlo

    # ==================== Fin Métodos de Mora ====================

    def liquidar(self, usuario, motivo=None):
        """
        Convierte preliquidación en liquidación definitiva.

        Args:
            usuario: Usuario que ejecuta la liquidación
            motivo: Justificación opcional

        Returns:
            Factura: Nueva factura definitiva creada

        Raises:
            ValidationError: Si no puede liquidarse
        """
        if self.estado != EstadoFactura.PRELIQUIDADA:
            raise ValidationError('Solo se pueden liquidar preliquidaciones')

        # Importar aquí para evitar circular dependency
        from .auditoria_facturacion import AuditoriaFacturacion, AccionAuditoria

        # Crear factura definitiva
        factura_definitiva = self.__class__.objects.create(
            empresa=self.empresa,
            suscriptor=self.suscriptor,
            numero_factura=self._generar_numero_factura_definitiva(),
            periodo_facturacion=self.periodo_facturacion,
            periodo_facturacion_obj=self.periodo_facturacion_obj,
            fecha_emision=timezone.now().date(),
            fecha_vencimiento=self.fecha_vencimiento,
            total_facturado=self.total_facturado,
            saldo_pendiente=self.total_facturado,
            # FASE 1: Copiar campos de mora
            saldo_anterior=self.saldo_anterior,
            intereses_mora=self.intereses_mora,
            estado=EstadoFactura.LIQUIDADA,
            factura_preliquidacion=self,
            tarifa_snapshot=self.tarifa_snapshot,
            tipo_facturacion=self.tipo_facturacion,
            created_by=usuario,
            liquidado_por=usuario,
            fecha_liquidacion=timezone.now().date()
        )

        # Copiar detalles
        for detalle in self.detalles.all():
            DetalleFactura.objects.create(
                factura=factura_definitiva,
                concepto=detalle.concepto,
                cantidad=detalle.cantidad,
                valor_unitario=detalle.valor_unitario,
                subtotal=detalle.subtotal,
                es_informativo=detalle.es_informativo,
                tarifa_valor_aplicado=detalle.tarifa_valor_aplicado,
                tarifa_estrato=detalle.tarifa_estrato,
                tarifa_clase_uso=detalle.tarifa_clase_uso
            )

        # Registrar en audit log
        AuditoriaFacturacion.registrar_accion(
            factura=factura_definitiva,
            accion=AccionAuditoria.LIQUIDACION,
            usuario=usuario,
            motivo=motivo or '',
            estado_anterior=EstadoFactura.PRELIQUIDADA,
            estado_nuevo=EstadoFactura.LIQUIDADA
        )

        return factura_definitiva

    def anular(self, usuario, motivo):
        """
        Anula la factura.

        Args:
            usuario: Usuario que ejecuta la anulación
            motivo: Justificación obligatoria

        Raises:
            ValidationError: Si ya está anulada
            PermissionDenied: Si no tiene permiso para anular facturas pagadas
        """
        if self.estado == EstadoFactura.ANULADA:
            raise ValidationError('La factura ya está anulada')

        if not motivo:
            raise ValidationError('El motivo de anulación es obligatorio')

        # Validar permiso especial para anular facturas pagadas
        if self.estado == EstadoFactura.PAGADA:
            if not usuario.has_perm('comercial.anular_factura_pagada'):
                raise PermissionDenied(
                    'No tiene permiso para anular facturas pagadas. '
                    'Requiere autorización especial.'
                )

        # Importar aquí para evitar circular dependency
        from .auditoria_facturacion import AuditoriaFacturacion, AccionAuditoria

        estado_anterior = self.estado
        self.estado = EstadoFactura.ANULADA
        self.fecha_anulacion = timezone.now().date()
        self.anulado_por = usuario
        self.motivo_anulacion = motivo
        self.save()

        # Registrar en audit log
        AuditoriaFacturacion.registrar_accion(
            factura=self,
            accion=AccionAuditoria.ANULACION,
            usuario=usuario,
            motivo=motivo,
            estado_anterior=estado_anterior,
            estado_nuevo=EstadoFactura.ANULADA
        )

    def registrar_pago(self, usuario, monto):
        """
        Registra un pago y actualiza el estado si queda saldada.

        Args:
            usuario: Usuario que registra el pago
            monto: Monto pagado

        Raises:
            ValidationError: Si la factura no puede recibir pagos
        """
        if self.estado not in [EstadoFactura.LIQUIDADA, EstadoFactura.PAGADA]:
            raise ValidationError('Solo se pueden pagar facturas liquidadas')

        if self.estado == EstadoFactura.ANULADA:
            raise ValidationError('No se pueden registrar pagos en facturas anuladas')

        # Importar aquí para evitar circular dependency
        from .auditoria_facturacion import AuditoriaFacturacion, AccionAuditoria

        self.saldo_pendiente -= monto

        if self.saldo_pendiente <= 0:
            estado_anterior = self.estado
            self.estado = EstadoFactura.PAGADA
            self.pagada = True
            self.saldo_pendiente = 0
            self.save()

            # Registrar cambio de estado
            AuditoriaFacturacion.registrar_accion(
                factura=self,
                accion=AccionAuditoria.PAGO_REGISTRADO,
                usuario=usuario,
                estado_anterior=estado_anterior,
                estado_nuevo=EstadoFactura.PAGADA,
                valores_nuevos={'monto_pago': float(
                    Decimal(str(monto)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
                )}
            )
        else:
            self.save()

    def _generar_numero_factura_definitiva(self):
        """
        Genera número de factura definitiva a partir de preliquidación.

        Returns:
            str: Número de factura definitivo
        """
        # Reemplazar prefijo PRE- por número secuencial
        if self.numero_factura.startswith('PRE-'):
            # Generar número secuencial por empresa y periodo
            ultima = Factura.objects.filter(
                empresa=self.empresa,
                periodo_facturacion=self.periodo_facturacion,
                estado=EstadoFactura.LIQUIDADA
            ).order_by('-id').first()

            if ultima and ultima.numero_factura.startswith('FAC-'):
                # Extraer número y incrementar
                try:
                    partes = ultima.numero_factura.split('-')
                    numero = int(partes[-1]) + 1
                except (IndexError, ValueError):
                    numero = 1
            else:
                numero = 1

            return f"FAC-{self.periodo_facturacion}-{numero:06d}"

        return self.numero_factura


class DetalleFactura(models.Model):
    """
    Detalle de conceptos cobrados en una factura.

    Incluye snapshot de tarifa aplicada para trazabilidad.
    """
    factura = models.ForeignKey(
        Factura,
        on_delete=models.CASCADE,
        related_name='detalles'
    )
    concepto = models.ForeignKey(
        ConceptoFacturacion,
        on_delete=models.PROTECT
    )

    # Cantidades y valores
    cantidad = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=1
    )
    valor_unitario = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )
    es_informativo = models.BooleanField(
        default=False,
        help_text="Para desgloses que no suman al total"
    )

    # Snapshot de tarifa aplicada (nuevo)
    tarifa_valor_aplicado = models.DecimalField(
        max_digits=12,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="Valor de tarifa usado (snapshot)"
    )
    tarifa_estrato = models.IntegerField(
        null=True,
        blank=True,
        help_text="Estrato para el cual se aplicó la tarifa"
    )
    tarifa_clase_uso = models.CharField(
        max_length=20,
        blank=True,
        help_text="Clase de uso para la cual se aplicó la tarifa"
    )

    # Auditoría
    created_at = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True, null=True, blank=True)

    class Meta:
        db_table = 'comercial_detalle_factura'
        verbose_name = 'Detalle de Factura'
        verbose_name_plural = 'Detalles de Factura'
        indexes = [
            models.Index(fields=['factura', 'concepto']),
        ]

    def __str__(self):
        return f"{self.factura.numero_factura} - {self.concepto.nombre} - ${self.subtotal}"
