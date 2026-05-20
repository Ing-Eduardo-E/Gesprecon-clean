from django.db.models.signals import post_save
from django.dispatch import receiver
from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal, EstadoOP
from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal, EstadoPP
from apps.presupuestal.infrastructure.models.ingresos.ingreso_reconocido_model import IngresoReconocido
from apps.presupuestal.infrastructure.models.ingresos.ingreso_recaudado_model import IngresoRecaudado
from apps.contabilidad.domain.services.motor_contabilidad import MotorContabilidad

@receiver(post_save, sender=ObligacionPresupuestal)
def procesar_contabilizacion_op(sender, instance, created, **kwargs):
    """
    Escucha cambios en las Obligaciones Presupuestales.
    Si el estado cambia a CAUSADA, genera el asiento contable.
    """
    if instance.estado == EstadoOP.CAUSADA:
        # Las OPs de nómina no generan PRESUPUESTO_OP:
        # su causación financiera ya está en el comprobante NOMINA_PERIODO
        # generado por el signal de PeriodoNomina → 'aprobado'.
        if getattr(instance, 'documento_tipo', None) == 'NOMINA':
            return
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        if not ComprobanteContable.objects.filter(referencia_modulo='PRESUPUESTO_OP', referencia_id=instance.id).exists():
            MotorContabilidad.generar_asiento_presupuestal(
                empresa=instance.empresa,
                documento_presupuestal=instance,
                tipo_evento='CAUSACION'
            )

@receiver(post_save, sender=PagoPresupuestal)
def procesar_contabilizacion_pago(sender, instance, created, **kwargs):
    """
    Escucha cambios en los Pagos Presupuestales.
    Si el estado cambia a PAGADO, genera el asiento de egreso.
    """
    if instance.estado == EstadoPP.PAGADO:
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        if not ComprobanteContable.objects.filter(referencia_modulo='PRESUPUESTO_PAGO', referencia_id=instance.id).exists():
            MotorContabilidad.generar_asiento_pago(
                empresa=instance.empresa,
                pago=instance
            )

@receiver(post_save, sender=IngresoReconocido)
def procesar_contabilizacion_ingreso_reconocido(sender, instance, created, **kwargs):
    """
    Escucha cambios en los Reconocimientos de Ingreso.
    Genera el asiento de causación de ingresos.
    """
    if instance.estado == IngresoReconocido.EstadoReconocimiento.RECONOCIDO:
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        if not ComprobanteContable.objects.filter(referencia_modulo='PRESUPUESTO_INGRESO_REC', referencia_id=instance.id).exists():
            MotorContabilidad.generar_asiento_ingreso_reconocido(
                empresa=instance.empresa,
                reconocimiento=instance
            )

@receiver(post_save, sender=IngresoRecaudado)
def procesar_contabilizacion_ingreso_recaudado(sender, instance, created, **kwargs):
    """
    Escucha cambios en los Recaudos de Ingreso.
    Genera el asiento de ingreso a banco.
    """
    if instance.estado == IngresoRecaudado.EstadoRecaudo.RECAUDADO:
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        if not ComprobanteContable.objects.filter(referencia_modulo='PRESUPUESTO_INGRESO_RCA', referencia_id=instance.id).exists():
            MotorContabilidad.generar_asiento_recaudo(
                empresa=instance.empresa,
                recaudo=instance
            )

from apps.nomina.infrastructure.models import PeriodoNomina
from apps.nomina.infrastructure.models.nomina import PeriodoNomina as PeriodoNominaModel

@receiver(post_save, sender=PeriodoNomina)
def procesar_contabilizacion_nomina(sender, instance, created, **kwargs):
    """
    Genera el asiento contable de CAUSACIÓN de nómina al aprobar el período.

    Este asiento es complementario a los asientos presupuestales:
    - Asiento OP (causación presupuestal) → se genera vía signal de OP
    - Asiento PP/CE (egreso bancario) → se genera vía signal de PP
    - Asiento NÓMINA (causación contable: gasto ↔ pasivo) → se genera aquí
    """
    if instance.estado == 'aprobado':
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        if not ComprobanteContable.objects.filter(referencia_modulo='NOMINA_PERIODO', referencia_id=instance.id).exists():
            # El nuevo modelo usa 'nominas' en lugar de 'liquidaciones'
            nominas = instance.nominas.all()
            if nominas.exists():
                MotorContabilidad.generar_asiento_nomina(
                    empresa=instance.empresa,
                    periodo=instance,
                    liquidaciones=nominas  # Adaptar parámetro
                )

from apps.contabilidad.infrastructure.models import ComprobanteContable, EstadoComprobante
from apps.contabilidad.domain.services.libros_service import LibrosContablesService

