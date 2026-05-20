"""
Modelo RP (Registro Presupuestal)
Decreto 111 de 1996 - Artículos 76-80

El RP es el documento que registra un compromiso presupuestal con uno o varios
CDPs y establece la obligación de pago mediante un contrato o acto administrativo.
Un RP puede involucrar múltiples CDPs (multiCDP) y distribuir su valor entre
múltiples rubros presupuestales.

Flujo de estados:
BORRADOR -> EXPEDIDO -> [EJECUTADO | ANULADO]

Gestión de diferencias:
Cuando el valor del contrato es menor al del CDP, la diferencia debe liberarse
para que vuelva al presupuesto disponible.
"""

from decimal import Decimal
from django.db import models, transaction
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta

from apps.comun.models import Empresa
from apps.autenticacion.models import Usuario
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal


class EstadoRP(models.TextChoices):
    """Estados del Registro Presupuestal"""
    BORRADOR = 'BORRADOR', 'Borrador'
    EXPEDIDO = 'EXPEDIDO', 'Expedido'
    ANULADO = 'ANULADO', 'Anulado'
    EJECUTADO = 'EJECUTADO', 'Ejecutado'
    PARCIALMENTE_EJECUTADO = 'PARCIALMENTE_EJECUTADO', 'Parcialmente Ejecutado'


class TipoContratoRP(models.TextChoices):
    """Tipos de contrato según Ley 80 de 1993"""
    OBRA_PUBLICA = 'OBRA_PUBLICA', 'Obra Pública'
    CONSULTORIA = 'CONSULTORIA', 'Consultoría'
    PRESTACION_SERVICIOS = 'PRESTACION_SERVICIOS', 'Prestación de Servicios'
    SUMINISTRO = 'SUMINISTRO', 'Suministro'
    CONCESION = 'CONCESION', 'Concesión'
    INTERADMINISTRATIVO = 'INTERADMINISTRATIVO', 'Interadministrativo'
    CONVENIO_ASOCIACION = 'CONVENIO_ASOCIACION', 'Convenio de Asociación'
    ARRENDAMIENTO = 'ARRENDAMIENTO', 'Arrendamiento'
    COMODATO = 'COMODATO', 'Comodato'
    ENCARGO_FIDUCIARIO = 'ENCARGO_FIDUCIARIO', 'Encargo Fiduciario'
    FIDUCIA_PUBLICA = 'FIDUCIA_PUBLICA', 'Fiducia Pública'
    EMPRESTITO = 'EMPRESTITO', 'Empréstito'
    # === TIPOS NO CONTRACTUALES ===
    NOMINA = 'NOMINA', 'Nómina y Salarios'
    SEGURIDAD_SOCIAL = 'SEGURIDAD_SOCIAL', 'Aportes Seguridad Social'
    SERVICIOS_PUBLICOS = 'SERVICIOS_PUBLICOS', 'Servicios Públicos'
    TRANSFERENCIAS = 'TRANSFERENCIAS', 'Transferencias'
    SENTENCIAS = 'SENTENCIAS', 'Sentencias y Conciliaciones'
    IMPUESTOS = 'IMPUESTOS', 'Impuestos y Tasas'
    GASTOS_GENERALES = 'GASTOS_GENERALES', 'Gastos Generales'
    OTRO_NO_CONTRACTUAL = 'OTRO_NO_CONTRACTUAL', 'Otro Gasto No Contractual'


class ModalidadSeleccionRP(models.TextChoices):
    """Modalidades de selección según Ley 1150 de 2007"""
    LICITACION_PUBLICA = 'LICITACION_PUBLICA', 'Licitación Pública'
    SELECCION_ABREVIADA = 'SELECCION_ABREVIADA', 'Selección Abreviada'
    CONCURSO_MERITOS = 'CONCURSO_MERITOS', 'Concurso de Méritos'
    CONTRATACION_DIRECTA = 'CONTRATACION_DIRECTA', 'Contratación Directa'
    MINIMA_CUANTIA = 'MINIMA_CUANTIA', 'Mínima Cuantía'
    SUBASTA_INVERSA = 'SUBASTA_INVERSA', 'Subasta Inversa'
    REGIMEN_ESPECIAL = 'REGIMEN_ESPECIAL', 'Régimen Especial'
    OTRA_MODALIDAD = 'OTRA_MODALIDAD', 'Otra Modalidad'


