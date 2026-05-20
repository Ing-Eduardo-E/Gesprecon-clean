"""
Modelo PAC (Programa Anual Mensualizado de Caja)
Decreto 111 de 1996 - Artículos 73-74

El PAC es el instrumento mediante el cual se define el monto máximo mensual
de fondos disponibles para efectuar pagos, armonizando la ejecución del
presupuesto con el flujo real de efectivo (liquidez) de la tesorería.
"""
from decimal import Decimal
from apps.comun.utils.money import m2
from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.comun.models import Empresa
from apps.autenticacion.models import Usuario


class FuenteFinanciacionPAC(models.TextChoices):
    """Fuentes de financiación para el PAC según Contraloría"""
    FF01 = 'FF01', 'Recursos Propios'
    FF02 = 'FF02', 'Aportes de la Nación'
    FF03 = 'FF03', 'Recursos de Capital'
    FF04 = 'FF04', 'Rentas Parafiscales'
    FF05 = 'FF05', 'Fondos Especiales'
    FF06 = 'FF06', 'Sistema General de Participaciones'
    FF07 = 'FF07', 'Sistema General de Regalías'
    FF08 = 'FF08', 'Recursos de Crédito Interno'
    FF09 = 'FF09', 'Recursos de Crédito Externo'
    FF10 = 'FF10', 'Donaciones'
    FF11 = 'FF11', 'Otros Recursos'


