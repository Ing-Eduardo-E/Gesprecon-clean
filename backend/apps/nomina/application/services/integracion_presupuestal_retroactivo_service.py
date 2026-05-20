"""
Servicio de Integración Presupuestal para Retroactivos

Genera documentos presupuestales (CDP → RP → OP → PP → CE)
a partir de una simulación de retroactivo aprobada.

Flujo:
  APROBAR SIMULACIÓN → generar_documentos_retroactivo()
    TP1 — Servicios Personales (salarios + auxilios):
      1. Crear CDP TP1
      2. Crear RP vinculado al CDP TP1
      3. Certificar CDP TP1 + Expedir RP TP1
      4. Crear OP TP1  (auto-causar)
      5. Crear PP TP1  (auto-confirmar pago)

    TP2 — Aportes Patronales y Parafiscales (si hay valor > 0):
      6. Crear CDP TP2
      7. Crear RP vinculado al CDP TP2
      8. Certificar CDP TP2 + Expedir RP TP2
      9. Crear OP TP2  (auto-causar)
      10. Crear PP TP2 (auto-confirmar pago)

    11. Generar Comprobante de Egreso (vinculado a PP TP1)
    12. Vincular todos los documentos a la simulación

Usa ConfiguracionRubroNomina para mapear grupos de gasto → rubro presupuestal.
"""
import logging
from datetime import date
from decimal import Decimal

from apps.autenticacion.models import Usuario
from apps.nomina.infrastructure.models.configuracion_rubros import (
    ConfiguracionRubroNomina,
    GrupoGasto,
)
from apps.nomina.infrastructure.models.retroactivos import (
    DetalleRetroactivo,
    SimulacionRetroactivo,
)
from apps.presupuestal.domain.value_objects.estados_cdp import (
    FuenteFinanciacionCDP,
    SituacionFondosCDP,
    TipoOperacionCDP,
)
from apps.presupuestal.infrastructure.models import (
    CDPDetalle,
    CertificadoDisponibilidadPresupuestal,
    EstadoOP,
    EstadoPP,
    MedioPago,
    ObligacionPresupuestal,
    PagoPresupuestal,
    PPDetalleRubro,
    RegistroPresupuestal,
    RPDetalleCDP,
    RPDetalleRubro,
)
from apps.presupuestal.infrastructure.models.rp.rp_model import (
    TipoContratoRP,
)
from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

_MES_NOMBRE = {
    1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
    5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
    9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre',
}