class RegistroPresupuestal(models.Model):
    """
    Modelo principal del Registro Presupuestal (RP)

    Un RP puede tener:
    - Múltiples CDPs (multiCDP)
    - Múltiples rubros presupuestales
    - Cronograma de pagos
    - Información del contrato

    Reglas de negocio:
    - Valor contrato <= suma CDPs
    - La diferencia CDP - contrato se libera al presupuesto
    - Solo se puede editar en estado BORRADOR
    - Expedición requiere todos los CDPs válidos
    """

    # === PRIMARY KEY ===
    id = models.AutoField(primary_key=True)

    # === MULTI-TENANT ===
    empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name='registros_presupuestales',
        verbose_name='Empresa',
        db_index=True
    )

    # === IDENTIFICACIÓN ===
    numero_rp = models.CharField(
        max_length=20,
        verbose_name='Número RP',
        help_text='Formato: RP-YYYY-NNNN (auto-generado)'
    )

    vigencia_fiscal = models.PositiveIntegerField(
        verbose_name='Vigencia Fiscal',
        help_text='Año fiscal del RP',
        db_index=True
    )

    # === INFORMACIÓN DEL CONTRATO ===
    numero_contrato = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='Número de Contrato',
        help_text='Número del contrato o acto administrativo. Opcional para gastos no contractuales (nómina, seguridad social, etc.).'
    )

    objeto_contrato = models.TextField(
        blank=True,
        null=True,
        verbose_name='Objeto del Contrato',
        help_text='Descripción detallada del objeto. Para nómina: "Pago nómina mes X", etc.'
    )

    tipo_contrato = models.CharField(
        max_length=30,
        choices=TipoContratoRP.choices,
        blank=True,
        null=True,
        verbose_name='Tipo de Contrato/Gasto',
        help_text='Tipo de contrato o categoría de gasto no contractual. Opcional para gastos no contractuales (TP1-TP5)'
    )

    modalidad_seleccion = models.CharField(
        max_length=30,
        choices=ModalidadSeleccionRP.choices,
        blank=True,
        null=True,
        verbose_name='Modalidad de Selección',
        help_text='Solo aplica para compromisos contractuales'
    )

    tipo_compromiso = models.CharField(
        max_length=20,
        choices=[('CONTRACTUAL', 'Contractual'), ('NO_CONTRACTUAL', 'No Contractual')],
        default='CONTRACTUAL',
        verbose_name='Tipo de Compromiso'
    )

    # === VALORES ===
    valor_cdp_total = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor Total CDPs',
        help_text='Suma de todos los CDPs relacionados'
    )

    valor_contrato = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        blank=True,
        null=True,
        verbose_name='Valor del Contrato',
        help_text='Valor del contrato adjudicado. Opcional para gastos no contractuales (TP1-TP5)'
    )

    valor_diferencia = models.DecimalField(
        max_digits=18,
        decimal_places=2,
        default=Decimal('0.00'),
        verbose_name='Diferencia a Liberar',
        help_text='Diferencia CDP - Contrato a liberar al presupuesto'
    )

    # === ESTADO ===
    estado = models.CharField(
        max_length=25,
        choices=EstadoRP.choices,
        default=EstadoRP.BORRADOR,
        verbose_name='Estado',
        db_index=True
    )

    # === BENEFICIARIO/CONTRATISTA ===
    beneficiario = models.ForeignKey(
        'beneficiarios.Beneficiario',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='registros_presupuestales',
        verbose_name='Beneficiario/Contratista',
        help_text='Requerido para contratos. Opcional para gastos no contractuales (nómina, etc.)'
    )

    # === CRONOGRAMA ===
    tiene_cronograma = models.BooleanField(
        default=False,
        verbose_name='Tiene Cronograma de Pagos'
    )

    # === INFORMACIÓN DEL PAGO ===
    tipo_pago = models.CharField(
        max_length=5,
        verbose_name='Tipo de Pago',
        help_text='TP1-TP5 o C1-C12 según Contraloría'
    )

    fuente_financiacion = models.CharField(
        max_length=10,
        verbose_name='Fuente de Financiación',
        help_text='FF1-FF11 según códigos de Contraloría'
    )

    es_nomina = models.BooleanField(
        default=False,
        verbose_name='Es Nómina',
        help_text='True si el RP es para pago de nómina'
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
        help_text='Fecha en que se expide el RP'
    )

    fecha_inicio_contrato = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Inicio',
        help_text='Fecha inicio del contrato o período del gasto (ej: inicio mes para nómina)'
    )

    fecha_fin_contrato = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Fin',
        help_text='Fecha fin del contrato o período del gasto (ej: fin mes para nómina)'
    )

    fecha_anulacion = models.DateField(
        blank=True,
        null=True,
        verbose_name='Fecha de Anulación'
    )

    # === INFORMACIÓN ADICIONAL ===
    observaciones = models.TextField(
        blank=True,
        null=True,
        verbose_name='Observaciones'
    )

    motivo_anulacion = models.TextField(
        blank=True,
        null=True,
        verbose_name='Motivo de Anulación'
    )

    # === INTEGRACIÓN NÓMINA ===
    periodo_nomina = models.ForeignKey(
        'nomina.PeriodoNomina',  # Actualizado de NominaPeriodo a PeriodoNomina
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rps_asociados',
        verbose_name='Periodo de Nómina',
        help_text='Periodo de nómina asociado (si aplica). Permite vincular RPs específicos a periodos de nómina'
    )

    # === CENTRO DE COSTOS (EICE) ===
    centro_costos = models.ForeignKey(
        'centros_costos.CentroCostoModel',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='rps_asociados',
        verbose_name='Centro de Costos',
        help_text='Centro de costos asociado (principalmente para EICE). '
                  'Cuando es EICE, cada RP se vincula a un centro específico.'
    )

    activo = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='False si está anulado'
    )

    # === ADICIÓN CONTRACTUAL (Ley 80/1993 Art. 40) ===
    es_adicional = models.BooleanField(
        default=False,
        verbose_name='Es RP de Adición',
        help_text='True si este RP fue generado por una adición contractual'
    )

    rp_padre = models.ForeignKey(
        'self',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='rps_adicionales',
        verbose_name='RP Original',
        help_text='RP original del contrato (solo para adiciones)'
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
        related_name='rps_creados',
        verbose_name='Creado Por'
    )

    updated_by = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rps_actualizados',
        verbose_name='Actualizado Por'
    )

    class Meta:
        app_label = 'presupuestal'
        db_table = 'presupuestal_rp'
        verbose_name = 'Registro Presupuestal'
        verbose_name_plural = 'Registros Presupuestales'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['empresa', 'vigencia_fiscal']),
            models.Index(fields=['empresa', 'estado']),
            models.Index(fields=['numero_rp']),
            models.Index(fields=['numero_contrato']),
            models.Index(fields=['fecha_elaboracion']),
        ]
        unique_together = [
            ['empresa', 'numero_contrato']
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['empresa', 'vigencia_fiscal', 'numero_rp'],
                name='unique_rp_empresa_vigencia'
            )
        ]

    def __str__(self):
        return f"{self.numero_rp} - {self.objeto_contrato[:50]}..."

    # === PROPIEDADES CALCULADAS ===

    @property
    def puede_editarse(self) -> bool:
        """Solo se puede editar en estado BORRADOR"""
        return self.estado == EstadoRP.BORRADOR

    @property
    def puede_expedirse(self) -> bool:
        """Se puede expedir si está en BORRADOR y todos los CDPs son válidos"""
        if self.estado != EstadoRP.BORRADOR:
            return False
        # Verificar que tenga al menos un CDP
        return self.cdps.exists()

    @property
    def puede_anularse(self) -> bool:
        """Se puede anular si no tiene obligaciones asociadas"""
        if self.estado == EstadoRP.ANULADO:
            return False
        # Verificar si tiene OPs relacionadas (cuando se implemente)
        return not self.tiene_obligaciones_asociadas

    @property
    def tiene_obligaciones_asociadas(self) -> bool:
        """
        Verifica si tiene Obligaciones Presupuestales activas asociadas.
        Solo considera OPs no anuladas.
        """
        return self.obligaciones.exclude(estado='ANULADA').exists()

    @property
    def valor_obligado(self) -> Decimal:
        """
        Calcula el valor total obligado (suma de OPs activas, excluyendo anuladas).
        """
        from django.db.models import Sum
        total = self.obligaciones.exclude(estado='ANULADA').aggregate(
            total=Sum('valor_total')
        )['total']
        return total or Decimal('0.00')

    @property
    def porcentaje_ejecucion(self) -> float:
        """
        Calcula el porcentaje de ejecución basado en obligaciones activas.
        """
        if not self.valor_contrato or self.valor_contrato == 0:
            return 0.0
        return float(self.valor_obligado / self.valor_contrato * 100)

    @property
    def saldo_disponible(self) -> Decimal:
        """
        Saldo disponible en el RP (valor_contrato - obligaciones activas).
        Las OPs anuladas no consumen saldo.
        """
        if not self.valor_contrato:
            return Decimal('0.00')
        saldo = self.valor_contrato - self.valor_obligado
        return max(saldo, Decimal('0.00'))

    # === MÉTODOS DE NEGOCIO ===

    def generar_numero_rp(self) -> str:
        """
        Genera el número de RP automáticamente
        Formato: RP-YYYY-NNNN
        """
        ultimo = RegistroPresupuestal.objects.filter(
            empresa=self.empresa,
            vigencia_fiscal=self.vigencia_fiscal
        ).order_by('-id').first()

        if ultimo and ultimo.numero_rp:
            try:
                partes = ultimo.numero_rp.split('-')
                ultimo_numero = int(partes[-1])
                nuevo_numero = ultimo_numero + 1
            except (ValueError, IndexError):
                nuevo_numero = 1
        else:
            nuevo_numero = 1

        return f"RP-{self.vigencia_fiscal}-{nuevo_numero:04d}"

    def calcular_diferencia(self) -> Decimal:
        """Calcula la diferencia CDP - Contrato"""
        diferencia = self.valor_cdp_total - self.valor_contrato
        return max(diferencia, Decimal('0.00'))

    def expedir(self, usuario: Usuario) -> None:
        """
        Expide el RP cambiando su estado a EXPEDIDO y comprometiendo los rubros
        
        Validaciones:
        - Debe estar en BORRADOR
        - Debe tener al menos un CDP
        - Todos los CDPs deben estar CERTIFICADOS
        - Debe tener rubros asignados
        
        Efectos:
        - Compromete los valores en los rubros presupuestales
        - Reduce el disponible de cada rubro según su distribución
        """
        if self.estado != EstadoRP.BORRADOR:
            raise ValidationError('Solo se puede expedir un RP en estado BORRADOR')

        # Verificar que tenga CDPs
        cdps = self.cdps.all()
        if not cdps.exists():
            raise ValidationError('El RP debe tener al menos un CDP asociado')

        # Verificar que todos los CDPs estén certificados
        cdps_no_certificados = cdps.exclude(cdp__estado='CERTIFICADO')
        if cdps_no_certificados.exists():
            raise ValidationError('Todos los CDPs deben estar en estado CERTIFICADO')

        # Verificar que valor contrato no exceda CDP
        if self.valor_contrato > self.valor_cdp_total:
            raise ValidationError(
                f'El valor del contrato ({self.valor_contrato}) no puede exceder '
                f'el valor total de CDPs ({self.valor_cdp_total})'
            )
        
        # Verificar que tenga rubros asignados
        if not self.detalles_rubro.exists():
            raise ValidationError('El RP debe tener al menos un rubro asignado')

        # Cambiar estado
        self.estado = EstadoRP.EXPEDIDO
        # Respetar fecha_expedicion existente (p.ej. retroactiva de nómina)
        if not self.fecha_expedicion:
            self.fecha_expedicion = timezone.now().date()
        self.save()
        
        # COMPROMISO DE RUBROS: delegado a saldos_rubro_service.
        # Al expedir el RP el saldo pasa de "reservado" (cdps_certificados) a
        # "comprometido" (ejecutado).
        #
        # CONCURRENCIA: cargamos cada rubro con select_for_update() para evitar
        # lost-updates si dos transacciones modifican el mismo rubro en paralelo.
        # Requiere estar dentro de una transacción atómica.
        with transaction.atomic():
            from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
            from apps.presupuestal.domain.services import saldos_rubro_service
            for detalle_rubro in self.detalles_rubro.select_related('rubro_presupuestal'):
                rubro = (
                    RubroPresupuestal.objects
                    .select_for_update()
                    .get(pk=detalle_rubro.rubro_presupuestal_id)
                )
                saldos_rubro_service.comprometer_rp(rubro, detalle_rubro.valor)
                rubro.save(update_fields=saldos_rubro_service.UPDATE_FIELDS_SALDO)

    def anular(self, usuario: Usuario, motivo: str) -> None:
        """
        Anula el RP y libera los saldos comprometidos en los rubros.
        
        Validaciones:
        - No puede haber obligaciones asociadas
        
        Efectos:
        - Si el RP estaba EXPEDIDO, libera los valores comprometidos en los rubros
        - Si hay diferencias pendientes con CDPs, las libera automáticamente
        """
        if not self.puede_anularse:
            raise ValidationError('Este RP no puede ser anulado')

        # CONCURRENCIA: toda la liberación de saldos debe ser atómica y con
        # bloqueo pesimista por rubro para evitar lost-updates si otra
        # transacción está expidiendo/anulando otro RP sobre el mismo rubro.
        with transaction.atomic():
            # Si el RP estaba expedido, liberar los valores comprometidos en rubros
            if self.estado == EstadoRP.EXPEDIDO:
                from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
                from apps.presupuestal.domain.services import saldos_rubro_service
                for detalle_rubro in self.detalles_rubro.select_related('rubro_presupuestal'):
                    rubro = (
                        RubroPresupuestal.objects
                        .select_for_update()
                        .get(pk=detalle_rubro.rubro_presupuestal_id)
                    )
                    saldos_rubro_service.liberar_rp(rubro, detalle_rubro.valor)
                    rubro.save(update_fields=saldos_rubro_service.UPDATE_FIELDS_SALDO)

            # Si hay diferencias pendientes con CDPs, liberarlas automáticamente
            if self.valor_diferencia > 0:
                self._liberar_diferencias()

            self.estado = EstadoRP.ANULADO
            self.fecha_anulacion = timezone.now().date()
            self.motivo_anulacion = motivo
            self.activo = False
            self.save()

    def liberar_diferencias(self, usuario: Usuario) -> None:
        """
        Libera las diferencias CDP - Contrato al presupuesto disponible
        """
        if self.valor_diferencia <= 0:
            raise ValidationError('No hay diferencias para liberar')

        self._liberar_diferencias()

        # Registrar liberación - usar update_fields para evitar que save() recalcule
        self.valor_diferencia = Decimal('0.00')
        self.save(update_fields=['valor_diferencia', 'updated_at'])

    def _liberar_diferencias(self) -> None:
        """
        Implementación interna para liberar diferencias
        Itera sobre todos los detalles del RP y libera proporcionalmente
        """
        if self.valor_diferencia <= 0:
            return

        detalles = self.detalles_rubro.all()
        if not detalles.exists():
            return

        # Calcular proporción para cada detalle.
        # NOTA: La semántica aquí difiere de saldos_rubro_service.liberar_rp:
        #   - liberar_rp mueve valor de `ejecutado` a `cdps_certificados`
        #   - aquí decrementamos AMBOS porque la diferencia ya estaba contabilizada
        #     dos veces (RP marcó ejecutado, pero el CDP original mantenía la
        #     reserva de la diferencia en cdps_certificados).
        # Por eso NO se delega al service estándar — se reutilizan solo helpers
        # puros (_q + recalcular_disponible) para evitar duplicar fórmulas.
        from apps.presupuestal.domain.services import saldos_rubro_service
        _q = saldos_rubro_service._q
        for detalle in detalles:
            if detalle.rubro_presupuestal:
                proporcion = detalle.valor / self.valor_cdp_total if self.valor_cdp_total > 0 else Decimal('0')
                diferencia_a_liberar = _q(self.valor_diferencia * proporcion)

                rubro = detalle.rubro_presupuestal

                rubro.ejecutado = _q(rubro.ejecutado - diferencia_a_liberar)
                rubro.cdps_certificados = _q(rubro.cdps_certificados - diferencia_a_liberar)
                if rubro.cdps_certificados < saldos_rubro_service.CERO:
                    rubro.cdps_certificados = saldos_rubro_service.CERO

                saldos_rubro_service.recalcular_disponible(rubro)

                rubro.save(update_fields=saldos_rubro_service.UPDATE_FIELDS_SALDO)

    def clean(self):
        """Validaciones del modelo"""
        super().clean()

        # Validar que valor contrato sea positivo
        if self.valor_contrato and self.valor_contrato <= 0:
            raise ValidationError({
                'valor_contrato': 'El valor del contrato debe ser mayor a cero'
            })

        # Validar que valor CDP sea positivo
        if self.valor_cdp_total and self.valor_cdp_total <= 0:
            raise ValidationError({
                'valor_cdp_total': 'El valor total de CDPs debe ser mayor a cero'
            })

        # Validar que valor contrato no exceda CDP
        if self.valor_contrato > self.valor_cdp_total:
            raise ValidationError({
                'valor_contrato': 'El valor del contrato no puede exceder el valor total de CDPs'
            })

        # Validar fechas
        if self.fecha_inicio_contrato and self.fecha_fin_contrato:
            if self.fecha_inicio_contrato > self.fecha_fin_contrato:
                raise ValidationError({
                    'fecha_fin_contrato': 'La fecha de fin debe ser posterior a la de inicio'
                })

    def save(self, *args, **kwargs):
        # Generar número de RP si es nuevo
        if not self.numero_rp:
            self.numero_rp = self.generar_numero_rp()

        # Calcular diferencia - solo si no se está usando update_fields
        # o si update_fields no incluye valor_diferencia
        # Esto permite que liberar_diferencias pueda poner valor_diferencia en 0
        update_fields = kwargs.get('update_fields', None)
        if update_fields is None or 'valor_diferencia' not in update_fields:
            self.valor_diferencia = self.calcular_diferencia()

        self.full_clean()
        super().save(*args, **kwargs)
