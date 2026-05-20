"""
Servicio para generar ComprobantePagoPILA a partir de un PeriodoNomina.
"""
import logging
from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from apps.contabilidad.infrastructure.models import (
    ComprobantePagoPILA,
    DetalleEmpleadoPILA,
    EstadoPILA,
)

logger = logging.getLogger(__name__)


class GeneradorComprobantePILA:
    """Genera un ComprobantePagoPILA a partir de un PeriodoNomina ya aprobado."""

    @staticmethod
    @transaction.atomic
    def generar(periodo_nomina, usuario, pago_presupuestal=None):
        """
        Crea el comprobante PILA cabecera + detalles por empleado.

        Args:
            periodo_nomina: PeriodoNomina en estado APROBADO o PAGADO
            usuario: Usuario que genera el comprobante
            pago_presupuestal: PagoPresupuestal opcional para vincular

        Returns:
            ComprobantePagoPILA creado
        """
        from apps.nomina.infrastructure.models.nomina import NominaEmpleado

        empresa = periodo_nomina.empresa

        # Check for existing non-anulado
        existente = ComprobantePagoPILA.objects.filter(
            periodo_nomina=periodo_nomina,
        ).exclude(estado=EstadoPILA.ANULADO).first()
        if existente:
            logger.info('ComprobantePagoPILA ya existe para periodo %s', periodo_nomina.codigo)
            return existente

        # Numero consecutivo
        ultimo = ComprobantePagoPILA.objects.filter(
            empresa=empresa,
        ).order_by('-numero').values_list('numero', flat=True).first()
        numero = (ultimo or 0) + 1

        comprobante = ComprobantePagoPILA.objects.create(
            empresa=empresa,
            periodo_nomina=periodo_nomina,
            pago_presupuestal=pago_presupuestal,
            numero=numero,
            fecha_liquidacion=timezone.localdate(),
            periodo_cotizacion=f'{periodo_nomina.anio}-{periodo_nomina.mes:02d}',
            estado=EstadoPILA.LIQUIDADO,
            creado_por=usuario,
        )

        nominas = NominaEmpleado.objects.filter(
            periodo=periodo_nomina,
        ).exclude(estado=NominaEmpleado.EstadoNomina.ANULADO).select_related(
            'empleado__beneficiario',
        )

        totals = {
            'salud': Decimal('0.00'),
            'pension': Decimal('0.00'),
            'arl': Decimal('0.00'),
            'parafiscales': Decimal('0.00'),
        }

        detalles = []
        for nom in nominas:
            # Get beneficiario from empleado
            beneficiario = getattr(nom.empleado, 'beneficiario', None)
            if not beneficiario:
                logger.warning('Empleado %s sin beneficiario, omitiendo en PILA', nom.empleado)
                continue

            salud_total = nom.deduccion_salud + nom.aporte_salud_patronal
            pension_total = (
                nom.deduccion_pension + nom.aporte_pension_patronal
                + nom.deduccion_fsp_solidaridad + nom.deduccion_fsp_subsistencia
            )
            arl_total = nom.aporte_arl
            parafiscales_total = (
                nom.aporte_caja_compensacion + nom.aporte_icbf
                + nom.aporte_sena + nom.aporte_esap + nom.aporte_men
            )

            total_emp = salud_total + pension_total + arl_total + parafiscales_total

            detalles.append(DetalleEmpleadoPILA(
                comprobante=comprobante,
                nomina_empleado=nom,
                beneficiario=beneficiario,
                ibc_salud=nom.ibc_salud,
                ibc_pension=nom.ibc_pension,
                ibc_arl=nom.ibc_arl,
                aporte_salud_empleado=nom.deduccion_salud,
                aporte_salud_patronal=nom.aporte_salud_patronal,
                aporte_pension_empleado=nom.deduccion_pension,
                aporte_pension_patronal=nom.aporte_pension_patronal,
                aporte_arl=nom.aporte_arl,
                aporte_caja=nom.aporte_caja_compensacion,
                aporte_icbf=nom.aporte_icbf,
                aporte_sena=nom.aporte_sena,
                aporte_esap=nom.aporte_esap,
                aporte_men=nom.aporte_men,
                fondo_solidaridad=nom.deduccion_fsp_solidaridad,
                fondo_subsistencia=nom.deduccion_fsp_subsistencia,
                total_empleado=total_emp,
            ))

            totals['salud'] += salud_total
            totals['pension'] += pension_total
            totals['arl'] += arl_total
            totals['parafiscales'] += parafiscales_total

        if detalles:
            DetalleEmpleadoPILA.objects.bulk_create(detalles)
        else:
            logger.warning('ComprobantePagoPILA %d sin detalles (0 empleados con beneficiario)', numero)

        comprobante.total_aportes_salud = totals['salud']
        comprobante.total_aportes_pension = totals['pension']
        comprobante.total_aportes_arl = totals['arl']
        comprobante.total_parafiscales = totals['parafiscales']
        comprobante.total_general = sum(totals.values())
        comprobante.save(update_fields=[
            'total_aportes_salud', 'total_aportes_pension',
            'total_aportes_arl', 'total_parafiscales',
            'total_general', 'updated_at',
        ])

        # ── Vincular al asiento contable NOMINA_APORTES ya creado por signal ──
        from apps.contabilidad.infrastructure.models import ComprobanteContable
        cc_aportes = ComprobanteContable.objects.filter(
            referencia_modulo='NOMINA_APORTES',
            referencia_id=periodo_nomina.id,
        ).first()
        if cc_aportes and not comprobante.comprobante_contable_id:
            comprobante.comprobante_contable = cc_aportes
            comprobante.save(update_fields=['comprobante_contable'])

        logger.info(
            'ComprobantePagoPILA %d generado para periodo %s: total=%s',
            comprobante.numero, periodo_nomina.codigo, comprobante.total_general,
        )
        return comprobante
