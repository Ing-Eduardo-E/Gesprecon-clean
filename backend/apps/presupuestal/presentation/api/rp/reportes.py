"""
Reportes específicos para RP (Registros Presupuestales)
"""

from decimal import Decimal
from django.db.models import Sum, Count, Q
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.comun.utils.empresa_context import get_user_empresa, get_vigencia_activa
from apps.presupuestal.infrastructure.models.rp import (
    RegistroPresupuestal,
    CronogramaPago,
)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def reporte_rps_por_estado(request):
    """
    Reporte: RPs agrupados por estado

    Muestra cantidad y valor de RPs en cada estado
    """
    user_empresa = get_user_empresa(request)
    vigencia = request.query_params.get('vigencia', get_vigencia_activa(request))

    rps = RegistroPresupuestal.objects.filter(
        empresa=user_empresa,
        vigencia_fiscal=vigencia
    )

    reporte = {}
    estados = ['BORRADOR', 'EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO', 'ANULADO']

    for estado in estados:
        rps_estado = rps.filter(estado=estado)
        count = rps_estado.count()
        valor = rps_estado.aggregate(Sum('valor_contrato'))['valor_contrato__sum'] or Decimal('0')

        reporte[estado] = {
            'cantidad': count,
            'valor_total': str(valor),
            'promedio': str(valor / count) if count > 0 else '0.00'
        }

    return Response({
        'vigencia': vigencia,
        'empresa_id': user_empresa.id,
        'fecha_reporte': timezone.now().isoformat(),
        'reporte': reporte
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def reporte_rps_por_tipo_contrato(request):
    """
    Reporte: RPs agrupados por tipo de contrato
    """
    user_empresa = get_user_empresa(request)
    vigencia = request.query_params.get('vigencia', get_vigencia_activa(request))

    rps = RegistroPresupuestal.objects.filter(
        empresa=user_empresa,
        vigencia_fiscal=vigencia
    )

    # Obtener tipos únicos
    tipos = rps.values('tipo_contrato').distinct()

    reporte = {}
    for tipo_dict in tipos:
        tipo = tipo_dict['tipo_contrato']
        rps_tipo = rps.filter(tipo_contrato=tipo)
        count = rps_tipo.count()
        valor = rps_tipo.aggregate(Sum('valor_contrato'))['valor_contrato__sum'] or Decimal('0')

        reporte[tipo] = {
            'cantidad': count,
            'valor_total': str(valor),
            'promedio': str(valor / count) if count > 0 else '0.00'
        }

    return Response({
        'vigencia': vigencia,
        'fecha_reporte': timezone.now().isoformat(),
        'tipos_contrato': reporte
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def reporte_diferencias_pendientes(request):
    """
    Reporte: Diferencias CDP-Contrato pendientes de liberar

    Muestra RPs con diferencias que aún no han sido liberadas
    """
    user_empresa = get_user_empresa(request)
    vigencia = request.query_params.get('vigencia', get_vigencia_activa(request))

    # RPs con diferencias > 0
    rps_con_diferencias = RegistroPresupuestal.objects.filter(
        empresa=user_empresa,
        vigencia_fiscal=vigencia,
        valor_diferencia__gt=0
    ).order_by('-valor_diferencia')

    items = []
    total_diferencias = Decimal('0')

    for rp in rps_con_diferencias:
        items.append({
            'id': rp.id,
            'numero_rp': rp.numero_rp,
            'numero_contrato': rp.numero_contrato,
            'valor_cdp': str(rp.valor_cdp_total),
            'valor_contrato': str(rp.valor_contrato),
            'valor_diferencia': str(rp.valor_diferencia),
            'porcentaje_diferencia': str((rp.valor_diferencia / rp.valor_cdp_total * 100) if rp.valor_cdp_total > 0 else 0),
            'estado': rp.estado,
            'beneficiario': rp.beneficiario.nombre_completo if rp.beneficiario else 'N/A'
        })
        total_diferencias += rp.valor_diferencia

    return Response({
        'vigencia': vigencia,
        'total_rps_con_diferencias': len(items),
        'total_diferencias_pendientes': str(total_diferencias),
        'items': items,
        'fecha_reporte': timezone.now().isoformat()
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def reporte_cronograma_pagos(request):
    """
    Reporte: Cronograma de pagos con estado actual

    Muestra cuotas programadas, vencidas y pagadas
    """
    user_empresa = get_user_empresa(request)
    vigencia = request.query_params.get('vigencia', get_vigencia_activa(request))

    # Obtener todas las cuotas
    cuotas = CronogramaPago.objects.filter(
        rp__empresa=user_empresa,
        rp__vigencia_fiscal=vigencia
    ).select_related('rp')

    hoy = timezone.now().date()

    # Agrupar por estado
    programadas = cuotas.filter(estado='PLANIFICADO')
    programadas_vencidas = programadas.filter(fecha_pago_programada__lt=hoy)
    pagadas = cuotas.filter(estado='PAGADO')

    reporte = {
        'cuotas_planificadas': {
            'cantidad': programadas.count(),
            'valor': str(programadas.aggregate(Sum('valor_cuota'))['valor_cuota__sum'] or 0),
            'vencidas': {
                'cantidad': programadas_vencidas.count(),
                'valor': str(programadas_vencidas.aggregate(Sum('valor_cuota'))['valor_cuota__sum'] or 0)
            }
        },
        'cuotas_pagadas': {
            'cantidad': pagadas.count(),
            'valor': str(pagadas.aggregate(Sum('valor_cuota'))['valor_cuota__sum'] or 0)
        },
        'total_cuotas': cuotas.count(),
        'valor_total_cronogramas': str(cuotas.aggregate(Sum('valor_cuota'))['valor_cuota__sum'] or 0)
    }

    return Response({
        'vigencia': vigencia,
        'fecha_reporte': timezone.now().isoformat(),
        'resumen': reporte
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def reporte_ejecucion_rps(request):
    """
    Reporte: Ejecución de RPs

    Muestra porcentaje de RPs en cada etapa del ciclo
    """
    user_empresa = get_user_empresa(request)
    vigencia = request.query_params.get('vigencia', get_vigencia_activa(request))

    total = RegistroPresupuestal.objects.filter(
        empresa=user_empresa,
        vigencia_fiscal=vigencia
    ).count()

    if total == 0:
        return Response({
            'vigencia': vigencia,
            'total_rps': 0,
            'ejecucion': {}
        })

    borrador = RegistroPresupuestal.objects.filter(
        empresa=user_empresa,
        vigencia_fiscal=vigencia,
        estado='BORRADOR'
    ).count()

    expedido = RegistroPresupuestal.objects.filter(
        empresa=user_empresa,
        vigencia_fiscal=vigencia,
        estado='EXPEDIDO'
    ).count()

    ejecutado = RegistroPresupuestal.objects.filter(
        empresa=user_empresa,
        vigencia_fiscal=vigencia,
        estado__in=['EJECUTADO', 'PARCIALMENTE_EJECUTADO']
    ).count()

    anulado = RegistroPresupuestal.objects.filter(
        empresa=user_empresa,
        vigencia_fiscal=vigencia,
        estado='ANULADO'
    ).count()

    ejecucion = {
        'en_borrador': {
            'cantidad': borrador,
            'porcentaje': round((borrador / total * 100), 2)
        },
        'expedidos': {
            'cantidad': expedido,
            'porcentaje': round((expedido / total * 100), 2)
        },
        'ejecutados': {
            'cantidad': ejecutado,
            'porcentaje': round((ejecutado / total * 100), 2)
        },
        'anulados': {
            'cantidad': anulado,
            'porcentaje': round((anulado / total * 100), 2)
        }
    }

    return Response({
        'vigencia': vigencia,
        'total_rps': total,
        'ejecucion': ejecucion,
        'fecha_reporte': timezone.now().isoformat()
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def reporte_beneficiarios_top(request):
    """
    Reporte: Top beneficiarios por monto contratado
    """
    user_empresa = get_user_empresa(request)
    vigencia = request.query_params.get('vigencia', get_vigencia_activa(request))
    limit = int(request.query_params.get('limit', 10))

    rps = RegistroPresupuestal.objects.filter(
        empresa=user_empresa,
        vigencia_fiscal=vigencia
    ).values('beneficiario__nombre_completo', 'beneficiario_id').annotate(
        total_valor=Sum('valor_contrato'),
        cantidad_rps=Count('id')
    ).order_by('-total_valor')[:limit]

    items = []
    for item in rps:
        items.append({
            'beneficiario': item['beneficiario__nombre_completo'],
            'beneficiario_id': item['beneficiario_id'],
            'total_contratado': str(item['total_valor']),
            'cantidad_rps': item['cantidad_rps']
        })

    return Response({
        'vigencia': vigencia,
        'top': limit,
        'beneficiarios_top': items,
        'fecha_reporte': timezone.now().isoformat()
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def reporte_cumplimiento_fechas(request):
    """
    Reporte: Cumplimiento de fechas en RPs

    Identifica RPs con fechas de fin próximas a vencer
    """
    user_empresa = get_user_empresa(request)
    vigencia = request.query_params.get('vigencia', get_vigencia_activa(request))
    dias = int(request.query_params.get('dias', 30))  # próximos 30 días por defecto

    hoy = timezone.now().date()
    fecha_limite = hoy.replace(day=hoy.day + dias) if hoy.day + dias <= 28 else hoy.replace(month=hoy.month + 1, day=1)

    rps = RegistroPresupuestal.objects.filter(
        empresa=user_empresa,
        vigencia_fiscal=vigencia,
        estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO'],
        fecha_fin_contrato__gte=hoy,
        fecha_fin_contrato__lte=fecha_limite
    ).order_by('fecha_fin_contrato')

    items = []
    for rp in rps:
        dias_restantes = (rp.fecha_fin_contrato - hoy).days
        items.append({
            'numero_rp': rp.numero_rp,
            'numero_contrato': rp.numero_contrato,
            'fecha_fin': rp.fecha_fin_contrato.isoformat(),
            'dias_restantes': dias_restantes,
            'estado': rp.estado,
            'valor_contrato': str(rp.valor_contrato),
            'beneficiario': rp.beneficiario.nombre_completo if rp.beneficiario else 'N/A'
        })

    return Response({
        'vigencia': vigencia,
        'rps_proximos_vencer': len(items),
        'dias_limite': dias,
        'items': items,
        'fecha_reporte': timezone.now().isoformat()
    })
