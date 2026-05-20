from decimal import Decimal
from apps.comun.utils.money import m2
from datetime import timedelta

from django.db.models import Sum, Count, Q, F, Case, When, DecimalField
from django.db.models.functions import TruncMonth, ExtractMonth
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal
from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal
from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.infrastructure.models.ingresos.ingreso_proyectado_model import IngresoProyectado
from apps.presupuestal.infrastructure.models.ingresos.ingreso_reconocido_model import IngresoReconocido
from apps.presupuestal.infrastructure.models.ingresos.ingreso_recaudado_model import IngresoRecaudado
from apps.presupuestal.infrastructure.models.reservas.reserva_model import ReservaPresupuestal

MESES = ['ENE', 'FEB', 'MAR', 'ABR', 'MAY', 'JUN', 'JUL', 'AGO', 'SEP', 'OCT', 'NOV', 'DIC']


def _get_empresa_y_vigencia(request):
    """Helper para obtener empresa y vigencia validados del request."""
    empresa = getattr(request.user, 'empresa', None)
    if not empresa:
        return None, None, Response({'error': 'Usuario sin empresa asignada'}, status=400)

    vigencia = request.query_params.get('vigencia')
    if not vigencia and empresa.vigencia_actual:
        vigencia = empresa.vigencia_actual.anio
    if not vigencia:
        from apps.comun.utils.empresa_context import get_vigencia_activa
        vigencia = get_vigencia_activa(request)
    if not vigencia:
        from apps.comun.models import VigenciaFiscal
        vig = VigenciaFiscal.objects.filter(empresa=empresa).order_by('-anio').first()
        vigencia = vig.anio if vig else None
    if not vigencia:
        return None, None, Response({'error': 'No hay vigencias fiscales configuradas'}, status=400)

    try:
        vigencia = int(vigencia)
    except (ValueError, TypeError):
        return None, None, Response({'error': 'Vigencia debe ser un año válido'}, status=400)

    return empresa, vigencia, None


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def ejecucion_mensual(request):
    """
    Devuelve la ejecucion presupuestal mensual agrupada por mes.
    Retorna valores de CDPs, RPs y OPs expedidos/causados por mes.
    """
    empresa, vigencia, error = _get_empresa_y_vigencia(request)
    if error:
        return error

    # CDPs certificados/expedidos por mes de fecha_expedicion
    cdp_por_mes = dict(
        CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia,
            fecha_expedicion__isnull=False,
        ).exclude(
            estado='ANULADO'
        ).annotate(
            mes=ExtractMonth('fecha_expedicion')
        ).values('mes').annotate(
            total=Sum('valor_total')
        ).values_list('mes', 'total')
    )

    # RPs expedidos por mes de fecha_expedicion
    rp_por_mes = dict(
        RegistroPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia,
            fecha_expedicion__isnull=False,
        ).exclude(
            estado='ANULADO'
        ).annotate(
            mes=ExtractMonth('fecha_expedicion')
        ).values('mes').annotate(
            total=Sum('valor_contrato')
        ).values_list('mes', 'total')
    )

    # OPs causadas por mes de fecha_elaboracion
    op_por_mes = dict(
        ObligacionPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia,
        ).exclude(
            estado='ANULADA'
        ).annotate(
            mes=ExtractMonth('fecha_elaboracion')
        ).values('mes').annotate(
            total=Sum('valor_total')
        ).values_list('mes', 'total')
    )

    # Construir respuesta con los 12 meses
    result = []
    for i in range(1, 13):
        result.append({
            'month': MESES[i - 1],
            'cdp': m2(cdp_por_mes.get(i, 0) or 0),
            'rp': m2(rp_por_mes.get(i, 0) or 0),
            'op': m2(op_por_mes.get(i, 0) or 0),
        })

    return Response(result)


# ── Nuevas vistas del Dashboard Presupuestal ──────────────────────────────


def _safe_percent(part, total):
    """Calcula porcentaje con protección contra división por cero."""
    if not total or total == 0:
        return 0.0
    return round(float(part) / float(total) * 100, 2)