@receiver(post_save, sender=ComprobanteContable)
def procesar_comprobante_a_libro_diario(sender, instance, created, **kwargs):
    """
    Registra automáticamente los comprobantes contabilizados en el Libro Diario
    Decreto 1693/2023: Registro cronológico obligatorio
    """
    if instance.estado == EstadoComprobante.CONTABILIZADO:
        # Verificar si ya está registrado en el libro diario
        from apps.contabilidad.infrastructure.models import LibroDiario
        if not LibroDiario.objects.filter(comprobante=instance).exists():
            LibrosContablesService.procesar_comprobante_a_diario(instance)


# ══════════════════════════════════════════════════════════════
# REVERSIONES — Anulación OP / PP
# ══════════════════════════════════════════════════════════════

@receiver(post_save, sender=ObligacionPresupuestal)
def procesar_anulacion_op(sender, instance, created, **kwargs):
    """
    Escucha anulación de OP: genera contra-asiento de reversión.
    """
    if instance.estado == EstadoOP.ANULADA:
        # Las OPs de nómina no tienen PRESUPUESTO_OP que revertir.
        if getattr(instance, 'documento_tipo', None) == 'NOMINA':
            return
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        # Solo revertir si existe un comprobante original Y no hay ya reversión
        if (ComprobanteContable.objects.filter(
                referencia_modulo='PRESUPUESTO_OP', referencia_id=instance.id).exists()
            and not ComprobanteContable.objects.filter(
                referencia_modulo='PRESUPUESTO_OP_REV', referencia_id=instance.id).exists()):
            MotorContabilidad.revertir_asiento_op(
                empresa=instance.empresa,
                op=instance,
            )


@receiver(post_save, sender=PagoPresupuestal)
def procesar_anulacion_pago(sender, instance, created, **kwargs):
    """
    Escucha anulación de PP: genera contra-asiento de reversión.
    """
    if instance.estado == EstadoPP.ANULADO:
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        if (ComprobanteContable.objects.filter(
                referencia_modulo='PRESUPUESTO_PAGO', referencia_id=instance.id).exists()
            and not ComprobanteContable.objects.filter(
                referencia_modulo='PRESUPUESTO_PAGO_REV', referencia_id=instance.id).exists()):
            MotorContabilidad.revertir_asiento_pago(
                empresa=instance.empresa,
                pago=instance,
            )


@receiver(post_save, sender=IngresoReconocido)
def procesar_anulacion_ingreso_reconocido(sender, instance, created, **kwargs):
    """
    Escucha anulación de IngresoReconocido: genera contra-asiento de reversión.
    Revierte el asiento CxC ↔ Ingreso generado al reconocer.
    """
    if instance.estado == IngresoReconocido.EstadoReconocimiento.ANULADO:
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        if (ComprobanteContable.objects.filter(
                referencia_modulo='PRESUPUESTO_INGRESO_REC', referencia_id=instance.id).exists()
            and not ComprobanteContable.objects.filter(
                referencia_modulo='PRESUPUESTO_INGRESO_REC_REV', referencia_id=instance.id).exists()):
            MotorContabilidad.revertir_ingreso_reconocido(
                empresa=instance.empresa,
                reconocimiento=instance,
            )


@receiver(post_save, sender=IngresoRecaudado)
def procesar_anulacion_ingreso_recaudado(sender, instance, created, **kwargs):
    """
    Escucha anulación de IngresoRecaudado: genera contra-asiento de reversión.
    Revierte el asiento Banco ↔ CxC generado al recaudar.
    """
    if instance.estado == IngresoRecaudado.EstadoRecaudo.ANULADO:
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        if (ComprobanteContable.objects.filter(
                referencia_modulo='PRESUPUESTO_INGRESO_RCA', referencia_id=instance.id).exists()
            and not ComprobanteContable.objects.filter(
                referencia_modulo='PRESUPUESTO_INGRESO_RCA_REV', referencia_id=instance.id).exists()):
            MotorContabilidad.revertir_ingreso_recaudado(
                empresa=instance.empresa,
                recaudo=instance,
            )


# ══════════════════════════════════════════════════════════════
# NÓMINA — Aportes patronales y Provisiones
# ══════════════════════════════════════════════════════════════

@receiver(post_save, sender=PeriodoNomina)
def procesar_aportes_patronales_nomina(sender, instance, created, **kwargs):
    """
    Al aprobar un periodo de nómina, genera el asiento de aportes patronales.
    """
    if instance.estado == 'aprobado':
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        if not ComprobanteContable.objects.filter(
            referencia_modulo='NOMINA_APORTES', referencia_id=instance.id
        ).exists():
            nominas = instance.nominas.all()
            if nominas.exists():
                MotorContabilidad.generar_asiento_aportes_patronales(
                    empresa=instance.empresa,
                    periodo=instance,
                    liquidaciones=nominas,
                )


