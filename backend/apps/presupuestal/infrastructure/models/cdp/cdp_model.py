"""
Modelo CDP (Certificado de Disponibilidad Presupuestal)
Decreto 111 de 1996 - Artículo 71

El CDP es el documento mediante el cual se garantiza la existencia de apropiación
presupuestal disponible y libre de afectación para asumir compromisos.
"""
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.comun.models import Empresa
from apps.autenticacion.models import Usuario
from apps.presupuestal.domain.value_objects.estados_cdp import (
    EstadoCDP,
    TipoOperacionCDP,
    FuenteFinanciacionCDP,
    SituacionFondosCDP,
)


class CertificadoDisponibilidadPresupuestal(models.Model):
    """
    Modelo principal del CDP (Certificado de Disponibilidad Presupuestal)
    
    Un CDP puede tener múltiples rubros (multirrubro) a través de CDPDetalle.
    El valor_total es la suma de todos los detalles.
    
    Flujo de estados:
    ELABORADO -> CERTIFICADO -> [ANULADO o EXPIRADO]
    
    Reglas de negocio:
    - Solo se puede editar en estado ELABORADO
    - Al certificar, se afecta el saldo disponible del rubro
    - Al anular, se libera el saldo comprometido
    - El número de CDP es auto-generado: CDP-YYYY-NNNN
    """
    
    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)
    
    # === MULTI-TENANT ===
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='cdps',
        verbose_name='Empresa',
        db_index=True
    )
    
    # === IDENTIFICACIÓN ===
    numero_cdp = models.CharField(
        max_length=20,
        verbose_name='Número CDP',
        help_text='Formato: CDP-YYYY-NNNN (auto-generado)'
    )

    vigencia_fiscal = models.PositiveIntegerField(
        verbose_name='Vigencia Fiscal',
        help_text='Año fiscal del CDP',
        db_index=True
    )

    # === VALORES ===
    valor_total = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor Total',
        help_text='Suma de todos los rubros del CDP'
    )

    # === ESTADO ===
    estado = models.CharField(
        max_length=15,
        choices=EstadoCDP.choices,
        default=EstadoCDP.ELABORADO,
        verbose_name='Estado',
        db_index=True
    )

    # === TIPO DE OPERACIÓN ===
    tipo_operacion = models.CharField(
        max_length=5,
        choices=TipoOperacionCDP.choices,
        verbose_name='Tipo de Operación',
        help_text='Tipo de pago (TP1-TP5) o contrato (C1-C12)'
    )

    # === OBJETO DEL GASTO ===
    objeto_gasto = models.TextField(
        verbose_name='Objeto del Gasto',
        help_text='Descripción detallada del objeto del gasto'
    )

    # === DEPENDENCIA Y SITUACIÓN ===
    dependencia_solicitante = models.CharField(
        max_length=200,
        verbose_name='Dependencia Solicitante',
        help_text='Área o dependencia que solicita el CDP'
    )
    
    situacion_fondos = models.CharField(
        max_length=20,
        choices=SituacionFondosCDP.choices,
        default=SituacionFondosCDP.APROPIACION,
        verbose_name='Situación de Fondos'
    )
    
    # === VIGENCIAS FUTURAS ===
    requiere_vigencias_futuras = models.BooleanField(
        default=False,
        verbose_name='Requiere Vigencias Futuras'
    )
    
    # === FECHAS DE CONTROL ===
    fecha_elaboracion = models.DateField(
        auto_now_add=True,
        verbose_name='Fecha de Elaboración'
    )
    
    fecha_expedicion = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Expedición',
        help_text='Fecha en que se certifica el CDP'
    )
    
    fecha_vencimiento = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Vencimiento'
    )
    
    fecha_anulacion = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Anulación'
    )
    
    dias_vigencia_cdp = models.PositiveIntegerField(
        default=30,
        verbose_name='Días de Vigencia',
        help_text='Días de vigencia del CDP desde la expedición'
    )
    
    # === RESPONSABLES ===
    elaborado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cdps_elaborados',
        verbose_name='Elaborado Por'
    )
    
    responsable_presupuesto = models.ForeignKey(
        'beneficiarios.Beneficiario',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cdps_responsable',
        verbose_name='Responsable de Presupuesto',
        help_text='Funcionario que firma/certifica el CDP'
    )
    
    cargo_responsable = models.CharField(
        max_length=150,
        blank=True,
        null=True,
        verbose_name='Cargo del Responsable'
    )
    
    # === ANULACIÓN ===
    motivo_anulacion = models.TextField(
        blank=True,
        null=True,
        verbose_name='Motivo de Anulación'
    )
    
    anulado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cdps_anulados',
        verbose_name='Anulado Por'
    )
    
    # === INFORMACIÓN ADICIONAL ===
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones'
    )
    
    activo = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='False si está anulado o expirado'
    )
    
    # === AUDITORÍA ===
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha de Creación'
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Fecha de Actualización'
    )
    
    created_by = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cdps_creados',
        verbose_name='Creado Por'
    )
    
    updated_by = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cdps_actualizados',
        verbose_name='Actualizado Por'
    )
    
    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_cdp'
        verbose_name = 'Certificado de Disponibilidad Presupuestal'
        verbose_name_plural = 'Certificados de Disponibilidad Presupuestal'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['empresa', 'vigencia_fiscal']),
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['numero_cdp']),
            models.Index(fields=['fecha_elaboracion']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['empresa', 'vigencia_fiscal', 'numero_cdp'],
                name='unique_cdp_empresa_vigencia'
            )
        ]
    
    def __str__(self):
        return f"{self.numero_cdp} - {self.objeto_gasto[:50]}..."
    
    # === PROPIEDADES CALCULADAS ===
    
    @property
    def puede_editarse(self) -> bool:
        """Solo se puede editar en estado ELABORADO"""
        return self.estado == EstadoCDP.ELABORADO
    
    @property
    def puede_anularse(self) -> bool:
        """Se puede anular si está ELABORADO o CERTIFICADO y no tiene RPs"""
        if self.estado in [EstadoCDP.ANULADO, EstadoCDP.EXPIRADO]:
            return False
        # Verificar si tiene RPs relacionados (cuando se implemente)
        return not self.tiene_rps_relacionados
    
    @property
    def tiene_rps_relacionados(self) -> bool:
        """Verifica si tiene Registros Presupuestales asociados"""
        return self.rps_detalles.exclude(rp__estado='ANULADO').exists()
    
    @property
    def disponible(self) -> Decimal:
        """
        Calcula el saldo disponible del CDP considerando los RPs no anulados.
        Saldo = Valor Total - Suma(RPDetalleCDP.valor_comprometido)
        """
        if self.estado == EstadoCDP.ANULADO:
            return Decimal('0.00')
            
        total_comprometido = self.rps_detalles.exclude(
            rp__estado='ANULADO'
        ).aggregate(
            total=models.Sum('valor_comprometido')
        )['total'] or Decimal('0.00')
        
        return max(self.valor_total - total_comprometido, Decimal('0.00'))
    
    @property
    def dias_vigencia(self) -> int:
        """Calcula días restantes de vigencia"""
        if not self.fecha_vencimiento:
            return 0
        hoy = timezone.now().date()
        if hoy > self.fecha_vencimiento:
            return 0
        return (self.fecha_vencimiento - hoy).days
    
    @property
    def esta_vencido(self) -> bool:
        """Verifica si el CDP está vencido"""
        if not self.fecha_vencimiento:
            return False
        return timezone.now().date() > self.fecha_vencimiento
    
    # === MÉTODOS DE NEGOCIO ===
    
    def generar_numero_cdp(self) -> str:
        """
        Genera el número de CDP automáticamente
        Formato: CDP-YYYY-NNNN
        """
        ultimo = CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=self.empresa,
            vigencia_fiscal=self.vigencia_fiscal
        ).order_by('-id').first()
        
        if ultimo and ultimo.numero_cdp:
            try:
                partes = ultimo.numero_cdp.split('-')
                ultimo_numero = int(partes[-1])
                nuevo_numero = ultimo_numero + 1
            except (ValueError, IndexError):
                nuevo_numero = 1
        else:
            nuevo_numero = 1
        
        return f"CDP-{self.vigencia_fiscal}-{nuevo_numero:04d}"
    
    def certificar(self, usuario: Usuario) -> None:
        """
        Certifica el CDP - Reserva la disponibilidad del rubro.
        
        IMPORTANTE: 
        - El CDP certifica que hay recursos disponibles y los RESERVA
        - Incrementa rubro.cdps_certificados para reservar el saldo
        - Los saldos comprometidos (ejecutado) se afectan cuando se EXPIDE el RP
        - Si el CDP ya tiene fecha_expedicion asignada (por importación),
          se respeta esa fecha y NO se sobrescribe con la fecha actual.
        """
        from django.db import transaction
        
        if self.estado != EstadoCDP.ELABORADO:
            raise ValidationError('Solo se puede certificar un CDP en estado ELABORADO')
        
        # Verificar que todos los detalles tengan rubro asignado
        detalles_sin_rubro = [d for d in self.detalles.all() if not d.rubro_presupuestal]
        if detalles_sin_rubro:
            raise ValidationError(
                f'El CDP tiene {len(detalles_sin_rubro)} detalle(s) sin rubro presupuestal asignado. '
                'No se puede certificar hasta que todos los detalles tengan un rubro válido.'
            )
        
        # Usar transacción para evitar condiciones de carrera
        with transaction.atomic():
            from apps.presupuestal.domain.services import saldos_rubro_service

            # Verificar disponibilidad de todos los rubros con lock pesimista
            for detalle in self.detalles.select_related('rubro_presupuestal'):
                rubro = detalle.rubro_presupuestal
                # Lock del rubro para evitar certificaciones concurrentes
                rubro = rubro.__class__.objects.select_for_update().get(pk=rubro.pk)
                saldos_rubro_service.validar_disponibilidad(rubro, detalle.valor)

            # Si todas las validaciones pasaron, reservar el valor en cada rubro
            for detalle in self.detalles.select_related('rubro_presupuestal'):
                rubro = (
                    detalle.rubro_presupuestal.__class__.objects
                    .select_for_update()
                    .get(pk=detalle.rubro_presupuestal_id)
                )
                saldos_rubro_service.reservar_cdp(rubro, detalle.valor)
                rubro.save(update_fields=saldos_rubro_service.UPDATE_FIELDS_SALDO)
            
            self.estado = EstadoCDP.CERTIFICADO
            
            # CORRECCIÓN: Solo asignar fecha_expedicion si NO tiene una asignada previamente
            # Esto preserva las fechas de expedición provenientes de importaciones
            if not self.fecha_expedicion:
                self.fecha_expedicion = timezone.now().date()
            
            # Calcular fecha de vencimiento si no existe
            if self.dias_vigencia_cdp and not self.fecha_vencimiento:
                from datetime import timedelta
                self.fecha_vencimiento = self.fecha_expedicion + timedelta(days=self.dias_vigencia_cdp)
            
            self.save()
    
    def anular(self, usuario: Usuario, motivo: str) -> None:
        """
        Anula el CDP y libera los montos reservados en cdps_certificados.
        
        IMPORTANTE:
        - Si el CDP estaba CERTIFICADO, libera el valor de rubro.cdps_certificados
        - Si hay RPs asociados a este CDP, deben anularse primero
        """
        if not self.puede_anularse:
            raise ValidationError('Este CDP no puede ser anulado')
        
        # Verificar que no haya RPs activos usando este CDP
        from apps.presupuestal.infrastructure.models.rp import RPDetalleCDP
        rps_activos = RPDetalleCDP.objects.filter(
            cdp=self,
            rp__activo=True,
            rp__estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO']
        ).exists()
        
        if rps_activos:
            raise ValidationError(
                'No se puede anular este CDP porque tiene RPs activos asociados. '
                'Anule los RPs primero.'
            )
        
        # Si el CDP estaba certificado, liberar los cdps_certificados de los rubros
        if self.estado == EstadoCDP.CERTIFICADO:
            from apps.presupuestal.domain.services import saldos_rubro_service
            for detalle in self.detalles.select_related('rubro_presupuestal'):
                rubro = detalle.rubro_presupuestal
                saldos_rubro_service.liberar_cdp(rubro, detalle.valor)
                rubro.save(update_fields=saldos_rubro_service.UPDATE_FIELDS_SALDO)
        
        # Cambiar estado
        self.estado = EstadoCDP.ANULADO
        self.fecha_anulacion = timezone.now().date()
        self.motivo_anulacion = motivo
        self.anulado_por = usuario
        self.activo = False
        self.save()
    
    def clean(self):
        """Validaciones del modelo"""
        super().clean()
        
        # Validar que el valor total sea positivo
        if self.valor_total and self.valor_total <= 0:
            raise ValidationError({
                'valor_total': 'El valor total debe ser mayor a cero'
            })
    
    def save(self, *args, **kwargs):
        # Generar número de CDP si es nuevo
        if not self.numero_cdp:
            self.numero_cdp = self.generar_numero_cdp()
        
        self.full_clean()
        super().save(*args, **kwargs)