def _determinar_tipo_gasto_rubro(codigo_completo: str) -> str:
    """Determina el tipo de gasto según el código del rubro."""
    if codigo_completo.startswith('2.3'):
        return 'SERVICIO_DEUDA'
    elif codigo_completo.startswith('2.2') or codigo_completo.startswith('23'):
        return 'INVERSION'
    return 'FUNCIONAMIENTO'


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def resumen_presupuestal(request):
    """
    GET /presupuestal/dashboard/resumen/
    Retorna resumen consolidado del presupuesto: gastos, ingresos y reservas.
    """
    empresa, vigencia, error = _get_empresa_y_vigencia(request)
    if error:
        return error

    # ── Gastos ──
    rubros_gastos = RubroPresupuestal.objects.filter(
        empresa=empresa, vigencia=vigencia,
        tipo_presupuesto='GASTO', tipo='C', activo=True,
    )
    gastos_agg = rubros_gastos.aggregate(
        presupuesto_inicial=Sum('presupuesto_inicial'),
        presupuesto_definitivo=Sum('presupuesto_actual'),
        ejecutado=Sum('ejecutado'),
        disponible=Sum('disponible'),
    )
    pres_inicial_gastos = float(gastos_agg['presupuesto_inicial'] or 0)
    pres_definitivo_gastos = float(gastos_agg['presupuesto_definitivo'] or 0)
    ejecutado_gastos = float(gastos_agg['ejecutado'] or 0)
    disponible_gastos = float(gastos_agg['disponible'] or 0)
    modificaciones_gastos = pres_definitivo_gastos - pres_inicial_gastos

    cdps_valor = float(
        CertificadoDisponibilidadPresupuestal.objects.filter(
            empresa=empresa, vigencia_fiscal=vigencia,
        ).exclude(estado='ANULADO').aggregate(t=Sum('valor_total'))['t'] or 0
    )
    rps_valor = float(
        RegistroPresupuestal.objects.filter(
            empresa=empresa, vigencia_fiscal=vigencia,
        ).exclude(estado='ANULADO').aggregate(t=Sum('valor_contrato'))['t'] or 0
    )
    ops_valor = float(
        ObligacionPresupuestal.objects.filter(
            empresa=empresa, vigencia_fiscal=vigencia,
        ).exclude(estado='ANULADA').aggregate(t=Sum('valor_total'))['t'] or 0
    )
    pps_valor = float(
        PagoPresupuestal.objects.filter(
            empresa=empresa, vigencia_fiscal=vigencia, estado='PAGADO',
        ).aggregate(t=Sum('valor_pago'))['t'] or 0
    )

    # ── Ingresos ──
    rubros_ingresos = RubroPresupuestal.objects.filter(
        empresa=empresa, vigencia=vigencia,
        tipo_presupuesto='INGRESO', tipo='C', activo=True,
    )
    ingresos_agg = rubros_ingresos.aggregate(
        presupuesto_inicial=Sum('presupuesto_inicial'),
        presupuesto_definitivo=Sum('presupuesto_actual'),
    )
    pres_inicial_ingresos = float(ingresos_agg['presupuesto_inicial'] or 0)
    pres_definitivo_ingresos = float(ingresos_agg['presupuesto_definitivo'] or 0)
    modificaciones_ingresos = pres_definitivo_ingresos - pres_inicial_ingresos

    from apps.comun.models import VigenciaFiscal
    vig_obj = VigenciaFiscal.objects.filter(empresa=empresa, anio=vigencia).first()

    reconocidos = 0.0
    recaudados = 0.0
    if vig_obj:
        reconocidos = float(
            IngresoReconocido.objects.filter(
                empresa=empresa, vigencia=vig_obj,
            ).exclude(estado='ANULADO').aggregate(t=Sum('valor_reconocido'))['t'] or 0
        )
        recaudados = float(
            IngresoRecaudado.objects.filter(
                empresa=empresa, vigencia=vig_obj,
            ).exclude(estado='ANULADO').aggregate(t=Sum('valor_recaudado'))['t'] or 0
        )

    # ── Reservas ──
    reservas_qs = ReservaPresupuestal.objects.filter(empresa=empresa)
    if vig_obj:
        reservas_qs = reservas_qs.filter(vigencia_origen=vig_obj)

    reservas_agg = reservas_qs.aggregate(
        total_reservas=Sum(
            Case(When(tipo_reserva='RESERVA', then='valor_constituido'),
                 default=Decimal('0'), output_field=DecimalField())
        ),
        total_cuentas=Sum(
            Case(When(tipo_reserva='CUENTA_PAGAR', then='valor_constituido'),
                 default=Decimal('0'), output_field=DecimalField())
        ),
        ejecutadas=Sum('valor_ejecutado'),
    )
    total_reservas = float(reservas_agg['total_reservas'] or 0)
    total_cuentas = float(reservas_agg['total_cuentas'] or 0)
    reservas_ejecutadas = float(reservas_agg['ejecutadas'] or 0)
    reservas_pendientes = (total_reservas + total_cuentas) - reservas_ejecutadas

    # ── Integración contable automática (OP/PP) ──
    comprobantes_contables = {
        'total_comprobantes': 0,
        'total_valor_debito': 0.0,
        'total_valor_credito': 0.0,
        'obligaciones_causadas_contabilizadas': 0,
        'pagos_contabilizados': 0,
    }
    try:
        from apps.contabilidad.infrastructure.models.comprobante_model import ComprobanteContable

        comp_qs = ComprobanteContable.objects.filter(
            empresa=empresa,
            referencia_modulo__in=['OBLIGACION', 'PAGO'],
        )
        if vigencia:
            comp_qs = comp_qs.filter(vigencia=vigencia)

        comp_agg = comp_qs.aggregate(
            total=Count('id'),
            ops=Count('id', filter=Q(referencia_modulo='OBLIGACION')),
            pps=Count('id', filter=Q(referencia_modulo='PAGO')),
            debito=Sum('asientos__debito'),
            credito=Sum('asientos__credito'),
        )

        comprobantes_contables = {
            'total_comprobantes': comp_agg['total'] or 0,
            'total_valor_debito': m2(comp_agg['debito'] or 0),
            'total_valor_credito': m2(comp_agg['credito'] or 0),
            'obligaciones_causadas_contabilizadas': comp_agg['ops'] or 0,
            'pagos_contabilizados': comp_agg['pps'] or 0,
        }
    except Exception:
        # Mantener dashboard disponible aunque contabilidad no esté configurada
        pass

    vigencia_info = {
        'estado': vig_obj.estado if vig_obj else 'DESCONOCIDA',
        'fecha_cierre': vig_obj.fecha_cierre.isoformat() if vig_obj and vig_obj.fecha_cierre else None,
        'tiene_reservas': bool(vig_obj.tiene_reservas) if vig_obj else False,
        'tiene_cuentas_pagar': bool(vig_obj.tiene_cuentas_pagar) if vig_obj else False,
    }

    return Response({
        'vigencia': vigencia,
        'gastos': {
            'presupuesto_inicial': pres_inicial_gastos,
            'modificaciones': modificaciones_gastos,
            'presupuesto_definitivo': pres_definitivo_gastos,
            'cdps_expedidos': cdps_valor,
            'rps_expedidos': rps_valor,
            'obligaciones_causadas': ops_valor,
            'pagos_realizados': pps_valor,
            'disponible': disponible_gastos,
            'porcentaje_ejecucion_compromisos': _safe_percent(rps_valor, pres_definitivo_gastos),
            'porcentaje_ejecucion_obligaciones': _safe_percent(ops_valor, pres_definitivo_gastos),
            'porcentaje_ejecucion_pagos': _safe_percent(pps_valor, pres_definitivo_gastos),
        },
        'ingresos': {
            'presupuesto_inicial': pres_inicial_ingresos,
            'modificaciones': modificaciones_ingresos,
            'presupuesto_definitivo': pres_definitivo_ingresos,
            'reconocidos': reconocidos,
            'recaudados': recaudados,
            'porcentaje_reconocimiento': _safe_percent(reconocidos, pres_definitivo_ingresos),
            'porcentaje_recaudo': _safe_percent(recaudados, pres_definitivo_ingresos),
        },
        'reservas': {
            'total_reservas': total_reservas,
            'total_cuentas_por_pagar': total_cuentas,
            'ejecutadas': reservas_ejecutadas,
            'pendientes': reservas_pendientes,
        },
        'cierre_vigencia': vigencia_info,
        'contable': comprobantes_contables,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def ejecucion_por_tipo_gasto(request):
    """
    GET /presupuestal/dashboard/ejecucion-tipo-gasto/
    Desglosa ejecución por FUNCIONAMIENTO, INVERSION, SERVICIO_DEUDA.
    """
    empresa, vigencia, error = _get_empresa_y_vigencia(request)
    if error:
        return error

    rubros = RubroPresupuestal.objects.filter(
        empresa=empresa, vigencia=vigencia,
        tipo_presupuesto='GASTO', tipo='C', activo=True,
    ).values('id', 'codigo_completo', 'presupuesto_actual', 'ejecutado', 'disponible')

    tipos = {}  # tipo -> {apropiacion, comprometido, disponible}
    rubro_tipo_map = {}  # rubro_id -> tipo_gasto

    for r in rubros:
        tipo = _determinar_tipo_gasto_rubro(r['codigo_completo'])
        rubro_tipo_map[r['id']] = tipo
        if tipo not in tipos:
            tipos[tipo] = {'apropiacion': 0, 'comprometido': 0, 'obligado': 0, 'pagado': 0, 'disponible': 0}
        tipos[tipo]['apropiacion'] += float(r['presupuesto_actual'] or 0)
        tipos[tipo]['comprometido'] += float(r['ejecutado'] or 0)
        tipos[tipo]['disponible'] += float(r['disponible'] or 0)

    # Agregar OPs y PPs por tipo de gasto a través de los rubros del RP
    from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal as CDP_M
    ops = ObligacionPresupuestal.objects.filter(
        empresa=empresa, vigencia_fiscal=vigencia,
    ).exclude(estado='ANULADA').select_related('rp')

    for op in ops:
        # Intentar determinar tipo por el rubro del RP
        rp = op.rp
        rp_rubros = rp.detalles.all().select_related('rubro_presupuestal') if hasattr(rp, 'detalles') else []
        tipo = 'FUNCIONAMIENTO'
        for det in rp_rubros:
            if det.rubro_presupuestal:
                tipo = _determinar_tipo_gasto_rubro(det.rubro_presupuestal.codigo_completo)
                break
        if tipo not in tipos:
            tipos[tipo] = {'apropiacion': 0, 'comprometido': 0, 'obligado': 0, 'pagado': 0, 'disponible': 0}
        tipos[tipo]['obligado'] += float(op.valor_total or 0)

    pps = PagoPresupuestal.objects.filter(
        empresa=empresa, vigencia_fiscal=vigencia, estado='PAGADO',
    ).select_related('op__rp')

    for pp in pps:
        tipo = 'FUNCIONAMIENTO'
        if pp.op and pp.op.rp:
            rp_rubros = pp.op.rp.detalles.all().select_related('rubro_presupuestal') if hasattr(pp.op.rp, 'detalles') else []
            for det in rp_rubros:
                if det.rubro_presupuestal:
                    tipo = _determinar_tipo_gasto_rubro(det.rubro_presupuestal.codigo_completo)
                    break
        if tipo not in tipos:
            tipos[tipo] = {'apropiacion': 0, 'comprometido': 0, 'obligado': 0, 'pagado': 0, 'disponible': 0}
        tipos[tipo]['pagado'] += float(pp.valor_pago or 0)

    TIPO_LABELS = {
        'FUNCIONAMIENTO': 'FUNCIONAMIENTO',
        'INVERSION': 'INVERSIÓN',
        'SERVICIO_DEUDA': 'SERVICIO DE LA DEUDA',
    }

    por_tipo = []
    for tipo_key in ['FUNCIONAMIENTO', 'INVERSION', 'SERVICIO_DEUDA']:
        data = tipos.get(tipo_key, {'apropiacion': 0, 'comprometido': 0, 'obligado': 0, 'pagado': 0, 'disponible': 0})
        por_tipo.append({
            'tipo': TIPO_LABELS.get(tipo_key, tipo_key),
            'apropiacion': data['apropiacion'],
            'comprometido': data['comprometido'],
            'obligado': data['obligado'],
            'pagado': data['pagado'],
            'disponible': data['disponible'],
            'porcentaje': _safe_percent(data['comprometido'], data['apropiacion']),
        })

    return Response({'por_tipo': por_tipo})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def top_rubros_ejecucion(request):
    """
    GET /presupuestal/dashboard/top-rubros/
    Retorna top N rubros por porcentaje de ejecución.
    """
    empresa, vigencia, error = _get_empresa_y_vigencia(request)
    if error:
        return error

    limit = int(request.query_params.get('limit', 10))
    limit = min(max(limit, 1), 50)  # Clamp entre 1 y 50

    rubros = RubroPresupuestal.objects.filter(
        empresa=empresa, vigencia=vigencia,
        tipo_presupuesto='GASTO', tipo='C', activo=True,
        presupuesto_actual__gt=0,
    ).order_by('-ejecutado')[:limit]

    top_rubros = []
    for r in rubros:
        apropiacion = float(r.presupuesto_actual or 0)
        ejecutado = float(r.ejecutado or 0)
        top_rubros.append({
            'codigo': r.codigo_completo,
            'nombre': r.nombre_cuenta,
            'apropiacion': apropiacion,
            'ejecutado': ejecutado,
            'disponible': m2(r.disponible or 0),
            'porcentaje': _safe_percent(ejecutado, apropiacion),
        })

    # Ordenar por porcentaje descendente
    top_rubros.sort(key=lambda x: x['porcentaje'], reverse=True)

    return Response({'top_rubros': top_rubros[:limit]})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def alertas_presupuestales(request):
    """
    GET /presupuestal/dashboard/alertas/
    Retorna alertas presupuestales activas.
    """
    empresa, vigencia, error = _get_empresa_y_vigencia(request)
    if error:
        return error

    alertas = []

    # 1. Rubros agotados (disponible = 0 con apropiación > 0)
    rubros_agotados = RubroPresupuestal.objects.filter(
        empresa=empresa, vigencia=vigencia,
        tipo_presupuesto='GASTO', tipo='C', activo=True,
        presupuesto_actual__gt=0, disponible__lte=0,
    ).count()

    if rubros_agotados > 0:
        alertas.append({
            'tipo': 'RUBRO_AGOTADO',
            'nivel': 'critico',
            'mensaje': f'{rubros_agotados} rubro(s) con disponibilidad agotada',
            'cantidad': rubros_agotados,
        })

    # 2. Rubros con menos del 10% disponible
    rubros_qs = RubroPresupuestal.objects.filter(
        empresa=empresa, vigencia=vigencia,
        tipo_presupuesto='GASTO', tipo='C', activo=True,
        presupuesto_actual__gt=0, disponible__gt=0,
    )
    rubros_bajos = 0
    for r in rubros_qs:
        pct = float(r.disponible) / float(r.presupuesto_actual) * 100 if r.presupuesto_actual else 100
        if pct <= 10:
            rubros_bajos += 1

    if rubros_bajos > 0:
        alertas.append({
            'tipo': 'RUBRO_BAJO',
            'nivel': 'advertencia',
            'mensaje': f'{rubros_bajos} rubro(s) con menos del 10% de disponibilidad',
            'cantidad': rubros_bajos,
        })

    # 3. CDPs certificados sin RP por más de 30 días
    hace_30_dias = timezone.now().date() - timedelta(days=30)
    cdps_sin_rp = CertificadoDisponibilidadPresupuestal.objects.filter(
        empresa=empresa, vigencia_fiscal=vigencia,
        estado='CERTIFICADO',
        fecha_expedicion__isnull=False,
        fecha_expedicion__lte=hace_30_dias,
    ).count()

    if cdps_sin_rp > 0:
        alertas.append({
            'tipo': 'CDP_POR_VENCER',
            'nivel': 'info',
            'mensaje': f'{cdps_sin_rp} CDP(s) certificados sin RP por más de 30 días',
            'cantidad': cdps_sin_rp,
        })

    # 4. Validar límites de reservas (Art. 78)
    from apps.comun.models import VigenciaFiscal
    vig_obj = VigenciaFiscal.objects.filter(empresa=empresa, anio=vigencia).first()
    if vig_obj:
        reservas_func = float(
            ReservaPresupuestal.objects.filter(
                empresa=empresa, vigencia_origen=vig_obj,
                tipo_reserva='RESERVA', tipo_gasto='FUNCIONAMIENTO',
            ).aggregate(t=Sum('valor_constituido'))['t'] or 0
        )
        pres_func = float(
            RubroPresupuestal.objects.filter(
                empresa=empresa, vigencia=vigencia,
                tipo_presupuesto='GASTO', tipo='C', activo=True,
                codigo_completo__startswith='2.1',
            ).aggregate(t=Sum('presupuesto_actual'))['t'] or 0
        )
        if pres_func > 0:
            pct_reservas = (reservas_func / pres_func) * 100
            if pct_reservas > 1.5:  # Alerta cuando supera 1.5% (límite es 2%)
                alertas.append({
                    'tipo': 'RESERVA_LIMITE',
                    'nivel': 'advertencia',
                    'mensaje': f'Reservas de funcionamiento al {pct_reservas:.1f}% del límite Art. 78 (máx 2%)',
                    'porcentaje': round(pct_reservas, 1),
                })

    # 5. OPs elaboradas pendientes de causar
    ops_pendientes = ObligacionPresupuestal.objects.filter(
        empresa=empresa, vigencia_fiscal=vigencia,
        estado='ELABORADA',
    ).count()

    if ops_pendientes > 0:
        alertas.append({
            'tipo': 'OP_PENDIENTE',
            'nivel': 'info',
            'mensaje': f'{ops_pendientes} obligación(es) pendiente(s) de causación',
            'cantidad': ops_pendientes,
        })

    # Si no hay alertas
    if not alertas:
        alertas.append({
            'tipo': 'SIN_ALERTAS',
            'nivel': 'info',
            'mensaje': 'No hay alertas presupuestales pendientes',
        })

    return Response({'alertas': alertas})