@receiver(post_save, sender=PeriodoNomina)
def procesar_provisiones_nomina(sender, instance, created, **kwargs):
    """
    Al aprobar un periodo de nómina, genera el asiento de provisiones de prestaciones sociales.
    """
    if instance.estado == 'aprobado':
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        if not ComprobanteContable.objects.filter(
            referencia_modulo='NOMINA_PROVISIONES', referencia_id=instance.id
        ).exists():
            nominas = instance.nominas.all()
            if nominas.exists():
                MotorContabilidad.generar_asiento_provisiones(
                    empresa=instance.empresa,
                    periodo=instance,
                    liquidaciones=nominas,
                )


# ══════════════════════════════════════════════════════════════
# COMERCIAL — Facturación y Recaudo
# ══════════════════════════════════════════════════════════════

def _connect_comercial_signals():
    """
    Conecta señales del módulo comercial dinámicamente
    para evitar importaciones circulares.
    """
    try:
        from apps.comercial.models.factura import Factura, EstadoFactura
        from apps.comercial.models.recaudo import RecaudoComercial

        @receiver(post_save, sender=Factura)
        def procesar_contabilizacion_factura_comercial(sender, instance, created, **kwargs):
            """Al liquidar factura comercial, genera asiento CxC ↔ Ingreso."""
            if instance.estado == EstadoFactura.LIQUIDADA:
                from apps.contabilidad.infrastructure.models import ComprobanteContable
                if not ComprobanteContable.objects.filter(
                    referencia_modulo='COMERCIAL_FACTURA', referencia_id=instance.id
                ).exists():
                    MotorContabilidad.generar_asiento_factura_comercial(
                        empresa=instance.empresa,
                        factura=instance,
                    )

        @receiver(post_save, sender=RecaudoComercial)
        def procesar_contabilizacion_recaudo_comercial(sender, instance, created, **kwargs):
            """Al registrar recaudo, genera asiento Banco ↔ CxC."""
            from apps.contabilidad.infrastructure.models import ComprobanteContable
            if not ComprobanteContable.objects.filter(
                referencia_modulo='COMERCIAL_RECAUDO', referencia_id=instance.id
            ).exists():
                # Necesitamos la empresa del suscriptor o factura
                empresa = None
                if instance.factura:
                    empresa = instance.factura.empresa
                elif instance.suscriptor:
                    empresa = getattr(instance.suscriptor, 'empresa', None)
                if empresa:
                    MotorContabilidad.generar_asiento_recaudo_comercial(
                        empresa=empresa,
                        recaudo=instance,
                    )

    except (ImportError, Exception):
        # El módulo comercial puede no estar instalado
        pass


# ══════════════════════════════════════════════════════════════
# CONTRATACIÓN — Contingencias NICSP
# ══════════════════════════════════════════════════════════════

def _connect_contratacion_signals():
    """
    Conecta señales del módulo contratación dinámicamente.
    """
    try:
        from apps.contratacion.infrastructure.models.contrato_model import ContratoModel
        from apps.contratacion.infrastructure.models.liquidacion_model import LiquidacionModel

        @receiver(post_save, sender=ContratoModel)
        def procesar_contingencia_contrato(sender, instance, created, **kwargs):
            """Al perfeccionar un contrato, registra contingencia en cuentas de orden."""
            if instance.estado == 'EN_EJECUCION':
                from apps.contabilidad.infrastructure.models import ComprobanteContable
                if not ComprobanteContable.objects.filter(
                    referencia_modulo='CONTRATACION_CONTRATO', referencia_id=instance.id
                ).exists():
                    MotorContabilidad.registrar_contingencia_contrato(
                        empresa=instance.empresa,
                        contrato=instance,
                    )

        @receiver(post_save, sender=LiquidacionModel)
        def procesar_cierre_contingencia_liquidacion(sender, instance, created, **kwargs):
            """
            Al liquidar un contrato, cierra las cuentas de orden (contingencias).
            Genera contra-asiento que revierte 9105/9305 registrados al perfeccionar.
            """
            if created:
                from apps.contabilidad.infrastructure.models import ComprobanteContable
                contrato = instance.contrato
                # Solo revertir si existe contingencia original y no se ha revertido ya
                if (ComprobanteContable.objects.filter(
                        referencia_modulo='CONTRATACION_CONTRATO', referencia_id=contrato.id).exists()
                    and not ComprobanteContable.objects.filter(
                        referencia_modulo='CONTRATACION_CONTRATO_REV', referencia_id=contrato.id).exists()):
                    MotorContabilidad.revertir_contingencia_contrato(
                        empresa=contrato.empresa,
                        contrato=contrato,
                        liquidacion=instance,
                    )

    except (ImportError, Exception):
        # El módulo contratación puede no estar instalado
        pass


# Conectar señales de módulos opcionales
_connect_comercial_signals()
_connect_contratacion_signals()