class ProgramaAnualCaja(models.Model):
    """
    Modelo principal del PAC (Programa Anual Mensualizado de Caja)
    
    Define el cupo mensual aprobado para giros por fuente de financiación.
    El PAC es un límite de liquidez, no de apropiación presupuestal.
    
    Ejemplo:
    - Empresa XYZ, Enero 2025, FF01 (Recursos Propios): $50,000,000
    - Empresa XYZ, Febrero 2025, FF01 (Recursos Propios): $45,000,000
    """
    
    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)
    
    # === MULTI-TENANT ===
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='programas_pac',
        verbose_name='Empresa',
        db_index=True
    )
    
    # === PERIODO ===
    vigencia_fiscal = models.PositiveIntegerField(
        verbose_name='Vigencia Fiscal',
        help_text='Año fiscal del PAC',
        db_index=True
    )
    
    mes = models.PositiveSmallIntegerField(
        verbose_name='Mes',
        help_text='Mes del PAC (1-12)',
        db_index=True
    )
    
    # === FUENTE DE FINANCIACIÓN ===
    fuente_financiacion = models.CharField(
        max_length=10,
        choices=FuenteFinanciacionPAC.choices,
        verbose_name='Fuente de Financiación',
        help_text='Fuente de financiación según clasificación de Contraloría'
    )
    
    # === VALORES ===
    cupo_aprobado = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Cupo Aprobado',
        help_text='Monto máximo aprobado para giros en este mes'
    )
    
    cupo_inicial = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Cupo Inicial',
        help_text='Cupo inicial programado antes de modificaciones'
    )
    
    # === MODIFICACIONES ===
    total_anticipos = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Total Anticipos',
        help_text='Monto total anticipado de meses futuros'
    )
    
    total_aplazamientos = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Total Aplazamientos',
        help_text='Monto total aplazado a meses futuros'
    )
    
    # === ESTADO ===
    activo = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )
    
    bloqueado = models.BooleanField(
        default=False,
        verbose_name='Bloqueado',
        help_text='True si el PAC está cerrado y no admite más modificaciones'
    )
    
    # === APROBACIÓN ===
    aprobado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pacs_aprobados',
        verbose_name='Aprobado Por'
    )
    
    fecha_aprobacion = models.DateField(
        null=True,
        blank=True,
        verbose_name='Fecha de Aprobación'
    )
    
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones'
    )
    
    # === AUDITORÍA ===
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        related_name='pacs_creados'
    )
    
    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_pac'
        verbose_name = 'Programa Anual de Caja'
        verbose_name_plural = 'Programas Anuales de Caja'
        ordering = ['vigencia_fiscal', 'mes', 'fuente_financiacion']
        unique_together = [['empresa', 'vigencia_fiscal', 'mes', 'fuente_financiacion']]
        indexes = [
            models.Index(fields=['empresa', 'vigencia_fiscal', 'mes']),
            models.Index(fields=['fuente_financiacion']),
        ]
    
    def __str__(self):
        return f"PAC {self.vigencia_fiscal}/{self.mes:02d} - {self.get_fuente_financiacion_display()}"
    
    # === PROPIEDADES CALCULADAS ===
    
    @property
    def cupo_disponible(self) -> Decimal:
        """
        Calcula el cupo PAC disponible para el mes.
        Disponible = Cupo Aprobado - Pagos Programados/Pagados del mes.
        """
        from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal, EstadoPP
        
        # Obtener todos los pagos programados o pagados para este mes
        pagos_mes = PagoPresupuestal.objects.filter(
            empresa=self.empresa,
            fecha_pago_programada__year=self.vigencia_fiscal,
            fecha_pago_programada__month=self.mes,
            estado__in=[EstadoPP.PROGRAMADO, EstadoPP.EN_TRAMITE, EstadoPP.PAGADO]
        ).aggregate(
            total=models.Sum('valor_pago')
        )['total'] or Decimal('0.00')
        
        return max(self.cupo_aprobado - pagos_mes, Decimal('0.00'))
    
    @property
    def porcentaje_ejecucion(self) -> float:
        """Porcentaje del cupo PAC ejecutado"""
        if self.cupo_aprobado == 0:
            return 0.0
        ejecutado = self.cupo_aprobado - self.cupo_disponible
        return float((ejecutado / self.cupo_aprobado) * 100)
    
    @property
    def nombre_mes(self) -> str:
        """Retorna el nombre del mes"""
        meses = [
            '', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
            'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
        ]
        return meses[self.mes] if 1 <= self.mes <= 12 else ''
    
    # === MÉTODOS DE NEGOCIO ===
    
    def anticipar(self, monto: Decimal, pac_origen, usuario: Usuario) -> None:
        """
        Anticipa PAC desde un mes futuro al mes actual.
        
        Args:
            monto: Monto a anticipar
            pac_origen: PAC del mes de donde se toma el monto
            usuario: Usuario que realiza la operación
        """
        if self.bloqueado or pac_origen.bloqueado:
            raise ValidationError('No se puede modificar un PAC bloqueado')
        
        if monto > pac_origen.cupo_disponible:
            raise ValidationError(
                f'El monto a anticipar ({monto}) excede el cupo disponible del mes origen ({pac_origen.cupo_disponible})'
            )
        
        # Reducir el mes origen
        pac_origen.cupo_aprobado -= monto
        pac_origen.total_aplazamientos += monto
        pac_origen.save()
        
        # Aumentar el mes destino
        self.cupo_aprobado += monto
        self.total_anticipos += monto
        self.save()
    
    def aplazar(self, monto: Decimal, pac_destino, usuario: Usuario) -> None:
        """
        Aplaza PAC del mes actual a un mes futuro.
        
        Args:
            monto: Monto a aplazar
            pac_destino: PAC del mes destino
            usuario: Usuario que realiza la operación
        """
        if self.bloqueado or pac_destino.bloqueado:
            raise ValidationError('No se puede modificar un PAC bloqueado')
        
        if monto > self.cupo_disponible:
            raise ValidationError(
                f'El monto a aplazar ({monto}) excede el cupo disponible ({self.cupo_disponible})'
            )
        
        # Reducir el mes actual
        self.cupo_aprobado -= monto
        self.total_aplazamientos += monto
        self.save()
        
        # Aumentar el mes destino
        pac_destino.cupo_aprobado += monto
        pac_destino.total_anticipos += monto
        pac_destino.save()
    
    @classmethod
    def validar_cupo_pago(cls, empresa, fecha_pago: timezone.datetime.date, valor: Decimal) -> tuple:
        """
        Valida si existe cupo PAC disponible para un pago.
        
        Args:
            empresa: Empresa del pago
            fecha_pago: Fecha programada del pago
            valor: Valor del pago
            
        Returns:
            tuple: (puede_pagar: bool, mensaje: str, cupo_disponible: Decimal)
        """
        try:
            # Buscar el PAC para el mes (sin filtrar por fuente por ahora)
            pac = cls.objects.filter(
                empresa=empresa,
                vigencia_fiscal=fecha_pago.year,
                mes=fecha_pago.month,
                activo=True
            ).first()
            
            if not pac:
                # Si no hay PAC configurado, permitir el pago (backward compatibility)
                return (True, 'No hay PAC configurado para este mes', Decimal('0.00'))
            
            if pac.bloqueado:
                return (False, f'El PAC de {pac.nombre_mes} está bloqueado', Decimal('0.00'))
            
            if valor > pac.cupo_disponible:
                return (
                    False, 
                    f'Cupo PAC insuficiente. Disponible: ${pac.cupo_disponible:,.2f}, Solicitado: ${valor:,.2f}',
                    pac.cupo_disponible
                )
            
            return (True, 'Cupo PAC disponible', pac.cupo_disponible)
            
        except Exception as e:
            return (False, f'Error validando PAC: {str(e)}', Decimal('0.00'))
    
    def clean(self):
        """Validaciones del modelo"""
        super().clean()
        
        if self.mes < 1 or self.mes > 12:
            raise ValidationError({
                'mes': 'El mes debe estar entre 1 y 12'
            })
        
        if self.cupo_aprobado < 0:
            raise ValidationError({
                'cupo_aprobado': 'El cupo aprobado no puede ser negativo'
            })
    
    # === INPANUT (Indicador de PAC No Utilizado) ===

    @property
    def ejecutado(self) -> Decimal:
        """Monto ejecutado (cupo aprobado - cupo disponible)"""
        return self.cupo_aprobado - self.cupo_disponible

    def calcular_inpanut(self) -> Decimal:
        """
        Calcula el INPANUT para este registro PAC.
        INPANUT = (cupo_aprobado - ejecutado) / cupo_aprobado * 100
        Un INPANUT alto indica subutilización del PAC asignado.
        """
        if self.cupo_aprobado == Decimal('0.00'):
            return Decimal('0.00')
        no_utilizado = self.cupo_disponible  # cupo_aprobado - ejecutado = disponible
        return (no_utilizado / self.cupo_aprobado * 100).quantize(Decimal('0.01'))

    def obtener_alerta_inpanut(self) -> dict:
        """
        Retorna alerta si INPANUT excede umbrales normativos.
        - Personal/Transferencias: alerta si >5%
        - Inversión: alerta si >10%
        """
        inpanut = self.calcular_inpanut()
        # Umbral por defecto para gastos de personal/transferencias
        umbral = Decimal('5.00')
        # Para inversión se permite mayor holgura
        fuente = self.fuente_financiacion or ''
        # SGR y fondos especiales se asocian normalmente a inversión
        if fuente in ('FF07', 'FF05'):
            umbral = Decimal('10.00')

        ejecutado = self.ejecutado
        return {
            'inpanut': m2(inpanut),
            'umbral': m2(umbral),
            'alerta': inpanut > umbral,
            'mes': self.mes,
            'nombre_mes': self.nombre_mes,
            'fuente': self.fuente_financiacion,
            'fuente_display': self.get_fuente_financiacion_display(),
            'cupo_aprobado': m2(self.cupo_aprobado),
            'ejecutado': m2(ejecutado),
            'disponible': m2(self.cupo_disponible),
        }

    @classmethod
    def reporte_inpanut(cls, empresa_id: int, vigencia_fiscal: int, mes: int) -> list:
        """
        Genera reporte INPANUT consolidado para todos los PAC de un mes/vigencia.
        """
        pacs = cls.objects.filter(
            empresa_id=empresa_id,
            vigencia_fiscal=vigencia_fiscal,
            mes=mes,
            activo=True,
        )
        return [pac.obtener_alerta_inpanut() for pac in pacs]

    # === VALIDACIÓN DE CUPO PARA OP ===

    def validar_cupo(self, valor: Decimal) -> None:
        """
        Valida que haya cupo PAC disponible para causar una OP.
        Lanza ValidationError si no hay cupo suficiente.
        """
        if self.bloqueado:
            raise ValidationError(
                f'El PAC de {self.nombre_mes} está bloqueado y no admite más operaciones.'
            )
        disponible = self.cupo_disponible
        if valor > disponible:
            raise ValidationError(
                f'Cupo PAC insuficiente para {self.nombre_mes}. '
                f'Disponible: ${disponible:,.2f}, Solicitado: ${valor:,.2f}'
            )

    def save(self, *args, **kwargs):
        # Si es nuevo, el cupo inicial es igual al cupo aprobado
        if not self.pk and not self.cupo_inicial:
            self.cupo_inicial = self.cupo_aprobado
        
        self.full_clean()
        super().save(*args, **kwargs)
