"""
Vista para Reporte INPANUT (Indicador de PAC No Utilizado)

INPANUT = (PAC_asignado - PAC_ejecutado) / PAC_asignado * 100

Umbrales normativos:
- Gastos de personal/transferencias: alerta si >5%
- Inversión: alerta si >10%
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.utils import timezone

from apps.presupuestal.infrastructure.models.pagos.pac_model import ProgramaAnualCaja
from apps.comun.utils.empresa_context import get_user_empresa


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def reporte_inpanut(request):
    """
    GET /presupuestal/reportes/inpanut/?mes=4&vigencia=2026
    
    Parámetros:
    - mes: Mes a consultar (1-12). Default: mes actual.
    - vigencia: Vigencia fiscal. Default: año actual.
    
    Retorna:
    - Listado de PAC con indicador INPANUT
    - Resumen de alertas
    """
    empresa = get_user_empresa(request)

    try:
        mes = int(request.query_params.get('mes', timezone.now().month))
    except (TypeError, ValueError):
        return Response({'error': 'El parámetro "mes" debe ser un entero entre 1 y 12'}, status=400)

    if mes < 1 or mes > 12:
        return Response({'error': 'El parámetro "mes" debe estar entre 1 y 12'}, status=400)

    try:
        vigencia = int(request.query_params.get('vigencia', timezone.now().year))
    except (TypeError, ValueError):
        return Response({'error': 'El parámetro "vigencia" debe ser un año válido'}, status=400)

    resultados = ProgramaAnualCaja.reporte_inpanut(
        empresa_id=empresa.id,
        vigencia_fiscal=vigencia,
        mes=mes,
    )
    alertas = [r for r in resultados if r['alerta']]

    # Calcular promedio INPANUT
    promedio = 0.0
    if resultados:
        promedio = round(sum(r['inpanut'] for r in resultados) / len(resultados), 2)

    return Response({
        'mes': mes,
        'vigencia': vigencia,
        'total_registros': len(resultados),
        'total_alertas': len(alertas),
        'promedio_inpanut': promedio,
        'resultados': resultados,
        'alertas': alertas,
    })