class IntegracionPresupuestalRetroactivoService:
    """
    Genera documentos presupuestales para retroactivos salariales.

    Por cada simulación aprobada genera dos ciclos independientes:
      TP1 — CDP/RP/OP/PP para Servicios Personales (salarios + auxilios)
      TP2 — CDP/RP/OP/PP para Aportes Patronales y Parafiscales (si aplica)
    Más un Comprobante de Egreso vinculado al PP de TP1.
    """

    @transaction.atomic
    def generar_documentos_retroactivo(
        self,
        simulacion: SimulacionRetroactivo,
        usuario: Usuario,
        fecha_expedicion: date | None = None,
    ) -> dict:
        """
        Orquesta la generación completa de documentos presupuestales
        para un retroactivo aprobado.

        Args:
            simulacion: SimulacionRetroactivo en estado APROBADO o APLICADO
            usuario: Usuario que ejecuta la operación
            fecha_expedicion: Fecha para los documentos (default: hoy)

        Returns:
            dict con números de documentos generados y advertencias
        """
        advertencias: list = []
        empresa = simulacion.empresa
        fecha_expedicion = fecha_expedicion or date.today()
        vigencia = fecha_expedicion.year

        detalles = list(
            DetalleRetroactivo.objects.filter(simulacion=simulacion)
            .select_related('empleado', 'empleado__beneficiario')
        )

        if not detalles:
            raise ValueError(
                'La simulación no tiene detalles calculados. '
                'Ejecute la simulación primero.'
            )

        decreto_ref = simulacion.numero_decreto or 'S/N'
        concepto_base = (
            f'Retroactivo salarial - Decreto {decreto_ref} '
            f'({_MES_NOMBRE.get(simulacion.fecha_desde.month, simulacion.fecha_desde.month)}/{simulacion.fecha_desde.year} a '
            f'{_MES_NOMBRE.get(simulacion.fecha_hasta.month, simulacion.fecha_hasta.month)}/{simulacion.fecha_hasta.year})'
        )

        # ══ TP1: Servicios Personales ══
        tp1_result = self._generar_ciclo_tp1(
            empresa, vigencia, usuario, fecha_expedicion,
            concepto_base, detalles, advertencias,
        )
        cdp1 = tp1_result['cdp']
        rp1  = tp1_result['rp']
        op1  = tp1_result['op']
        pp1  = tp1_result['pp']

        # ══ TP2: Aportes Patronales ══
        cdp2 = rp2 = op2 = pp2 = None
        total_patronal = sum(d.total_aportes_patronales for d in detalles)
        if total_patronal > 0:
            try:
                tp2_result = self._generar_ciclo_tp2(
                    empresa, vigencia, usuario, fecha_expedicion,
                    concepto_base, detalles, advertencias,
                )
                cdp2 = tp2_result['cdp']
                rp2  = tp2_result['rp']
                op2  = tp2_result['op']
                pp2  = tp2_result['pp']
            except ValueError:
                pass  # advertencia ya fue agregada en _generar_ciclo_tp2
        else:
            advertencias.append('Total aportes patronales = 0; ciclo TP2 omitido.')

        # ══ Comprobante de Egreso (vinculado a PP TP1) ══
        # Usa savepoint propio para que un fallo no rompa la transacción principal.
        ce = None
        try:
            with transaction.atomic():
                ce = self._generar_comprobante_egreso(
                    empresa=empresa,
                    simulacion=simulacion,
                    detalles=detalles,
                    pp=pp1,
                    usuario=usuario,
                    fecha_expedicion=fecha_expedicion,
                    concepto=concepto_base,
                )
        except Exception as exc:
            advertencias.append(f'No se pudo generar Comprobante de Egreso: {exc}')
            logger.warning(
                'Error generando CE para retroactivo %s: %s',
                simulacion.id, exc, exc_info=True,
            )

        # ══ Vincular documentos a la simulación ══
        simulacion.cdp_retroactivo = cdp1
        simulacion.rp_retroactivo = rp1
        simulacion.op_retroactivo = op1
        simulacion.pp_retroactivo = pp1
        simulacion.cdp_patronal = cdp2
        simulacion.rp_patronal = rp2
        simulacion.op_patronal = op2
        simulacion.pp_patronal = pp2
        simulacion.ce_retroactivo = ce
        simulacion.estado = 'aplicado'
        simulacion.fecha_aplicacion = timezone.now()
        simulacion.save(update_fields=[
            'cdp_retroactivo_id', 'rp_retroactivo_id',
            'op_retroactivo_id', 'pp_retroactivo_id',
            'cdp_patronal_id', 'rp_patronal_id',
            'op_patronal_id', 'pp_patronal_id',
            'ce_retroactivo_id',
            'estado', 'fecha_aplicacion', 'updated_at',
        ])

        logger.info(
            'Retroactivo %s: TP1 CDP=%s RP=%s | TP2 CDP=%s RP=%s',
            simulacion.id,
            cdp1.numero_cdp, rp1.numero_rp,
            cdp2.numero_cdp if cdp2 else 'N/A',
            rp2.numero_rp if rp2 else 'N/A',
        )

        return {
            'cdp_numero': cdp1.numero_cdp,
            'rp_numero': rp1.numero_rp,
            'op_numero': op1.numero_op,
            'pp_numero': pp1.numero_pp,
            'cdp_patronal_numero': cdp2.numero_cdp if cdp2 else None,
            'rp_patronal_numero': rp2.numero_rp if rp2 else None,
            'op_patronal_numero': op2.numero_op if op2 else None,
            'pp_patronal_numero': pp2.numero_pp if pp2 else None,
            'ce_numero': str(ce.numero) if ce else None,
            'advertencias': advertencias,
        }

    # ══════════════════════════════════════════════
    #  CICLOS TP1 / TP2
    # ══════════════════════════════════════════════

    def _generar_ciclo_tp1(self, empresa, vigencia, usuario, fecha_expedicion,
                           concepto_base, detalles, advertencias) -> dict:
        """CDP+RP+OP+PP para Servicios Personales (TP1)."""
        grupos_valores = {
            GrupoGasto.SALARIOS: sum(
                d.diferencia_mensual * d.meses_retroactivo for d in detalles
            ),
            GrupoGasto.AUX_TRANSPORTE: sum(
                d.diferencia_auxilio_transporte for d in detalles
            ),
            GrupoGasto.SUB_ALIMENTACION: sum(
                d.diferencia_subsidio_alimentacion for d in detalles
            ),
        }
        detalles_rubro = self._construir_detalles_rubro(
            empresa, vigencia, grupos_valores, advertencias,
            tipo_operacion=TipoOperacionCDP.TP1_NOMINA,
        )
        if not detalles_rubro:
            raise ValueError('Sin rubros configurados para TP1 (Servicios Personales).')

        valor_total = sum(d['valor'] for d in detalles_rubro)
        # Si el retroactivo afecta a un solo empleado, incluir su nombre en TP1.
        if len(detalles) == 1:
            nombre_empleado = detalles[0].empleado.nombre_completo
            concepto = f'TP1 Serv.Personales - {nombre_empleado} - {concepto_base}'
        else:
            concepto = f'TP1 Serv.Personales - {concepto_base}'

        cdp = self._crear_cdp(empresa, vigencia, usuario, valor_total,
                              detalles_rubro, fecha_expedicion, concepto,
                              tipo_operacion=TipoOperacionCDP.TP1_NOMINA)
        rp = self._crear_rp(empresa, vigencia, usuario, cdp, valor_total,
                            detalles_rubro, fecha_expedicion, concepto)
        self._certificar_y_expedir(cdp, rp, advertencias)
        op = self._crear_op(empresa, vigencia, usuario, rp, valor_total,
                            fecha_expedicion, concepto)
        self._causar_op(op, advertencias)
        pp = self._crear_pp(empresa, vigencia, usuario, op, valor_total,
                            fecha_expedicion, concepto)
        self._confirmar_pp(pp, advertencias)
        return {'cdp': cdp, 'rp': rp, 'op': op, 'pp': pp}

    def _generar_ciclo_tp2(self, empresa, vigencia, usuario, fecha_expedicion,
                           concepto_base, detalles, advertencias) -> dict:
        """CDP+RP+OP+PP para Aportes Patronales y Parafiscales (TP2)."""
        grupos_valores = {
            GrupoGasto.SS_SALUD:   sum(d.aporte_salud_patronal for d in detalles),
            GrupoGasto.SS_PENSION: sum(d.aporte_pension_patronal for d in detalles),
            GrupoGasto.SS_ARL:     sum(d.aporte_arl for d in detalles),
            GrupoGasto.PARA_CAJA:  sum(d.aporte_caja for d in detalles),
            GrupoGasto.PARA_ICBF:  sum(d.aporte_icbf for d in detalles),
            GrupoGasto.PARA_SENA:  sum(d.aporte_sena for d in detalles),
            GrupoGasto.PARA_ESAP:  sum(d.aporte_esap for d in detalles),
            GrupoGasto.PARA_MEN:   sum(d.aporte_men for d in detalles),
        }
        detalles_rubro = self._construir_detalles_rubro(
            empresa, vigencia, grupos_valores, advertencias,
            tipo_operacion=TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA,
        )
        if not detalles_rubro:
            advertencias.append(
                'Sin rubros configurados para TP2 (Aportes Patronales); ciclo TP2 omitido.'
            )
            raise ValueError('Sin rubros TP2 configurados.')

        valor_total = sum(d['valor'] for d in detalles_rubro)
        concepto = f'TP2 Aportes Patronales - {concepto_base}'

        cdp = self._crear_cdp(empresa, vigencia, usuario, valor_total,
                              detalles_rubro, fecha_expedicion, concepto,
                              tipo_operacion=TipoOperacionCDP.TP2_CONTRIBUCIONES_NOMINA)
        rp = self._crear_rp(empresa, vigencia, usuario, cdp, valor_total,
                            detalles_rubro, fecha_expedicion, concepto)
        self._certificar_y_expedir(cdp, rp, advertencias)
        op = self._crear_op(empresa, vigencia, usuario, rp, valor_total,
                            fecha_expedicion, concepto)
        self._causar_op(op, advertencias)
        pp = self._crear_pp(empresa, vigencia, usuario, op, valor_total,
                            fecha_expedicion, concepto)
        self._confirmar_pp(pp, advertencias)
        return {'cdp': cdp, 'rp': rp, 'op': op, 'pp': pp}

    # ══════════════════════════════════════════════
    #  HELPERS DE ESTADO
    # ══════════════════════════════════════════════

    def _certificar_y_expedir(self, cdp, rp, advertencias):
        try:
            cdp.certificar(cdp.elaborado_por)
        except Exception as e:
            advertencias.append(f'CDP {cdp.numero_cdp}: no se pudo certificar: {e}')
            logger.warning('No se pudo certificar CDP %s: %s', cdp.numero_cdp, e)
        try:
            rp.expedir(rp.created_by)
        except Exception as e:
            advertencias.append(f'RP {rp.numero_rp}: no se pudo expedir: {e}')
            logger.warning('No se pudo expedir RP %s: %s', rp.numero_rp, e)

    def _causar_op(self, op, advertencias):
        try:
            op.causar(op.created_by)
        except Exception as e:
            advertencias.append(f'OP {op.numero_op} no se pudo causar: {e}')
            logger.warning('No se pudo causar OP %s: %s', op.numero_op, e)

    def _confirmar_pp(self, pp, advertencias):
        try:
            pp.confirmar_pago(pp.created_by)
        except Exception as e:
            advertencias.append(f'PP {pp.numero_pp} no se pudo confirmar: {e}')
            logger.warning('No se pudo confirmar PP %s: %s', pp.numero_pp, e)

    # ══════════════════════════════════════════════
    #  BUILDER DE DETALLES RUBRO
    # ══════════════════════════════════════════════

    def _construir_detalles_rubro(self, empresa, vigencia, grupos_valores: dict,
                                   advertencias: list, tipo_operacion) -> list:
        """Construye lista de detalles_rubro filtrando valores cero y rubros no configurados."""
        resultado = []
        for grupo, valor in grupos_valores.items():
            if valor <= 0:
                continue
            config = ConfiguracionRubroNomina.objects.filter(
                empresa=empresa,
                vigencia=vigencia,
                grupo=grupo,
                activo=True,
            ).select_related('rubro').first()
            if not config:
                advertencias.append(
                    f'Sin rubro configurado para {grupo} en vigencia {vigencia}. Grupo omitido.'
                )
                continue
            resultado.append({'rubro': config.rubro, 'valor': valor, 'centro_costos': ''})
        return resultado

    # ══════════════════════════════════════════════
    #  CREACIÓN DE DOCUMENTOS
    # ══════════════════════════════════════════════

    def _crear_cdp(self, empresa, vigencia, usuario, valor_total,
                   detalles_rubro, fecha_expedicion, concepto,
                   tipo_operacion=TipoOperacionCDP.TP1_NOMINA):
        """Crea un CDP para el retroactivo."""
        cdp = CertificadoDisponibilidadPresupuestal(
            empresa=empresa,
            vigencia_fiscal=vigencia,
            valor_total=valor_total,
            tipo_operacion=tipo_operacion,
            fecha_expedicion=fecha_expedicion,
            objeto_gasto=f'CDP {concepto}',
            dependencia_solicitante='Talento Humano',
            situacion_fondos=SituacionFondosCDP.APROPIACION,
            dias_vigencia_cdp=90,
            elaborado_por=usuario,
            created_by=usuario,
            observaciones=f'Generado automáticamente - {concepto}',
        )
        cdp.numero_cdp = cdp.generar_numero_cdp()
        cdp.save()

        for det in detalles_rubro:
            CDPDetalle.objects.create(
                cdp=cdp,
                rubro_presupuestal=det['rubro'],
                valor=det['valor'],
                porcentaje=Decimal('100.00'),
                fuente_financiacion=FuenteFinanciacionCDP.FF1_RECURSOS_PROPIOS,
                centro_costos=det.get('centro_costos', ''),
            )

        return cdp

    def _crear_rp(self, empresa, vigencia, usuario, cdp, valor_total,
                  detalles_rubro, fecha_expedicion, concepto):
        """Crea un RP vinculado al CDP del retroactivo."""
        rp = RegistroPresupuestal(
            empresa=empresa,
            vigencia_fiscal=vigencia,
            fecha_expedicion=fecha_expedicion,
            objeto_contrato=f'RP {concepto}',
            tipo_contrato=TipoContratoRP.NOMINA,
            tipo_compromiso='NO_CONTRACTUAL',
            valor_cdp_total=valor_total,
            valor_contrato=valor_total,
            valor_diferencia=Decimal('0.00'),
            es_nomina=True,
            tipo_pago='TP1',
            fuente_financiacion='FF1',
            created_by=usuario,
        )
        rp.numero_rp = rp.generar_numero_rp()
        rp.save()

        RPDetalleCDP.objects.create(
            rp=rp,
            cdp=cdp,
            valor_comprometido=valor_total,
            valor_disponible_cdp=cdp.disponible,
            created_by=usuario,
        )

        for det in detalles_rubro:
            RPDetalleRubro.objects.create(
                rp=rp,
                rubro_presupuestal=det['rubro'],
                valor=det['valor'],
                porcentaje=Decimal('100.00'),
                created_by=usuario,
            )

        return rp

    def _crear_op(self, empresa, vigencia, usuario, rp, valor_total,
                  fecha_expedicion, concepto):
        """Crea una OP vinculada al RP del retroactivo."""
        numero_op = self._generar_numero_op(empresa, vigencia)
        op = ObligacionPresupuestal.objects.create(
            rp=rp,
            empresa=empresa,
            vigencia_fiscal=vigencia,
            numero_op=numero_op,
            documento_tipo='RETROACTIVO',
            documento_numero=f'RETRO-{vigencia}',
            documento_fecha=fecha_expedicion,
            objeto_obligacion=f'OP {concepto}',
            valor_total=valor_total,
            estado=EstadoOP.ELABORADA,
            fecha_expedicion=fecha_expedicion,
            created_by=usuario,
        )
        op.crear_detalles_rubro(usuario=usuario, num_cuotas=1)
        return op

    def _crear_pp(self, empresa, vigencia, usuario, op, valor_total,
                  fecha_expedicion, concepto):
        """Crea un PP vinculado a la OP del retroactivo."""
        numero_pp = self._generar_numero_pp(empresa, vigencia)
        pp = PagoPresupuestal.objects.create(
            numero_pp=numero_pp,
            vigencia_fiscal=vigencia,
            empresa=empresa,
            op=op,
            valor_pago=valor_total,
            concepto_pago=f'PP {concepto}',
            medio_pago=MedioPago.TRANSFERENCIA,
            estado=EstadoPP.ELABORADO,
            fecha_expedicion=fecha_expedicion,
            created_by=usuario,
        )

        for det_op in op.detalles_rubro.all():
            PPDetalleRubro.objects.create(
                pp=pp,
                rubro_presupuestal=det_op.rubro_presupuestal,
                op_detalle_rubro=det_op,
                valor=det_op.valor,
                created_by=usuario,
            )

        return pp

    def _generar_comprobante_egreso(self, empresa, simulacion, detalles, pp,
                                    usuario, fecha_expedicion, concepto):
        """Genera un ComprobanteEgresoNomina con detalles por empleado."""
        from apps.contabilidad.infrastructure.models import (
            ComprobanteEgresoNomina,
            DetalleEgresoNomina,
            EstadoEgresoNomina,
        )

        # Dedup por FK: si la simulación ya tiene CE vinculado y no está anulado,
        # reutilizarlo. El fuzzy match por concepto__icontains(simulacion.id)
        # colisiona (id '2' matchea año '2025' en concepto) → CE de otra
        # simulación + detalles no creados + sim marcada 'aplicado' sin detalles.
        if simulacion.ce_retroactivo_id:
            existente = (
                ComprobanteEgresoNomina.objects
                .filter(id=simulacion.ce_retroactivo_id, empresa=empresa)
                .exclude(estado=EstadoEgresoNomina.ANULADO)
                .first()
            )
            if existente:
                return existente

        # Numero consecutivo
        ultimo = ComprobanteEgresoNomina.objects.filter(
            empresa=empresa,
        ).order_by('-numero').values_list('numero', flat=True).first()
        numero = (ultimo or 0) + 1

        egreso = ComprobanteEgresoNomina.objects.create(
            empresa=empresa,
            pago_presupuestal=pp,
            numero=numero,
            fecha=fecha_expedicion,
            concepto=f'CE Retroactivo #{simulacion.id} - {concepto}',
            estado=EstadoEgresoNomina.APROBADO,
            creado_por=usuario,
        )

        total_dev = Decimal('0.00')
        total_ded = Decimal('0.00')
        detalles_ce = []

        for det in detalles:
            beneficiario = getattr(det.empleado, 'beneficiario', None)
            if not beneficiario:
                logger.warning(
                    'Empleado %s sin beneficiario, omitiendo en egreso retroactivo',
                    det.empleado,
                )
                continue

            # Monto neto a pagar al empleado
            valor_dev = det.total_retroactivo
            if valor_dev > 0:
                detalles_ce.append(DetalleEgresoNomina(
                    egreso=egreso,
                    beneficiario=beneficiario,
                    tipo_concepto=DetalleEgresoNomina.TipoConcepto.DEVENGADO,
                    concepto=f'Retroactivo salarial {det.empleado}',
                    valor=valor_dev,
                ))
                total_dev += valor_dev

            # Deducciones (SS empleado)
            valor_ded = det.diferencia_seguridad_social
            if valor_ded > 0:
                detalles_ce.append(DetalleEgresoNomina(
                    egreso=egreso,
                    beneficiario=beneficiario,
                    tipo_concepto=DetalleEgresoNomina.TipoConcepto.DEDUCCION,
                    concepto=f'Aportes SS retroactivo {det.empleado}',
                    valor=valor_ded,
                ))
                total_ded += valor_ded

        if detalles_ce:
            DetalleEgresoNomina.objects.bulk_create(detalles_ce)

        egreso.total_devengados = total_dev
        egreso.total_deducciones = total_ded
        egreso.total_neto = total_dev - total_ded
        egreso.save(update_fields=[
            'total_devengados', 'total_deducciones', 'total_neto', 'updated_at',
        ])

        logger.info(
            'ComprobanteEgresoNomina %d generado para retroactivo %s: neto=%s',
            egreso.numero, simulacion.id, egreso.total_neto,
        )
        return egreso

    # ══════════════════════════════════════════════
    #  GENERADORES DE NÚMEROS
    # ══════════════════════════════════════════════

    @staticmethod
    def _generar_numero_op(empresa, vigencia: int) -> str:
        ultimo = ObligacionPresupuestal.objects.filter(
            empresa=empresa, vigencia_fiscal=vigencia,
        ).order_by('-id').first()
        numero = 1
        if ultimo:
            try:
                numero = int(ultimo.numero_op.split('-')[-1]) + 1
            except (ValueError, IndexError):
                pass
        return f"OP-{vigencia}-{numero:04d}"

    @staticmethod
    def _generar_numero_pp(empresa, vigencia: int) -> str:
        ultimo = PagoPresupuestal.objects.filter(
            empresa=empresa, vigencia_fiscal=vigencia,
        ).order_by('-id').first()
        numero = 1
        if ultimo:
            try:
                numero = int(ultimo.numero_pp.split('-')[-1]) + 1
            except (ValueError, IndexError):
                pass
        return f"PP-{vigencia}-{numero:04d}"
