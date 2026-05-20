"""
API Views para Reporte de Movimientos y Saldos Mensuales
========================================================

Endpoint para generar el reporte de movimientos presupuestales
agrupados por mes, mostrando el saldo inicial, movimientos por mes
y saldo final de cada rubro.
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from datetime import date, datetime, timedelta
from decimal import Decimal
from apps.comun.utils.money import m2
from collections import defaultdict
from django.db.models import Sum, Q

from apps.presupuestal.infrastructure.models import (
    RubroPresupuestal,
)
from apps.presupuestal.infrastructure.models.detalle_modificacion_model import (
    DetalleModificacionPresupuestal,
)
from apps.presupuestal.domain.value_objects.estados_modificacion import (
    TipoMovimiento,
    EstadoModificacion,
    PresupuestoAfectado,
)

MESES_ESPANOL = {
    1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
    5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
    9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre',
}


def _consultar_movimientos_periodo(empresa_id, vigencia, fecha_inicio, fecha_fin):
    """
    Consulta las modificaciones ejecutadas en un periodo de fechas.
    
    Retorna un dict: {rubro_id: Decimal(neto)} donde neto = adiciones + créditos - reducciones - contracréditos.
    """
    filtro = Q(
        solicitud__estado=EstadoModificacion.EJECUTADO,
        solicitud__vigencia_fiscal=vigencia,
        empresa_id=empresa_id,
        presupuesto_afectado=PresupuestoAfectado.GASTOS,
    )
    if fecha_inicio:
        filtro &= Q(solicitud__acto_administrativo__fecha_generacion__gte=fecha_inicio)
    if fecha_fin:
        filtro &= Q(solicitud__acto_administrativo__fecha_generacion__lte=fecha_fin)

    detalles = (
        DetalleModificacionPresupuestal.objects
        .filter(filtro)
        .values('rubro_id', 'tipo_movimiento')
        .annotate(total=Sum('monto'))
    )

    resultado = defaultdict(lambda: Decimal('0.00'))
    for d in detalles:
        rubro_id = d['rubro_id']
        monto = d['total'] or Decimal('0.00')
        tipo = d['tipo_movimiento']
        if tipo in (TipoMovimiento.AUMENTO, TipoMovimiento.CREDITO):
            resultado[rubro_id] += monto
        elif tipo in (TipoMovimiento.DISMINUCION, TipoMovimiento.CONTRACREDITO):
            resultado[rubro_id] -= monto
    return resultado


class ReporteMovimientosMensualesView(APIView):
    """
    GET /api/presupuestal/reportes/movimientos-mensuales/
    
    Genera el reporte de movimientos y saldos mensuales por rubro de gastos.
    
    Query Parameters:
        - vigencia: Año fiscal (requerido)
        - fecha_inicio: Fecha inicio del rango (YYYY-MM-DD, requerido)
        - fecha_fin: Fecha fin del rango (YYYY-MM-DD, requerido)
        - rubros: IDs de rubros separados por coma (opcional)
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            # --- Validar parámetros ---
            vigencia = request.query_params.get('vigencia')
            fecha_inicio_str = request.query_params.get('fecha_inicio')
            fecha_fin_str = request.query_params.get('fecha_fin')
            rubros_str = request.query_params.get('rubros')

            if not vigencia:
                return Response(
                    {'error': 'El parámetro vigencia es requerido'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if not fecha_inicio_str or not fecha_fin_str:
                return Response(
                    {'error': 'Los parámetros fecha_inicio y fecha_fin son requeridos'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            vigencia = int(vigencia)
            fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d').date()
            fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d').date()

            if fecha_inicio > fecha_fin:
                return Response(
                    {'error': 'fecha_inicio no puede ser posterior a fecha_fin'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Verificar empresa del usuario
            if not hasattr(request.user, 'empresa') or not request.user.empresa:
                return Response(
                    {'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            empresa_id = request.user.empresa.id

            # --- Obtener rubros ---
            rubros_qs = RubroPresupuestal.objects.filter(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto='GASTO',
                tipo='C',
                activo=True,
            ).order_by('codigo_completo')

            if rubros_str:
                rubro_ids = [int(x.strip()) for x in rubros_str.split(',') if x.strip()]
                rubros_qs = rubros_qs.filter(id__in=rubro_ids)

            rubros = list(rubros_qs)

            if not rubros:
                return Response({
                    'titulo': 'Reporte de Movimientos y Saldos Mensuales',
                    'subtitulo': f'Vigencia {vigencia}',
                    'fecha_inicio': fecha_inicio_str,
                    'fecha_fin': fecha_fin_str,
                    'vigencia': vigencia,
                    'rubros': [],
                    'totales': {
                        'saldo_inicial_total': 0,
                        'movimientos_por_mes': [],
                        'saldo_final_total': 0,
                    },
                })

            # --- Determinar meses en el rango ---
            meses_rango = []
            current = date(fecha_inicio.year, fecha_inicio.month, 1)
            while current <= fecha_fin:
                meses_rango.append((current.year, current.month))
                # Avanzar al primer día del siguiente mes
                if current.month == 12:
                    current = date(current.year + 1, 1, 1)
                else:
                    current = date(current.year, current.month + 1, 1)

            # --- Calcular saldo inicial por rubro ---
            # Saldo inicial = presupuesto_inicial + movimientos antes de fecha_inicio
            dia_antes = fecha_inicio - timedelta(days=1)
            inicio_vigencia = date(vigencia, 1, 1)

            movimientos_previos = {}
            if dia_antes >= inicio_vigencia:
                movimientos_previos = _consultar_movimientos_periodo(
                    empresa_id, vigencia, inicio_vigencia, dia_antes
                )

            # --- Calcular movimientos por mes ---
            movimientos_por_mes = {}
            for (anio, mes) in meses_rango:
                # Calcular el rango real del mes intersectado con [fecha_inicio, fecha_fin]
                primer_dia_mes = date(anio, mes, 1)
                if mes == 12:
                    ultimo_dia_mes = date(anio, 12, 31)
                else:
                    ultimo_dia_mes = date(anio, mes + 1, 1) - timedelta(days=1)

                mes_inicio = max(primer_dia_mes, fecha_inicio)
                mes_fin = min(ultimo_dia_mes, fecha_fin)

                movimientos_por_mes[(anio, mes)] = _consultar_movimientos_periodo(
                    empresa_id, vigencia, mes_inicio, mes_fin
                )

            # --- Construir respuesta ---
            rubros_data = []
            totales_saldo_inicial = Decimal('0.00')
            totales_movimientos_mes = defaultdict(lambda: Decimal('0.00'))
            totales_saldo_final = Decimal('0.00')

            for rubro in rubros:
                presupuesto_inicial = rubro.presupuesto_inicial or Decimal('0.00')
                previo = movimientos_previos.get(rubro.id, Decimal('0.00'))
                saldo_inicial = presupuesto_inicial + previo

                movimientos_mes_list = []
                saldo_acumulado = saldo_inicial

                for (anio, mes) in meses_rango:
                    mov = movimientos_por_mes[(anio, mes)].get(rubro.id, Decimal('0.00'))
                    saldo_acumulado += mov

                    movimientos_mes_list.append({
                        'mes': mes,
                        'nombre_mes': MESES_ESPANOL.get(mes, str(mes)),
                        'movimientos': m2(mov),
                        'saldo_final': m2(saldo_acumulado),
                    })

                    totales_movimientos_mes[mes] += mov

                saldo_final_periodo = saldo_acumulado

                rubros_data.append({
                    'id': rubro.id,
                    'codigo': rubro.codigo_completo,
                    'nombre': rubro.nombre_cuenta,
                    'nivel': rubro.nivel,
                    'tipo': rubro.tipo,
                    'saldo_inicial': m2(saldo_inicial),
                    'movimientos_por_mes': movimientos_mes_list,
                    'saldo_final_periodo': m2(saldo_final_periodo),
                })

                totales_saldo_inicial += saldo_inicial
                totales_saldo_final += saldo_final_periodo

            # Totales de movimientos por mes
            totales_mov_list = []
            saldo_total_acum = totales_saldo_inicial
            for (anio, mes) in meses_rango:
                total_mes = totales_movimientos_mes.get(mes, Decimal('0.00'))
                saldo_total_acum += total_mes
                totales_mov_list.append({
                    'mes': mes,
                    'nombre_mes': MESES_ESPANOL.get(mes, str(mes)),
                    'total_movimientos': m2(total_mes),
                    'saldo_final': m2(saldo_total_acum),
                })

            return Response({
                'titulo': 'Reporte de Movimientos y Saldos Mensuales',
                'subtitulo': f'Vigencia {vigencia} - Del {fecha_inicio_str} al {fecha_fin_str}',
                'fecha_inicio': fecha_inicio_str,
                'fecha_fin': fecha_fin_str,
                'vigencia': vigencia,
                'rubros': rubros_data,
                'totales': {
                    'saldo_inicial_total': m2(totales_saldo_inicial),
                    'movimientos_por_mes': totales_mov_list,
                    'saldo_final_total': m2(totales_saldo_final),
                },
            })

        except ValueError as e:
            return Response(
                {'error': f'Parámetro inválido: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return Response(
                {'error': f'Error interno: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
