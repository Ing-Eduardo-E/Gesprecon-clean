"""
API Views para Reportes Presupuestales
======================================

Endpoints para generar reportes de modificaciones presupuestales,
ejecución presupuestal y otros informes del módulo presupuestal.
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from datetime import date, datetime
from decimal import Decimal
from apps.comun.utils.money import m2

from apps.presupuestal.domain.services.saldo_presupuestal_service import (
    SaldoPresupuestalService,
    ResumenModificacionesRubro
)


class ReporteModificacionesIngresosView(APIView):
    """
    GET /api/presupuestal/reportes/modificaciones-ingresos/
    
    Genera el reporte de modificaciones del presupuesto de ingresos.
    
    Query Parameters:
        - vigencia: Año fiscal (requerido)
        - fecha_inicio: Fecha inicio del periodo (opcional, formato YYYY-MM-DD) - LEGACY
        - fecha_fin: Fecha fin del periodo (opcional, formato YYYY-MM-DD) - LEGACY
        - fecha_ma_inicio: Fecha inicio Meses Anteriores (formato YYYY-MM-DD)
        - fecha_ma_fin: Fecha fin Meses Anteriores (formato YYYY-MM-DD)
        - fecha_em_inicio: Fecha inicio Este Mes/Período (formato YYYY-MM-DD)
        - fecha_em_fin: Fecha fin Este Mes/Período (formato YYYY-MM-DD)
        - incluir_jerarquia: Si incluir cálculos jerárquicos (default: true)
    
    Response:
        {
            "titulo": "Reporte de Presupuesto de Ingresos",
            "periodo": {
                "meses_anteriores": {"inicio": "...", "fin": "..."},
                "este_mes": {"inicio": "...", "fin": "..."}
            },
            "vigencia": 2025,
            "totales": {
                "presupuesto_inicial": 227200000,
                "total_adiciones": 560000,
                "total_reducciones": 0,
                "presupuesto_modificado": 227760000
            },
            "rubros": [
                {
                    "codigo": "1",
                    "nombre": "Ingresos",
                    "nivel": 1,
                    "tipo": "A",
                    "presupuesto_inicial": 227200000,
                    "adiciones": {"ma": 560000, "em": 0, "total": 560000},
                    "reducciones": {"ma": 0, "em": 0, "total": 0},
                    "presupuesto_modificado": 227760000
                },
                ...
            ]
        }
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            # Obtener parámetros
            vigencia = request.query_params.get('vigencia')
            if not vigencia:
                return Response(
                    {'error': 'El parámetro vigencia es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            vigencia = int(vigencia)
            
            # Parsear fechas - Modo legacy
            fecha_inicio_str = request.query_params.get('fecha_inicio')
            fecha_fin_str = request.query_params.get('fecha_fin')
            
            # Parsear fechas - Modo separado M.A./E.M.
            fecha_ma_inicio_str = request.query_params.get('fecha_ma_inicio')
            fecha_ma_fin_str = request.query_params.get('fecha_ma_fin')
            fecha_em_inicio_str = request.query_params.get('fecha_em_inicio')
            fecha_em_fin_str = request.query_params.get('fecha_em_fin')
            
            fecha_inicio = None
            fecha_fin = None
            fecha_ma_inicio = None
            fecha_ma_fin = None
            fecha_em_inicio = None
            fecha_em_fin = None
            
            # Parsear fechas legacy
            if fecha_inicio_str:
                fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d').date()
            if fecha_fin_str:
                fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d').date()
            
            # Parsear fechas M.A./E.M.
            if fecha_ma_inicio_str:
                fecha_ma_inicio = datetime.strptime(fecha_ma_inicio_str, '%Y-%m-%d').date()
            if fecha_ma_fin_str:
                fecha_ma_fin = datetime.strptime(fecha_ma_fin_str, '%Y-%m-%d').date()
            if fecha_em_inicio_str:
                fecha_em_inicio = datetime.strptime(fecha_em_inicio_str, '%Y-%m-%d').date()
            if fecha_em_fin_str:
                fecha_em_fin = datetime.strptime(fecha_em_fin_str, '%Y-%m-%d').date()
            
            # Verificar empresa del usuario
            if not hasattr(request.user, 'empresa') or not request.user.empresa:
                return Response(
                    {'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            empresa_id = request.user.empresa.id
            
            # Obtener reporte
            rubros = SaldoPresupuestalService.obtener_reporte_modificaciones(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto='INGRESO',
                fecha_desde=fecha_inicio,
                fecha_hasta=fecha_fin,
                fecha_ma_inicio=fecha_ma_inicio,
                fecha_ma_fin=fecha_ma_fin,
                fecha_em_inicio=fecha_em_inicio,
                fecha_em_fin=fecha_em_fin
            )
            
            # Calcular totales jerárquicos si se solicita
            incluir_jerarquia = request.query_params.get('incluir_jerarquia', 'true').lower() == 'true'
            if incluir_jerarquia:
                rubros = SaldoPresupuestalService.calcular_totales_jerarquicos(rubros)
            
            # Ordenar por código
            rubros.sort(key=lambda x: x.codigo_completo)
            
            # Calcular totales generales (del rubro raíz o suma de nivel 1)
            totales = {
                'presupuesto_inicial': Decimal('0.00'),
                'total_adiciones': Decimal('0.00'),
                'total_reducciones': Decimal('0.00'),
                'presupuesto_modificado': Decimal('0.00')
            }
            
            for rubro in rubros:
                if rubro.nivel == 1:
                    totales['presupuesto_inicial'] += rubro.presupuesto_inicial
                    totales['total_adiciones'] += rubro.total_adiciones
                    totales['total_reducciones'] += rubro.total_reducciones
                    totales['presupuesto_modificado'] += rubro.presupuesto_modificado
            
            # Formatear respuesta
            rubros_data = []
            for rubro in rubros:
                rubros_data.append({
                    'id': rubro.rubro_id,
                    'codigo': rubro.codigo_completo,
                    'nombre': rubro.nombre_cuenta,
                    'nivel': rubro.nivel,
                    'tipo': rubro.tipo,
                    'presupuesto_inicial': m2(rubro.presupuesto_inicial),
                    'adiciones': {
                        'ma': m2(rubro.adiciones_ma),
                        'em': m2(rubro.adiciones_em),
                        'total': m2(rubro.total_adiciones)
                    },
                    'reducciones': {
                        'ma': m2(rubro.reducciones_ma),
                        'em': m2(rubro.reducciones_em),
                        'total': m2(rubro.total_reducciones)
                    },
                    'presupuesto_modificado': m2(rubro.presupuesto_modificado)
                })
            
            return Response({
                'titulo': 'Reporte de Presupuesto de Ingresos',
                'subtitulo': 'Análisis detallado de las modificaciones presupuestales',
                'periodo': {
                    'meses_anteriores': {
                        'inicio': fecha_ma_inicio_str,
                        'fin': fecha_ma_fin_str
                    } if fecha_ma_inicio_str or fecha_ma_fin_str else None,
                    'este_mes': {
                        'inicio': fecha_em_inicio_str or fecha_inicio_str or f'{vigencia}-01-01',
                        'fin': fecha_em_fin_str or fecha_fin_str or f'{vigencia}-12-31'
                    }
                },
                'vigencia': vigencia,
                'totales': {
                    'presupuesto_inicial': m2(totales['presupuesto_inicial']),
                    'total_adiciones': m2(totales['total_adiciones']),
                    'total_reducciones': m2(totales['total_reducciones']),
                    'presupuesto_modificado': m2(totales['presupuesto_modificado'])
                },
                'rubros': rubros_data
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReporteEjecucionIngresosView(APIView):
    """
    GET /api/presupuestal/reportes/ejecucion-ingresos/
    
    Genera el reporte de ejecución presupuestal de ingresos.
    Incluye modificaciones + recaudos (ejecución) por rubro.
    
    Query Parameters:
        - vigencia: Año fiscal (requerido)
        - fecha_ma_inicio: Fecha inicio Meses Anteriores (formato YYYY-MM-DD)
        - fecha_ma_fin: Fecha fin Meses Anteriores (formato YYYY-MM-DD)
        - fecha_em_inicio: Fecha inicio Este Mes/Período (formato YYYY-MM-DD)
        - fecha_em_fin: Fecha fin Este Mes/Período (formato YYYY-MM-DD)
    
    Response:
        {
            "titulo": "Reporte de Ejecución Presupuestal de Ingresos",
            "vigencia": 2025,
            "totales": {
                "presupuesto_inicial": 227200000,
                "total_adiciones": 560000,
                "total_reducciones": 0,
                "saldo_final": 227760000,
                "ejecucion_ma": 150000000,
                "ejecucion_em": 20000000,
                "total_ejecutado": 170000000,
                "presupuesto_por_ejecutar": 57760000
            },
            "rubros": [...]
        }
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from django.db.models import Sum, Q
        from apps.presupuestal.infrastructure.models import IngresoRecaudado
        
        try:
            # Obtener parámetros
            vigencia = request.query_params.get('vigencia')
            if not vigencia:
                return Response(
                    {'error': 'El parámetro vigencia es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            vigencia = int(vigencia)
            
            # Parsear fechas M.A./E.M.
            fecha_ma_inicio_str = request.query_params.get('fecha_ma_inicio')
            fecha_ma_fin_str = request.query_params.get('fecha_ma_fin')
            fecha_em_inicio_str = request.query_params.get('fecha_em_inicio')
            fecha_em_fin_str = request.query_params.get('fecha_em_fin')
            
            fecha_ma_inicio = None
            fecha_ma_fin = None
            fecha_em_inicio = None
            fecha_em_fin = None
            
            if fecha_ma_inicio_str:
                fecha_ma_inicio = datetime.strptime(fecha_ma_inicio_str, '%Y-%m-%d').date()
            if fecha_ma_fin_str:
                fecha_ma_fin = datetime.strptime(fecha_ma_fin_str, '%Y-%m-%d').date()
            if fecha_em_inicio_str:
                fecha_em_inicio = datetime.strptime(fecha_em_inicio_str, '%Y-%m-%d').date()
            if fecha_em_fin_str:
                fecha_em_fin = datetime.strptime(fecha_em_fin_str, '%Y-%m-%d').date()
            
            # Verificar empresa del usuario
            if not hasattr(request.user, 'empresa') or not request.user.empresa:
                return Response(
                    {'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            empresa_id = request.user.empresa.id
            
            # Obtener datos de modificaciones (reutilizando el servicio existente)
            rubros = SaldoPresupuestalService.obtener_reporte_modificaciones(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto='INGRESO',
                fecha_ma_inicio=fecha_ma_inicio,
                fecha_ma_fin=fecha_ma_fin,
                fecha_em_inicio=fecha_em_inicio,
                fecha_em_fin=fecha_em_fin
            )
            
            # Calcular totales jerárquicos para modificaciones
            rubros = SaldoPresupuestalService.calcular_totales_jerarquicos(rubros)
            rubros.sort(key=lambda x: x.codigo_completo)
            
            # Obtener ejecuciones (recaudos) agrupados por rubro
            # Filtro base: empresa, vigencia, estado RECAUDADO
            recaudos_base = IngresoRecaudado.objects.filter(
                empresa_id=empresa_id,
                vigencia__anio=vigencia,
                estado=IngresoRecaudado.EstadoRecaudo.RECAUDADO
            )
            
            # Ejecución M.A. (Meses Anteriores)
            ejecucion_ma_por_rubro = {}
            if fecha_ma_inicio and fecha_ma_fin:
                recaudos_ma = recaudos_base.filter(
                    fecha_recaudo__gte=fecha_ma_inicio,
                    fecha_recaudo__lte=fecha_ma_fin
                ).values('rubro_ingreso_id').annotate(
                    total=Sum('valor_recaudado')
                )
                for r in recaudos_ma:
                    ejecucion_ma_por_rubro[r['rubro_ingreso_id']] = r['total'] or Decimal('0.00')
            
            # Ejecución E.M. (Este Mes/Período)
            ejecucion_em_por_rubro = {}
            if fecha_em_inicio and fecha_em_fin:
                recaudos_em = recaudos_base.filter(
                    fecha_recaudo__gte=fecha_em_inicio,
                    fecha_recaudo__lte=fecha_em_fin
                ).values('rubro_ingreso_id').annotate(
                    total=Sum('valor_recaudado')
                )
                for r in recaudos_em:
                    ejecucion_em_por_rubro[r['rubro_ingreso_id']] = r['total'] or Decimal('0.00')
            
            # Si no hay filtro de fecha, obtener todo el año
            if not fecha_em_inicio and not fecha_em_fin:
                recaudos_anual = recaudos_base.values('rubro_ingreso_id').annotate(
                    total=Sum('valor_recaudado')
                )
                for r in recaudos_anual:
                    ejecucion_em_por_rubro[r['rubro_ingreso_id']] = r['total'] or Decimal('0.00')
            
            # Crear mapa de rubros por código para acumular hijos
            rubros_map = {r.codigo_completo: r for r in rubros}
            
            # Calcular ejecuciones jerárquicas (acumular hijos en padres)
            def acumular_ejecucion_hijos(codigo, ejecucion_dict):
                """Suma la ejecución del rubro + todos sus descendientes"""
                total = Decimal('0.00')
                for rubro in rubros:
                    # Si el rubro es igual o es descendiente
                    if rubro.codigo_completo == codigo or rubro.codigo_completo.startswith(codigo + '.'):
                        total += ejecucion_dict.get(rubro.rubro_id, Decimal('0.00'))
                return total
            
            # Calcular totales generales
            totales = {
                'presupuesto_inicial': Decimal('0.00'),
                'total_adiciones': Decimal('0.00'),
                'total_reducciones': Decimal('0.00'),
                'saldo_final': Decimal('0.00'),
                'ejecucion_ma': Decimal('0.00'),
                'ejecucion_em': Decimal('0.00'),
                'total_ejecutado': Decimal('0.00'),
                'presupuesto_por_ejecutar': Decimal('0.00')
            }
            
            # Formatear respuesta con ejecuciones
            rubros_data = []
            for rubro in rubros:
                # Ejecución directa del rubro (solo rubros de detalle tienen recaudos)
                ejec_ma_directa = ejecucion_ma_por_rubro.get(rubro.rubro_id, Decimal('0.00'))
                ejec_em_directa = ejecucion_em_por_rubro.get(rubro.rubro_id, Decimal('0.00'))
                
                # Si es agregador (tipo 'A'), acumular de hijos
                if rubro.tipo == 'A':
                    ejec_ma = acumular_ejecucion_hijos(rubro.codigo_completo, ejecucion_ma_por_rubro)
                    ejec_em = acumular_ejecucion_hijos(rubro.codigo_completo, ejecucion_em_por_rubro)
                else:
                    ejec_ma = ejec_ma_directa
                    ejec_em = ejec_em_directa
                
                ejec_total = ejec_ma + ejec_em
                saldo_final = rubro.presupuesto_modificado
                por_ejecutar = saldo_final - ejec_total
                
                # Acumular totales solo de nivel 1
                if rubro.nivel == 1:
                    totales['presupuesto_inicial'] += rubro.presupuesto_inicial
                    totales['total_adiciones'] += rubro.total_adiciones
                    totales['total_reducciones'] += rubro.total_reducciones
                    totales['saldo_final'] += saldo_final
                    totales['ejecucion_ma'] += ejec_ma
                    totales['ejecucion_em'] += ejec_em
                    totales['total_ejecutado'] += ejec_total
                    totales['presupuesto_por_ejecutar'] += por_ejecutar
                
                rubros_data.append({
                    'id': rubro.rubro_id,
                    'codigo': rubro.codigo_completo,
                    'nombre': rubro.nombre_cuenta,
                    'nivel': rubro.nivel,
                    'tipo': rubro.tipo,
                    'presupuesto_inicial': m2(rubro.presupuesto_inicial),
                    'adiciones': {
                        'ma': m2(rubro.adiciones_ma),
                        'em': m2(rubro.adiciones_em),
                        'total': m2(rubro.total_adiciones)
                    },
                    'reducciones': {
                        'ma': m2(rubro.reducciones_ma),
                        'em': m2(rubro.reducciones_em),
                        'total': m2(rubro.total_reducciones)
                    },
                    'saldo_final': m2(saldo_final),
                    'ejecucion': {
                        'ma': m2(ejec_ma),
                        'em': m2(ejec_em),
                        'total': m2(ejec_total)
                    },
                    'presupuesto_por_ejecutar': m2(por_ejecutar)
                })
            
            return Response({
                'titulo': 'Reporte de Ejecución Presupuestal de Ingresos',
                'subtitulo': 'Detalle de modificaciones, ejecución y saldo por ejecutar',
                'periodo': {
                    'meses_anteriores': {
                        'inicio': fecha_ma_inicio_str,
                        'fin': fecha_ma_fin_str
                    } if fecha_ma_inicio_str or fecha_ma_fin_str else None,
                    'este_mes': {
                        'inicio': fecha_em_inicio_str or f'{vigencia}-01-01',
                        'fin': fecha_em_fin_str or f'{vigencia}-12-31'
                    }
                },
                'vigencia': vigencia,
                'totales': {
                    'presupuesto_inicial': m2(totales['presupuesto_inicial']),
                    'total_adiciones': m2(totales['total_adiciones']),
                    'total_reducciones': m2(totales['total_reducciones']),
                    'saldo_final': m2(totales['saldo_final']),
                    'ejecucion_ma': m2(totales['ejecucion_ma']),
                    'ejecucion_em': m2(totales['ejecucion_em']),
                    'total_ejecutado': m2(totales['total_ejecutado']),
                    'presupuesto_por_ejecutar': m2(totales['presupuesto_por_ejecutar'])
                },
                'rubros': rubros_data
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReporteModificacionesGastosView(APIView):
    """
    GET /api/presupuestal/reportes/modificaciones-gastos/
    
    Genera el reporte de modificaciones del presupuesto de gastos.
    Incluye además créditos y contracréditos (traslados).
    
    Query Parameters:
        - vigencia: Año fiscal (requerido)
        - fecha_ma_inicio: Fecha inicio Meses Anteriores (formato YYYY-MM-DD)
        - fecha_ma_fin: Fecha fin Meses Anteriores (formato YYYY-MM-DD)
        - fecha_em_inicio: Fecha inicio Este Mes/Período (formato YYYY-MM-DD)
        - fecha_em_fin: Fecha fin Este Mes/Período (formato YYYY-MM-DD)
        - incluir_jerarquia: Si incluir cálculos jerárquicos (default: true)
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            # Obtener parámetros
            vigencia = request.query_params.get('vigencia')
            if not vigencia:
                return Response(
                    {'error': 'El parámetro vigencia es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            vigencia = int(vigencia)
            
            # Parsear fechas - Modo legacy
            fecha_inicio_str = request.query_params.get('fecha_inicio')
            fecha_fin_str = request.query_params.get('fecha_fin')
            
            # Parsear fechas - Modo separado M.A./E.M.
            fecha_ma_inicio_str = request.query_params.get('fecha_ma_inicio')
            fecha_ma_fin_str = request.query_params.get('fecha_ma_fin')
            fecha_em_inicio_str = request.query_params.get('fecha_em_inicio')
            fecha_em_fin_str = request.query_params.get('fecha_em_fin')
            
            fecha_inicio = None
            fecha_fin = None
            fecha_ma_inicio = None
            fecha_ma_fin = None
            fecha_em_inicio = None
            fecha_em_fin = None
            
            # Parsear fechas legacy
            if fecha_inicio_str:
                fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d').date()
            if fecha_fin_str:
                fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d').date()
            
            # Parsear fechas M.A./E.M.
            if fecha_ma_inicio_str:
                fecha_ma_inicio = datetime.strptime(fecha_ma_inicio_str, '%Y-%m-%d').date()
            if fecha_ma_fin_str:
                fecha_ma_fin = datetime.strptime(fecha_ma_fin_str, '%Y-%m-%d').date()
            if fecha_em_inicio_str:
                fecha_em_inicio = datetime.strptime(fecha_em_inicio_str, '%Y-%m-%d').date()
            if fecha_em_fin_str:
                fecha_em_fin = datetime.strptime(fecha_em_fin_str, '%Y-%m-%d').date()
            
            # Verificar empresa del usuario
            if not hasattr(request.user, 'empresa') or not request.user.empresa:
                return Response(
                    {'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            empresa_id = request.user.empresa.id
            
            # Obtener reporte
            rubros = SaldoPresupuestalService.obtener_reporte_modificaciones(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto='GASTO',
                fecha_desde=fecha_inicio,
                fecha_hasta=fecha_fin,
                fecha_ma_inicio=fecha_ma_inicio,
                fecha_ma_fin=fecha_ma_fin,
                fecha_em_inicio=fecha_em_inicio,
                fecha_em_fin=fecha_em_fin
            )
            
            # Calcular totales jerárquicos
            incluir_jerarquia = request.query_params.get('incluir_jerarquia', 'true').lower() == 'true'
            if incluir_jerarquia:
                rubros = SaldoPresupuestalService.calcular_totales_jerarquicos(rubros)
            
            # Ordenar por código
            rubros.sort(key=lambda x: x.codigo_completo)
            
            # Calcular totales generales
            totales = {
                'presupuesto_inicial': Decimal('0.00'),
                'total_adiciones': Decimal('0.00'),
                'total_reducciones': Decimal('0.00'),
                'total_creditos': Decimal('0.00'),
                'total_contracreditos': Decimal('0.00'),
                'presupuesto_modificado': Decimal('0.00')
            }
            
            for rubro in rubros:
                if rubro.nivel == 1:
                    totales['presupuesto_inicial'] += rubro.presupuesto_inicial
                    totales['total_adiciones'] += rubro.total_adiciones
                    totales['total_reducciones'] += rubro.total_reducciones
                    totales['total_creditos'] += rubro.creditos
                    totales['total_contracreditos'] += rubro.contracreditos
                    totales['presupuesto_modificado'] += rubro.presupuesto_modificado
            
            # Formatear respuesta
            rubros_data = []
            for rubro in rubros:
                rubros_data.append({
                    'id': rubro.rubro_id,
                    'codigo': rubro.codigo_completo,
                    'nombre': rubro.nombre_cuenta,
                    'nivel': rubro.nivel,
                    'tipo': rubro.tipo,
                    'presupuesto_inicial': m2(rubro.presupuesto_inicial),
                    'adiciones': {
                        'ma': m2(rubro.adiciones_ma),
                        'em': m2(rubro.adiciones_em),
                        'total': m2(rubro.total_adiciones)
                    },
                    'reducciones': {
                        'ma': m2(rubro.reducciones_ma),
                        'em': m2(rubro.reducciones_em),
                        'total': m2(rubro.total_reducciones)
                    },
                    'traslados': {
                        'creditos': m2(rubro.creditos),
                        'contracreditos': m2(rubro.contracreditos),
                        'neto': m2(rubro.creditos - rubro.contracreditos)
                    },
                    'presupuesto_modificado': m2(rubro.presupuesto_modificado)
                })
            
            return Response({
                'titulo': 'Reporte de Presupuesto de Gastos',
                'subtitulo': 'Análisis detallado de las modificaciones presupuestales',
                'periodo': {
                    'meses_anteriores': {
                        'inicio': fecha_ma_inicio_str,
                        'fin': fecha_ma_fin_str
                    } if fecha_ma_inicio_str or fecha_ma_fin_str else None,
                    'este_mes': {
                        'inicio': fecha_em_inicio_str or fecha_inicio_str or f'{vigencia}-01-01',
                        'fin': fecha_em_fin_str or fecha_fin_str or f'{vigencia}-12-31'
                    }
                },
                'vigencia': vigencia,
                'totales': {
                    'presupuesto_inicial': m2(totales['presupuesto_inicial']),
                    'total_adiciones': m2(totales['total_adiciones']),
                    'total_reducciones': m2(totales['total_reducciones']),
                    'total_creditos': m2(totales['total_creditos']),
                    'total_contracreditos': m2(totales['total_contracreditos']),
                    'presupuesto_modificado': m2(totales['presupuesto_modificado'])
                },
                'rubros': rubros_data
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReporteDisponibilidadPresupuestalView(APIView):
    """
    GET /api/presupuestal/reportes/disponibilidad-presupuestal/
    
    Genera el reporte de disponibilidad presupuestal del presupuesto de gastos.
    Incluye: Apropiación final, CDPs certificados y saldo disponible.
    
    Query Parameters:
        - vigencia: Año fiscal (requerido)
        - fecha_ma_inicio: Fecha inicio Meses Anteriores (formato YYYY-MM-DD)
        - fecha_ma_fin: Fecha fin Meses Anteriores (formato YYYY-MM-DD)
        - fecha_em_inicio: Fecha inicio Este Mes/Período (formato YYYY-MM-DD)
        - fecha_em_fin: Fecha fin Este Mes/Período (formato YYYY-MM-DD)
        - incluir_jerarquia: Si incluir cálculos jerárquicos (default: true)
    
    Response:
        {
            "titulo": "Reporte de Disponibilidad Presupuestal",
            "periodo": {...},
            "vigencia": 2025,
            "totales": {
                "presupuesto_inicial": 227200000,
                "total_adiciones": 560000,
                "total_reducciones": 0,
                "total_creditos": 0,
                "total_contracreditos": 0,
                "presupuesto_modificado": 227760000,
                "cdps_certificados_ma": 50000000,
                "cdps_certificados_em": 10000000,
                "total_cdps_certificados": 60000000,
                "saldo_disponible": 167760000
            },
            "rubros": [...]
        }
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from django.db.models import Sum, Q
        from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal, CDPDetalle
        
        try:
            # Obtener parámetros
            vigencia = request.query_params.get('vigencia')
            if not vigencia:
                return Response(
                    {'error': 'El parámetro vigencia es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            vigencia = int(vigencia)
            
            # Parsear fechas M.A./E.M.
            fecha_ma_inicio_str = request.query_params.get('fecha_ma_inicio')
            fecha_ma_fin_str = request.query_params.get('fecha_ma_fin')
            fecha_em_inicio_str = request.query_params.get('fecha_em_inicio')
            fecha_em_fin_str = request.query_params.get('fecha_em_fin')
            
            fecha_ma_inicio = None
            fecha_ma_fin = None
            fecha_em_inicio = None
            fecha_em_fin = None
            
            if fecha_ma_inicio_str:
                fecha_ma_inicio = datetime.strptime(fecha_ma_inicio_str, '%Y-%m-%d').date()
            if fecha_ma_fin_str:
                fecha_ma_fin = datetime.strptime(fecha_ma_fin_str, '%Y-%m-%d').date()
            if fecha_em_inicio_str:
                fecha_em_inicio = datetime.strptime(fecha_em_inicio_str, '%Y-%m-%d').date()
            if fecha_em_fin_str:
                fecha_em_fin = datetime.strptime(fecha_em_fin_str, '%Y-%m-%d').date()
            
            # Verificar empresa del usuario
            if not hasattr(request.user, 'empresa') or not request.user.empresa:
                return Response(
                    {'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            empresa_id = request.user.empresa.id
            
            # Obtener datos de modificaciones (apropiación final)
            rubros = SaldoPresupuestalService.obtener_reporte_modificaciones(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto='GASTO',  # Solo gastos tienen CDPs
                fecha_ma_inicio=fecha_ma_inicio,
                fecha_ma_fin=fecha_ma_fin,
                fecha_em_inicio=fecha_em_inicio,
                fecha_em_fin=fecha_em_fin
            )
            
            # Calcular totales jerárquicos
            incluir_jerarquia = request.query_params.get('incluir_jerarquia', 'true').lower() == 'true'
            if incluir_jerarquia:
                rubros = SaldoPresupuestalService.calcular_totales_jerarquicos(rubros)
            
            # Ordenar por código
            rubros.sort(key=lambda x: x.codigo_completo)
            
            # Consultar CDPs certificados por rubro
            # CDPs certificados de Meses Anteriores (M.A.)
            cdps_ma_por_rubro = {}
            if fecha_ma_inicio or fecha_ma_fin:
                filtro_ma = Q(
                    cdp__estado='CERTIFICADO',
                    cdp__vigencia_fiscal=vigencia,
                    cdp__empresa_id=empresa_id
                )
                if fecha_ma_inicio:
                    filtro_ma &= Q(cdp__fecha_expedicion__gte=fecha_ma_inicio)
                if fecha_ma_fin:
                    filtro_ma &= Q(cdp__fecha_expedicion__lte=fecha_ma_fin)
                
                cdps_ma = CDPDetalle.objects.filter(
                    filtro_ma
                ).values('rubro_presupuestal_id').annotate(
                    total=Sum('valor')
                )
                
                for detalle in cdps_ma:
                    rubro_id = detalle['rubro_presupuestal_id']
                    if rubro_id:
                        cdps_ma_por_rubro[rubro_id] = detalle['total'] or Decimal('0.00')
            
            # CDPs certificados de Este Mes/Período (E.M.)
            cdps_em_por_rubro = {}
            if fecha_em_inicio or fecha_em_fin:
                filtro_em = Q(
                    cdp__estado='CERTIFICADO',
                    cdp__vigencia_fiscal=vigencia,
                    cdp__empresa_id=empresa_id
                )
                if fecha_em_inicio:
                    filtro_em &= Q(cdp__fecha_expedicion__gte=fecha_em_inicio)
                if fecha_em_fin:
                    filtro_em &= Q(cdp__fecha_expedicion__lte=fecha_em_fin)
                
                cdps_em = CDPDetalle.objects.filter(
                    filtro_em
                ).values('rubro_presupuestal_id').annotate(
                    total=Sum('valor')
                )
                
                for detalle in cdps_em:
                    rubro_id = detalle['rubro_presupuestal_id']
                    if rubro_id:
                        cdps_em_por_rubro[rubro_id] = detalle['total'] or Decimal('0.00')
            
            # Calcular totales jerárquicos para CDPs (bottom-up)
            # Crear diccionarios para acumular CDPs por código de rubro
            cdps_ma_acumulado = {}
            cdps_em_acumulado = {}
            
            # Inicializar con valores de rubros de detalle (tipo 'C')
            for rubro in rubros:
                if rubro.tipo == 'C':
                    cdps_ma_acumulado[rubro.codigo_completo] = cdps_ma_por_rubro.get(rubro.rubro_id, Decimal('0.00'))
                    cdps_em_acumulado[rubro.codigo_completo] = cdps_em_por_rubro.get(rubro.rubro_id, Decimal('0.00'))
                else:
                    # Inicializar agregadores en 0
                    cdps_ma_acumulado[rubro.codigo_completo] = Decimal('0.00')
                    cdps_em_acumulado[rubro.codigo_completo] = Decimal('0.00')
            
            # Obtener nivel máximo
            nivel_max = max(r.nivel for r in rubros) if rubros else 0
            
            # Acumular de abajo hacia arriba (bottom-up)
            for nivel_actual in range(nivel_max, 0, -1):
                for rubro in rubros:
                    if rubro.nivel == nivel_actual:
                        codigo = rubro.codigo_completo
                        
                        # Buscar el padre inmediato
                        partes = codigo.split('.')
                        if len(partes) > 1:
                            codigo_padre = '.'.join(partes[:-1])
                            
                            # Si el padre existe, acumular valores del hijo
                            if codigo_padre in cdps_ma_acumulado:
                                cdps_ma_acumulado[codigo_padre] += cdps_ma_acumulado.get(codigo, Decimal('0.00'))
                                cdps_em_acumulado[codigo_padre] += cdps_em_acumulado.get(codigo, Decimal('0.00'))
            
            # Calcular totales generales
            totales = {
                'presupuesto_inicial': Decimal('0.00'),
                'total_adiciones': Decimal('0.00'),
                'total_reducciones': Decimal('0.00'),
                'total_creditos': Decimal('0.00'),
                'total_contracreditos': Decimal('0.00'),
                'presupuesto_modificado': Decimal('0.00'),
                'cdps_certificados_ma': Decimal('0.00'),
                'cdps_certificados_em': Decimal('0.00'),
                'total_cdps_certificados': Decimal('0.00'),
                'ejecutado': Decimal('0.00'),
                'cdps_reservados': Decimal('0.00'),
                'saldo_disponible': Decimal('0.00')
            }
            
            # Crear diccionarios para acumular estado contable actual por código
            ejecutado_acumulado = {}
            cdps_reservados_acumulado = {}
            disponible_acumulado = {}
            
            # Inicializar con valores de rubros de detalle (tipo 'C')
            from apps.presupuestal.infrastructure.models import RubroPresupuestal
            
            for rubro in rubros:
                if rubro.tipo == 'C':
                    # Obtener estado contable actual desde el modelo (incluye liberaciones)
                    try:
                        rubro_modelo = RubroPresupuestal.objects.get(id=rubro.rubro_id)
                        ejecutado_acumulado[rubro.codigo_completo] = rubro_modelo.ejecutado
                        cdps_reservados_acumulado[rubro.codigo_completo] = rubro_modelo.cdps_certificados
                        disponible_acumulado[rubro.codigo_completo] = rubro_modelo.disponible
                    except RubroPresupuestal.DoesNotExist:
                        ejecutado_acumulado[rubro.codigo_completo] = Decimal('0.00')
                        cdps_reservados_acumulado[rubro.codigo_completo] = Decimal('0.00')
                        disponible_acumulado[rubro.codigo_completo] = rubro.presupuesto_modificado
                else:
                    # Inicializar agregadores en 0
                    ejecutado_acumulado[rubro.codigo_completo] = Decimal('0.00')
                    cdps_reservados_acumulado[rubro.codigo_completo] = Decimal('0.00')
                    disponible_acumulado[rubro.codigo_completo] = Decimal('0.00')
            
            # Acumular estado contable de abajo hacia arriba (bottom-up)
            for nivel_actual in range(nivel_max, 0, -1):
                for rubro in rubros:
                    if rubro.nivel == nivel_actual:
                        codigo = rubro.codigo_completo
                        
                        # Buscar el padre inmediato
                        partes = codigo.split('.')
                        if len(partes) > 1:
                            codigo_padre = '.'.join(partes[:-1])
                            
                            # Si el padre existe, acumular valores del hijo
                            if codigo_padre in ejecutado_acumulado:
                                ejecutado_acumulado[codigo_padre] += ejecutado_acumulado.get(codigo, Decimal('0.00'))
                                cdps_reservados_acumulado[codigo_padre] += cdps_reservados_acumulado.get(codigo, Decimal('0.00'))
                                disponible_acumulado[codigo_padre] += disponible_acumulado.get(codigo, Decimal('0.00'))
            
            # Formatear respuesta con CDPs incluidos
            rubros_data = []
            for rubro in rubros:
                if rubro.nivel == 1:
                    totales['presupuesto_inicial'] += rubro.presupuesto_inicial
                    totales['total_adiciones'] += rubro.total_adiciones
                    totales['total_reducciones'] += rubro.total_reducciones
                    totales['total_creditos'] += rubro.creditos
                    totales['total_contracreditos'] += rubro.contracreditos
                    totales['presupuesto_modificado'] += rubro.presupuesto_modificado
                
                # Obtener CDPs certificados HISTÓRICOS desde el diccionario acumulado
                cdps_historico_ma = cdps_ma_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
                cdps_historico_em = cdps_em_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
                cdps_historico_total = cdps_historico_ma + cdps_historico_em
                
                # Obtener estado contable ACTUAL (incluye efecto de liberaciones)
                ejecutado_actual = ejecutado_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
                cdps_reservados_actual = cdps_reservados_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
                disponible_actual = disponible_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
                
                # CORRECCIÓN: Usar disponible REAL del modelo (refleja liberaciones)
                saldo_disponible = disponible_actual
                
                if rubro.nivel == 1:
                    totales['cdps_certificados_ma'] += cdps_historico_ma
                    totales['cdps_certificados_em'] += cdps_historico_em
                    totales['total_cdps_certificados'] += cdps_historico_total
                    totales['ejecutado'] += ejecutado_actual
                    totales['cdps_reservados'] += cdps_reservados_actual
                    totales['saldo_disponible'] += saldo_disponible
                
                rubros_data.append({
                    'id': rubro.rubro_id,
                    'codigo': rubro.codigo_completo,
                    'nombre': rubro.nombre_cuenta,
                    'nivel': rubro.nivel,
                    'tipo': rubro.tipo,
                    'presupuesto_inicial': m2(rubro.presupuesto_inicial),
                    'adiciones': {
                        'ma': m2(rubro.adiciones_ma),
                        'em': m2(rubro.adiciones_em),
                        'total': m2(rubro.total_adiciones)
                    },
                    'reducciones': {
                        'ma': m2(rubro.reducciones_ma),
                        'em': m2(rubro.reducciones_em),
                        'total': m2(rubro.total_reducciones)
                    },
                    'traslados': {
                        'creditos': m2(rubro.creditos),
                        'contracreditos': m2(rubro.contracreditos)
                    },
                    'presupuesto_modificado': m2(rubro.presupuesto_modificado),
                    # CDPs certificados históricos (actividad de certificación)
                    'cdps_certificados': {
                        'ma': m2(cdps_historico_ma),
                        'em': m2(cdps_historico_em),
                        'total': m2(cdps_historico_total)
                    },
                    # Estado contable actual (incluye liberaciones)
                    'estado_contable': {
                        'ejecutado': m2(ejecutado_actual),
                        'cdps_reservados': m2(cdps_reservados_actual),
                        'disponible': m2(disponible_actual)
                    },
                    # Saldo disponible real (refleja liberaciones)
                    'saldo_disponible': m2(saldo_disponible)
                })
            
            return Response({
                'titulo': 'Reporte de Disponibilidad Presupuestal',
                'subtitulo': 'Apropiación final, CDPs certificados y saldo disponible',
                'periodo': {
                    'meses_anteriores': {
                        'inicio': fecha_ma_inicio_str,
                        'fin': fecha_ma_fin_str
                    } if fecha_ma_inicio_str or fecha_ma_fin_str else None,
                    'este_mes': {
                        'inicio': fecha_em_inicio_str or f'{vigencia}-01-01',
                        'fin': fecha_em_fin_str or f'{vigencia}-12-31'
                    }
                },
                'vigencia': vigencia,
                'totales': {
                    'presupuesto_inicial': m2(totales['presupuesto_inicial']),
                    'total_adiciones': m2(totales['total_adiciones']),
                    'total_reducciones': m2(totales['total_reducciones']),
                    'total_creditos': m2(totales['total_creditos']),
                    'total_contracreditos': m2(totales['total_contracreditos']),
                    'presupuesto_modificado': m2(totales['presupuesto_modificado']),
                    'cdps_certificados_ma': m2(totales['cdps_certificados_ma']),
                    'cdps_certificados_em': m2(totales['cdps_certificados_em']),
                    'total_cdps_certificados': m2(totales['total_cdps_certificados']),
                    'ejecutado': m2(totales['ejecutado']),
                    'cdps_reservados': m2(totales['cdps_reservados']),
                    'saldo_disponible': m2(totales['saldo_disponible'])
                },
                'rubros': rubros_data
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReporteRegistroPresupuestalView(APIView):
    """
    GET /api/presupuestal/reportes/registro/
    
    Genera el reporte de registro presupuestal (RPs expedidos).
    Incluye: Apropiación final, RPs expedidos y saldo por ejecutar.
    
    Query Parameters:
        - vigencia: Año fiscal (requerido)
        - fecha_ma_inicio: Fecha inicio Meses Anteriores (formato YYYY-MM-DD)
        - fecha_ma_fin: Fecha fin Meses Anteriores (formato YYYY-MM-DD)
        - fecha_em_inicio: Fecha inicio Este Mes/Período (formato YYYY-MM-DD)
        - fecha_em_fin: Fecha fin Este Mes/Período (formato YYYY-MM-DD)
        - incluir_jerarquia: Si incluir cálculos jerárquicos (default: true)
    
    Response:
        {
            "titulo": "Reporte de Registro Presupuestal",
            "periodo": {...},
            "vigencia": 2025,
            "totales": {
                "presupuesto_inicial": 227200000,
                "total_adiciones": 560000,
                "total_reducciones": 0,
                "total_creditos": 0,
                "total_contracreditos": 0,
                "presupuesto_modificado": 227760000,
                "rps_expedidos_ma": 50000000,
                "rps_expedidos_em": 10000000,
                "total_rps_expedidos": 60000000,
                "saldo_por_ejecutar": 167760000
            },
            "rubros": [...]
        }
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from django.db.models import Sum, Q
        from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal, RPDetalleRubro
        
        try:
            # Obtener parámetros
            vigencia = request.query_params.get('vigencia')
            if not vigencia:
                return Response(
                    {'error': 'El parámetro vigencia es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            vigencia = int(vigencia)
            
            # Parsear fechas M.A./E.M.
            fecha_ma_inicio_str = request.query_params.get('fecha_ma_inicio')
            fecha_ma_fin_str = request.query_params.get('fecha_ma_fin')
            fecha_em_inicio_str = request.query_params.get('fecha_em_inicio')
            fecha_em_fin_str = request.query_params.get('fecha_em_fin')
            
            fecha_ma_inicio = None
            fecha_ma_fin = None
            fecha_em_inicio = None
            fecha_em_fin = None
            
            if fecha_ma_inicio_str:
                fecha_ma_inicio = datetime.strptime(fecha_ma_inicio_str, '%Y-%m-%d').date()
            if fecha_ma_fin_str:
                fecha_ma_fin = datetime.strptime(fecha_ma_fin_str, '%Y-%m-%d').date()
            if fecha_em_inicio_str:
                fecha_em_inicio = datetime.strptime(fecha_em_inicio_str, '%Y-%m-%d').date()
            if fecha_em_fin_str:
                fecha_em_fin = datetime.strptime(fecha_em_fin_str, '%Y-%m-%d').date()
            
            # Verificar empresa del usuario
            if not hasattr(request.user, 'empresa') or not request.user.empresa:
                return Response(
                    {'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            empresa_id = request.user.empresa.id
            
            # Obtener datos de modificaciones (apropiación final)
            rubros = SaldoPresupuestalService.obtener_reporte_modificaciones(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto='GASTO',  # Solo gastos tienen RPs
                fecha_ma_inicio=fecha_ma_inicio,
                fecha_ma_fin=fecha_ma_fin,
                fecha_em_inicio=fecha_em_inicio,
                fecha_em_fin=fecha_em_fin
            )
            
            # Calcular totales jerárquicos
            incluir_jerarquia = request.query_params.get('incluir_jerarquia', 'true').lower() == 'true'
            if incluir_jerarquia:
                rubros = SaldoPresupuestalService.calcular_totales_jerarquicos(rubros)
            
            # Ordenar por código
            rubros.sort(key=lambda x: x.codigo_completo)
            
            # Consultar RPs expedidos por rubro
            # RPs expedidos de Meses Anteriores (M.A.)
            rps_ma_por_rubro = {}
            if fecha_ma_inicio or fecha_ma_fin:
                filtro_ma = Q(
                    rp__estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO'],
                    rp__vigencia_fiscal=vigencia,
                    rp__empresa_id=empresa_id,
                    rp__activo=True
                )
                if fecha_ma_inicio:
                    filtro_ma &= Q(rp__fecha_expedicion__gte=fecha_ma_inicio)
                if fecha_ma_fin:
                    filtro_ma &= Q(rp__fecha_expedicion__lte=fecha_ma_fin)
                
                rps_ma = RPDetalleRubro.objects.filter(
                    filtro_ma
                ).values('rubro_presupuestal_id').annotate(
                    total=Sum('valor')
                )
                
                for detalle in rps_ma:
                    rubro_id = detalle['rubro_presupuestal_id']
                    if rubro_id:
                        rps_ma_por_rubro[rubro_id] = detalle['total'] or Decimal('0.00')
            
            # RPs expedidos de Este Mes/Período (E.M.)
            rps_em_por_rubro = {}
            if fecha_em_inicio or fecha_em_fin:
                filtro_em = Q(
                    rp__estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO'],
                    rp__vigencia_fiscal=vigencia,
                    rp__empresa_id=empresa_id,
                    rp__activo=True
                )
                if fecha_em_inicio:
                    filtro_em &= Q(rp__fecha_expedicion__gte=fecha_em_inicio)
                if fecha_em_fin:
                    filtro_em &= Q(rp__fecha_expedicion__lte=fecha_em_fin)
                
                rps_em = RPDetalleRubro.objects.filter(
                    filtro_em
                ).values('rubro_presupuestal_id').annotate(
                    total=Sum('valor')
                )
                
                for detalle in rps_em:
                    rubro_id = detalle['rubro_presupuestal_id']
                    if rubro_id:
                        rps_em_por_rubro[rubro_id] = detalle['total'] or Decimal('0.00')
            
            # Calcular totales jerárquicos para RPs (bottom-up)
            # Crear diccionarios para acumular RPs por código de rubro
            rps_ma_acumulado = {}
            rps_em_acumulado = {}
            
            # Inicializar con valores de rubros de detalle (tipo 'C')
            for rubro in rubros:
                if rubro.tipo == 'C':
                    rps_ma_acumulado[rubro.codigo_completo] = rps_ma_por_rubro.get(rubro.rubro_id, Decimal('0.00'))
                    rps_em_acumulado[rubro.codigo_completo] = rps_em_por_rubro.get(rubro.rubro_id, Decimal('0.00'))
                else:
                    # Inicializar agregadores en 0
                    rps_ma_acumulado[rubro.codigo_completo] = Decimal('0.00')
                    rps_em_acumulado[rubro.codigo_completo] = Decimal('0.00')
            
            # Obtener nivel máximo
            nivel_max = max(r.nivel for r in rubros) if rubros else 0
            
            # Acumular de abajo hacia arriba (bottom-up)
            for nivel_actual in range(nivel_max, 0, -1):
                for rubro in rubros:
                    if rubro.nivel == nivel_actual:
                        codigo = rubro.codigo_completo
                        
                        # Buscar el padre inmediato
                        partes = codigo.split('.')
                        if len(partes) > 1:
                            codigo_padre = '.'.join(partes[:-1])
                            
                            # Si el padre existe, acumular valores del hijo
                            if codigo_padre in rps_ma_acumulado:
                                rps_ma_acumulado[codigo_padre] += rps_ma_acumulado.get(codigo, Decimal('0.00'))
                                rps_em_acumulado[codigo_padre] += rps_em_acumulado.get(codigo, Decimal('0.00'))
            
            # Calcular totales generales
            totales = {
                'presupuesto_inicial': Decimal('0.00'),
                'total_adiciones': Decimal('0.00'),
                'total_reducciones': Decimal('0.00'),
                'total_creditos': Decimal('0.00'),
                'total_contracreditos': Decimal('0.00'),
                'presupuesto_modificado': Decimal('0.00'),
                'rps_expedidos_ma': Decimal('0.00'),
                'rps_expedidos_em': Decimal('0.00'),
                'total_rps_expedidos': Decimal('0.00'),
                'saldo_por_ejecutar': Decimal('0.00')
            }
            
            # Formatear respuesta con RPs incluidos
            rubros_data = []
            for rubro in rubros:
                if rubro.nivel == 1:
                    totales['presupuesto_inicial'] += rubro.presupuesto_inicial
                    totales['total_adiciones'] += rubro.total_adiciones
                    totales['total_reducciones'] += rubro.total_reducciones
                    totales['total_creditos'] += rubro.creditos
                    totales['total_contracreditos'] += rubro.contracreditos
                    totales['presupuesto_modificado'] += rubro.presupuesto_modificado
                
                # Obtener RPs expedidos de este rubro desde el diccionario acumulado
                rps_ma = rps_ma_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
                rps_em = rps_em_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
                rps_total = rps_ma + rps_em
                
                # Calcular saldo por ejecutar
                saldo_por_ejecutar = rubro.presupuesto_modificado - rps_total
                
                if rubro.nivel == 1:
                    totales['rps_expedidos_ma'] += rps_ma
                    totales['rps_expedidos_em'] += rps_em
                    totales['total_rps_expedidos'] += rps_total
                    totales['saldo_por_ejecutar'] += saldo_por_ejecutar
                
                rubros_data.append({
                    'id': rubro.rubro_id,
                    'codigo': rubro.codigo_completo,
                    'nombre': rubro.nombre_cuenta,
                    'nivel': rubro.nivel,
                    'tipo': rubro.tipo,
                    'presupuesto_inicial': m2(rubro.presupuesto_inicial),
                    'adiciones': {
                        'ma': m2(rubro.adiciones_ma),
                        'em': m2(rubro.adiciones_em),
                        'total': m2(rubro.total_adiciones)
                    },
                    'reducciones': {
                        'ma': m2(rubro.reducciones_ma),
                        'em': m2(rubro.reducciones_em),
                        'total': m2(rubro.total_reducciones)
                    },
                    'traslados': {
                        'creditos': m2(rubro.creditos),
                        'contracreditos': m2(rubro.contracreditos)
                    },
                    'presupuesto_modificado': m2(rubro.presupuesto_modificado),
                    'rps_expedidos': {
                        'ma': m2(rps_ma),
                        'em': m2(rps_em),
                        'total': m2(rps_total)
                    },
                    'saldo_por_ejecutar': m2(saldo_por_ejecutar)
                })
            
            return Response({
                'titulo': 'Reporte de Registro Presupuestal',
                'subtitulo': 'Apropiación final, RPs expedidos y saldo por ejecutar',
                'periodo': {
                    'meses_anteriores': {
                        'inicio': fecha_ma_inicio_str,
                        'fin': fecha_ma_fin_str
                    } if fecha_ma_inicio_str or fecha_ma_fin_str else None,
                    'este_mes': {
                        'inicio': fecha_em_inicio_str or f'{vigencia}-01-01',
                        'fin': fecha_em_fin_str or f'{vigencia}-12-31'
                    }
                },
                'vigencia': vigencia,
                'totales': {
                    'presupuesto_inicial': m2(totales['presupuesto_inicial']),
                    'total_adiciones': m2(totales['total_adiciones']),
                    'total_reducciones': m2(totales['total_reducciones']),
                    'total_creditos': m2(totales['total_creditos']),
                    'total_contracreditos': m2(totales['total_contracreditos']),
                    'presupuesto_modificado': m2(totales['presupuesto_modificado']),
                    'rps_expedidos_ma': m2(totales['rps_expedidos_ma']),
                    'rps_expedidos_em': m2(totales['rps_expedidos_em']),
                    'total_rps_expedidos': m2(totales['total_rps_expedidos']),
                    'saldo_por_ejecutar': m2(totales['saldo_por_ejecutar'])
                },
                'rubros': rubros_data
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SaldoActualizadoRubroView(APIView):
    """
    GET /api/presupuestal/reportes/saldo-rubro/{rubro_id}/
    
    Obtiene el saldo actualizado de un rubro específico.
    Esta es la función principal que deben usar CDPs, RPs, obligaciones y pagos.
    
    Query Parameters:
        - vigencia: Año fiscal (requerido)
    
    Response:
        {
            "rubro_id": 123,
            "codigo_completo": "2.1.1.01",
            "nombre_cuenta": "Gastos de Personal",
            "tipo_presupuesto": "GASTO",
            "presupuesto_inicial": 100000000,
            "presupuesto_modificado": 105000000,
            "ejecutado": 50000000,
            "disponible": 55000000,
            "modificaciones": {
                "adiciones": 10000000,
                "reducciones": 5000000,
                "creditos": 2000000,
                "contracreditos": 2000000
            }
        }
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, rubro_id):
        try:
            vigencia = request.query_params.get('vigencia')
            if not vigencia:
                return Response(
                    {'error': 'El parámetro vigencia es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            vigencia = int(vigencia)
            empresa_id = None
            
            if hasattr(request.user, 'empresa') and request.user.empresa:
                empresa_id = request.user.empresa.id
            
            saldo = SaldoPresupuestalService.obtener_saldo_actualizado(
                rubro_id=int(rubro_id),
                vigencia=vigencia,
                empresa_id=empresa_id
            )
            
            return Response({
                'rubro_id': saldo.rubro_id,
                'codigo_completo': saldo.codigo_completo,
                'nombre_cuenta': saldo.nombre_cuenta,
                'tipo_presupuesto': saldo.tipo_presupuesto,
                'presupuesto_inicial': m2(saldo.presupuesto_inicial),
                'presupuesto_modificado': m2(saldo.presupuesto_modificado),
                'ejecutado': m2(saldo.ejecutado),
                'disponible': m2(saldo.disponible),
                'modificaciones': {
                    'adiciones': m2(saldo.total_adiciones),
                    'reducciones': m2(saldo.total_reducciones),
                    'creditos': m2(saldo.total_creditos),
                    'contracreditos': m2(saldo.total_contracreditos)
                }
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Error obteniendo saldo: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class VerificarDisponibilidadView(APIView):
    """
    GET /api/presupuestal/reportes/verificar-disponibilidad/{rubro_id}/
    
    Verifica si hay disponibilidad suficiente para emitir un documento.
    
    Query Parameters:
        - vigencia: Año fiscal (requerido)
        - monto: Monto a verificar (requerido)
    
    Response:
        {
            "disponible": true,
            "saldo_actual": 55000000,
            "monto_solicitado": 10000000,
            "mensaje": "Disponibilidad suficiente. Saldo: $55,000,000.00"
        }
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request, rubro_id):
        try:
            vigencia = request.query_params.get('vigencia')
            monto = request.query_params.get('monto')
            
            if not vigencia:
                return Response(
                    {'error': 'El parámetro vigencia es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not monto:
                return Response(
                    {'error': 'El parámetro monto es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            vigencia = int(vigencia)
            monto_decimal = Decimal(str(monto))
            
            empresa_id = None
            if hasattr(request.user, 'empresa') and request.user.empresa:
                empresa_id = request.user.empresa.id
            
            disponible, saldo_actual, mensaje = SaldoPresupuestalService.verificar_disponibilidad(
                rubro_id=int(rubro_id),
                monto_requerido=monto_decimal,
                vigencia=vigencia,
                empresa_id=empresa_id
            )
            
            return Response({
                'disponible': disponible,
                'saldo_actual': m2(saldo_actual),
                'monto_solicitado': m2(monto_decimal),
                'mensaje': mensaje
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'error': f'Error verificando disponibilidad: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ExportarReporteModificacionesView(APIView):
    """
    POST /api/presupuestal/reportes/exportar-modificaciones/
    
    Exporta el reporte de modificaciones presupuestales a Excel o PDF.
    Incluye encabezado con datos de la empresa y período del reporte.
    
    Para reportes de ejecución de ingresos, incluye además:
    - Saldo inicial, adiciones, reducciones (M.A., E.M., Total)
    - Saldo final (Apropiación Definitiva)
    - Ejecución/Recaudos (M.A., E.M., Total)
    - Presupuesto por Ejecutar
    
    Request Body:
        {
            "tipo_reporte": "modificaciones_ingresos" | "modificaciones_gastos" | "ejecucion_ingresos",
            "vigencia_fiscal": 2025,
            "formato_exportacion": "excel_contraloria" | "pdf_oficial",
            "parametros": {
                "mes_hasta": 11,
                "incluir_detalle": true,
                "incluir_acumulado": true
            }
        }
    
    Response:
        Archivo Excel (.xlsx) o PDF (.pdf) para descarga
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        from django.http import HttpResponse
        from apps.presupuestal.application.use_cases.reportes import (
            ExportarReporteModificacionesUseCase,
            ExportarReporteEjecucionIngresosUseCase,
            ExportarReporteDisponibilidadPresupuestalUseCase,
            ExportarReporteEjecucionGastosUseCase
        )
        
        try:
            # Validar datos de entrada
            tipo_reporte = request.data.get('tipo_reporte')
            vigencia = request.data.get('vigencia_fiscal')
            formato = request.data.get('formato_exportacion', 'excel_contraloria')
            parametros = request.data.get('parametros', {})
            
            if not tipo_reporte:
                return Response(
                    {'error': 'El campo tipo_reporte es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            if not vigencia:
                return Response(
                    {'error': 'El campo vigencia_fiscal es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Verificar empresa del usuario
            if not hasattr(request.user, 'empresa') or not request.user.empresa:
                return Response(
                    {'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            empresa = request.user.empresa
            
            # Determinar tipo de presupuesto
            if tipo_reporte in ['modificaciones_ingresos', 'ejecucion_ingresos']:
                tipo_presupuesto = 'INGRESO'
            else:
                tipo_presupuesto = 'GASTO'
            
            # Obtener mes hasta
            mes_hasta = parametros.get('mes_hasta', 12)
            if not isinstance(mes_hasta, int) or mes_hasta < 1 or mes_hasta > 12:
                mes_hasta = 12
            
            # Determinar formato de salida
            formato_salida = 'excel' if formato == 'excel_contraloria' else 'pdf'
            
            # Ejecutar caso de uso apropiado según tipo de reporte
            if tipo_reporte == 'ejecucion_ingresos':
                # Usar el use case especializado para ejecución de ingresos
                use_case = ExportarReporteEjecucionIngresosUseCase(empresa)
                buffer, filename = use_case.execute(
                    vigencia=int(vigencia),
                    mes_hasta=mes_hasta,
                    formato=formato_salida
                )
            elif tipo_reporte == 'disponibilidad_presupuestal':
                # Usar el use case especializado para disponibilidad presupuestal
                use_case = ExportarReporteDisponibilidadPresupuestalUseCase(empresa)
                buffer, filename = use_case.execute(
                    vigencia=int(vigencia),
                    mes_hasta=mes_hasta,
                    formato=formato_salida
                )
            elif tipo_reporte == 'ejecucion_gastos':
                # Usar el use case especializado para ejecución de gastos
                use_case = ExportarReporteEjecucionGastosUseCase(empresa)
                buffer, filename = use_case.execute(
                    vigencia=int(vigencia),
                    mes_hasta=mes_hasta,
                    formato=formato_salida
                )
            else:
                # Usar el use case genérico de modificaciones
                use_case = ExportarReporteModificacionesUseCase(empresa)
                buffer, filename = use_case.execute(
                    vigencia=int(vigencia),
                    tipo_presupuesto=tipo_presupuesto,
                    mes_hasta=mes_hasta,
                    formato=formato_salida
                )
            
            # Preparar respuesta
            if formato_salida == 'excel':
                content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            else:
                content_type = 'application/pdf'
            
            response = HttpResponse(
                buffer.read(),
                content_type=content_type
            )
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            
            return response
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except ImportError as e:
            return Response(
                {'error': f'Dependencia faltante: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class PreviewReporteModificacionesView(APIView):
    """
    GET /api/presupuestal/reportes/preview-modificaciones/
    
    Obtiene los datos para vista previa del reporte (sin generar archivo).
    
    Query Parameters:
        - vigencia_fiscal: Año fiscal (requerido)
        - tipo_reporte: 'modificaciones_ingresos' o 'modificaciones_gastos' (requerido)
        - mes_hasta: Mes hasta (1-12, default: 12)
    
    Response:
        {
            "empresa": {
                "nombre": "...",
                "nit": "...",
                "direccion": "..."
            },
            "periodo": {
                "vigencia": 2025,
                "mes_hasta": 11,
                "mes_nombre": "Noviembre"
            },
            "datos": [...]
        }
    """
    permission_classes = [IsAuthenticated]
    
    MESES = [
        '', 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
        'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
    ]
    
    def get(self, request):
        import calendar
        
        try:
            # Obtener parámetros
            vigencia = request.query_params.get('vigencia_fiscal')
            tipo_reporte = request.query_params.get('tipo_reporte', 'modificaciones_ingresos')
            mes_hasta = request.query_params.get('mes_hasta', '12')
            
            if not vigencia:
                return Response(
                    {'error': 'El parámetro vigencia_fiscal es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            vigencia = int(vigencia)
            mes_hasta = int(mes_hasta)
            
            if mes_hasta < 1 or mes_hasta > 12:
                mes_hasta = 12
            
            # Verificar empresa del usuario
            if not hasattr(request.user, 'empresa') or not request.user.empresa:
                return Response(
                    {'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            empresa = request.user.empresa
            
            # Determinar tipo de presupuesto
            tipo_presupuesto = 'GASTO' if 'gastos' in tipo_reporte else 'INGRESO'
            
            # Calcular fechas
            ultimo_dia_mes = calendar.monthrange(vigencia, mes_hasta)[1]
            fecha_em_inicio = date(vigencia, mes_hasta, 1)
            fecha_em_fin = date(vigencia, mes_hasta, ultimo_dia_mes)
            
            if mes_hasta > 1:
                ultimo_dia_ma = calendar.monthrange(vigencia, mes_hasta - 1)[1]
                fecha_ma_inicio = date(vigencia, 1, 1)
                fecha_ma_fin = date(vigencia, mes_hasta - 1, ultimo_dia_ma)
            else:
                fecha_ma_inicio = None
                fecha_ma_fin = None
            
            # Obtener datos
            rubros = SaldoPresupuestalService.obtener_reporte_modificaciones(
                empresa_id=empresa.id,
                vigencia=vigencia,
                tipo_presupuesto=tipo_presupuesto,
                fecha_ma_inicio=fecha_ma_inicio,
                fecha_ma_fin=fecha_ma_fin,
                fecha_em_inicio=fecha_em_inicio,
                fecha_em_fin=fecha_em_fin
            )
            
            # Calcular totales jerárquicos
            rubros = SaldoPresupuestalService.calcular_totales_jerarquicos(rubros)
            rubros.sort(key=lambda x: x.codigo_completo)
            
            # Formatear datos
            datos = []
            for rubro in rubros:
                datos.append({
                    'articulo': rubro.codigo_completo,
                    'detalle': rubro.nombre_cuenta,
                    'nivel': rubro.nivel,
                    'tipo': rubro.tipo,
                    'presupuesto_inicial': m2(rubro.presupuesto_inicial),
                    'modificaciones_adiciones_ma': m2(rubro.adiciones_ma),
                    'modificaciones_adiciones_em': m2(rubro.adiciones_em),
                    'modificaciones_adiciones_total': m2(rubro.total_adiciones),
                    'modificaciones_reducciones_ma': m2(rubro.reducciones_ma),
                    'modificaciones_reducciones_em': m2(rubro.reducciones_em),
                    'modificaciones_reducciones_total': m2(rubro.total_reducciones),
                    'presupuesto_modificado': m2(rubro.presupuesto_modificado),
                })
            
            return Response({
                'empresa': {
                    'nombre': empresa.razon_social_o_nombre,
                    'nit': empresa.nit,
                    'direccion': empresa.direccion_completa,
                    'logo_url': empresa.logotipo.url if empresa.logotipo else None
                },
                'periodo': {
                    'vigencia': vigencia,
                    'mes_hasta': mes_hasta,
                    'mes_nombre': self.MESES[mes_hasta],
                    'tipo_presupuesto': tipo_presupuesto
                },
                'datos': datos
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Error obteniendo preview: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReporteCDPsPorRubroView(APIView):
    """
    GET /api/presupuestal/reportes/cdps-por-rubro/
    
    Genera reporte de todos los CDPs que afectan un rubro presupuestal específico.
    Muestra el detalle de cada CDP con su información completa.
    
    Query Parameters:
        - rubro_id: ID del rubro presupuestal (requerido)
        - vigencia: Año fiscal (requerido)
        - estado: Filtro por estado (opcional: ELABORADO, CERTIFICADO, ANULADO)
        - fecha_desde: Fecha inicio (opcional, formato YYYY-MM-DD)
        - fecha_hasta: Fecha fin (opcional, formato YYYY-MM-DD)
    
    Response:
        {
            "titulo": "Reporte de CDPs por Rubro",
            "rubro": {
                "id": 123,
                "codigo_completo": "2.1.2.02.01.005",
                "nombre": "Servicios de Consultoría",
                "presupuesto_inicial": 50000000,
                "presupuesto_actual": 50000000,
                "ejecutado": 15000000,
                "disponible": 35000000
            },
            "vigencia": 2025,
            "estadisticas": {
                "cantidad_cdps": 5,
                "valor_total": 15000000,
                "valor_certificados": 12000000,
                "valor_elaborados": 3000000,
                "valor_anulados": 0
            },
            "cdps": [
                {
                    "id": 1,
                    "numero_cdp": "CDP-2025-0001",
                    "fecha_elaboracion": "2025-01-10",
                    "fecha_expedicion": "2025-01-12",
                    "objeto": "Servicios de consultoría técnica",
                    "valor_cdp": 5000000,
                    "valor_rubro": 5000000,
                    "estado": "CERTIFICADO",
                    "elaborado_por": "Juan Pérez",
                    "es_multirrubro": false,
                    "beneficiario": "Consultoría S.A.S.",
                    "beneficiario_nit": "900123456-1"
                },
                ...
            ]
        }
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from django.db.models import Sum, Q, Case, When, Value, CharField, F, Count, DecimalField
        from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal, CDPDetalle
        from apps.presupuestal.models import RubroPresupuestal
        
        try:
            # Obtener parámetros
            rubro_id = request.query_params.get('rubro_id')
            vigencia = request.query_params.get('vigencia')
            
            if not rubro_id or not vigencia:
                return Response(
                    {'error': 'Los parámetros rubro_id y vigencia son requeridos'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            rubro_id = int(rubro_id)
            vigencia = int(vigencia)
            
            # Filtros opcionales
            estado = request.query_params.get('estado')
            fecha_desde_str = request.query_params.get('fecha_desde')
            fecha_hasta_str = request.query_params.get('fecha_hasta')
            
            fecha_desde = None
            fecha_hasta = None
            
            if fecha_desde_str:
                fecha_desde = datetime.strptime(fecha_desde_str, '%Y-%m-%d').date()
            if fecha_hasta_str:
                fecha_hasta = datetime.strptime(fecha_hasta_str, '%Y-%m-%d').date()
            
            # Verificar empresa del usuario
            if not hasattr(request.user, 'empresa') or not request.user.empresa:
                return Response(
                    {'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            empresa_id = request.user.empresa.id
            
            # Obtener el rubro
            try:
                rubro = RubroPresupuestal.objects.select_related('empresa').get(
                    id=rubro_id,
                    empresa_id=empresa_id,
                    vigencia=vigencia
                )
            except RubroPresupuestal.DoesNotExist:
                return Response(
                    {'error': 'Rubro no encontrado'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Construir filtro para CDPs
            filtro_cdps = Q(
                rubro_presupuestal_id=rubro_id
            )
            
            # Obtener CDPs que afectan este rubro
            cdp_detalles = CDPDetalle.objects.filter(filtro_cdps).select_related(
                'cdp',
                'cdp__empresa',
                'cdp__elaborado_por',
                'cdp__responsable_presupuesto',
                'rubro_presupuestal'
            ).filter(
                cdp__empresa_id=empresa_id,
                cdp__vigencia_fiscal=vigencia
            )
            
            # Aplicar filtros adicionales
            if estado:
                cdp_detalles = cdp_detalles.filter(cdp__estado=estado)
            if fecha_desde:
                cdp_detalles = cdp_detalles.filter(cdp__fecha_elaboracion__gte=fecha_desde)
            if fecha_hasta:
                cdp_detalles = cdp_detalles.filter(cdp__fecha_elaboracion__lte=fecha_hasta)
            
            # Ordenar por fecha
            cdp_detalles = cdp_detalles.order_by('-cdp__fecha_elaboracion', '-cdp__numero_cdp')
            
            # Calcular estadísticas
            stats_query = cdp_detalles.aggregate(
                cantidad_cdps=Count('cdp_id', distinct=True),
                valor_historico=Sum('valor'),  # Valor ORIGINAL de los CDPs (inmutable)
                valor_certificados=Sum(
                    Case(
                        When(cdp__estado='CERTIFICADO', then='valor'),
                        default=Value(0),
                        output_field=DecimalField()
                    )
                ),
                valor_elaborados=Sum(
                    Case(
                        When(cdp__estado='ELABORADO', then='valor'),
                        default=Value(0),
                        output_field=DecimalField()
                    )
                ),
                valor_anulados=Sum(
                    Case(
                        When(cdp__estado='ANULADO', then='valor'),
                        default=Value(0),
                        output_field=DecimalField()
                    )
                )
            )
            
            # Calcular Valor REAL considerando liberaciones
            # El valor real es el ejecutado actual en RPs basados en estos CDPs
            from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal, RPDetalleRubro
            
            # Calcular valor ejecutado en RPs por rubro (después de liberaciones)
            valor_ejecutado_rps = RPDetalleRubro.objects.filter(
                rubro_presupuestal_id=rubro_id,
                rp__estado__in=['EXPEDIDO', 'ANULADO']  # Solo RPs expedidos o anulados
            ).aggregate(
                total_ejecutado=Sum(
                    Case(
                        When(rp__estado='EXPEDIDO', then='valor'),
                        When(rp__estado='ANULADO', then=Value(0)),  # RPs anulados no cuentan
                        default=Value(0),
                        output_field=DecimalField()
                    )
                )
            )
            
            valor_real = valor_ejecutado_rps['total_ejecutado'] or Decimal('0.00')
            valor_historico = stats_query['valor_historico'] or Decimal('0.00')
            liberaciones = valor_historico - valor_real
            
            # Formatear CDPs
            cdps_data = []
            cdps_procesados = set()
            
            for detalle in cdp_detalles:
                cdp = detalle.cdp
                
                # Evitar duplicados si un CDP tiene múltiples detalles del mismo rubro
                if cdp.id in cdps_procesados:
                    continue
                cdps_procesados.add(cdp.id)
                
                # Verificar si es multirrubro
                cantidad_rubros = cdp.detalles.count()
                es_multirrubro = cantidad_rubros > 1
                
                # Obtener valor total del CDP en este rubro
                valor_rubro = cdp.detalles.filter(
                    rubro_presupuestal_id=rubro_id
                ).aggregate(total=Sum('valor'))['total'] or Decimal('0.00')
                
                # Información del responsable de presupuesto (no confundir con beneficiario final)
                responsable_nombre = None
                responsable_nit = None
                if cdp.responsable_presupuesto:
                    responsable_nombre = cdp.responsable_presupuesto.nombre_completo
                    responsable_nit = cdp.responsable_presupuesto.numero_identificacion
                
                cdps_data.append({
                    'id': cdp.id,
                    'numero_cdp': cdp.numero_cdp,
                    'fecha_elaboracion': cdp.fecha_elaboracion.strftime('%Y-%m-%d') if cdp.fecha_elaboracion else None,
                    'fecha_expedicion': cdp.fecha_expedicion.strftime('%Y-%m-%d') if cdp.fecha_expedicion else None,
                    'objeto': cdp.objeto_gasto,
                    'valor_cdp': m2(cdp.valor_total),
                    'valor_rubro': m2(valor_rubro),
                    'estado': cdp.estado,
                    'elaborado_por': cdp.elaborado_por.get_full_name() if cdp.elaborado_por else None,
                    'es_multirrubro': es_multirrubro,
                    'cantidad_rubros': cantidad_rubros,
                    'responsable_presupuesto': responsable_nombre,
                    'responsable_nit': responsable_nit,
                    'observaciones': cdp.observaciones,
                    'motivo_anulacion': cdp.motivo_anulacion if cdp.estado == 'ANULADO' else None
                })
            
            # Obtener saldo actualizado del rubro
            saldo_rubro = SaldoPresupuestalService.obtener_saldo_actualizado(
                rubro_id=rubro_id,
                empresa_id=empresa_id,
                vigencia=vigencia
            )
            
            return Response({
                'titulo': 'Reporte de CDPs por Rubro',
                'rubro': {
                    'id': rubro.id,
                    'codigo_completo': rubro.codigo_completo,
                    'nombre': rubro.nombre_cuenta,
                    'presupuesto_inicial': m2(rubro.presupuesto_inicial or Decimal('0.00')),
                    'presupuesto_actual': m2(saldo_rubro.presupuesto_modificado),
                    'ejecutado': m2(saldo_rubro.ejecutado),
                    'disponible': m2(saldo_rubro.disponible)
                },
                'vigencia': vigencia,
                'periodo': {
                    'fecha_desde': fecha_desde_str,
                    'fecha_hasta': fecha_hasta_str
                } if fecha_desde_str or fecha_hasta_str else None,
                'filtros': {
                    'estado': estado
                } if estado else None,
                'estadisticas': {
                    'cantidad_cdps': stats_query['cantidad_cdps'] or 0,
                    'valor_historico': m2(valor_historico),  # Valor ORIGINAL de los CDPs
                    'valor_real': m2(valor_real),  # Valor DESPUÉS de liberaciones (ejecutado en RPs)
                    'liberaciones': m2(liberaciones),  # Diferencia liberada
                    'valor_total': m2(valor_historico),  # Mantener para compatibilidad
                    'valor_certificados': m2(stats_query['valor_certificados'] or Decimal('0.00')),
                    'valor_elaborados': m2(stats_query['valor_elaborados'] or Decimal('0.00')),
                    'valor_anulados': m2(stats_query['valor_anulados'] or Decimal('0.00'))
                },
                'cdps': cdps_data
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReporteRPsPorRubroView(APIView):
    """
    GET /api/presupuestal/reportes/rps-por-rubro/
    
    Genera reporte de todos los RPs que afectan un rubro presupuestal específico.
    Muestra el detalle de cada RP con su información completa.
    
    Query Parameters:
        - rubro_id: ID del rubro presupuestal (requerido)
        - vigencia: Año fiscal (requerido)
        - estado: Filtro por estado (opcional: BORRADOR, EXPEDIDO, ANULADO, EJECUTADO, PARCIALMENTE_EJECUTADO)
        - tipo_contrato: Filtro por tipo de contrato (opcional)
        - fecha_desde: Fecha inicio (opcional, formato YYYY-MM-DD)
        - fecha_hasta: Fecha fin (opcional, formato YYYY-MM-DD)
    
    Response:
        {
            "titulo": "Reporte de RPs por Rubro",
            "rubro": {
                "id": 123,
                "codigo_completo": "2.1.2.02.01.005",
                "nombre": "Servicios de Consultoría",
                "presupuesto_inicial": 50000000,
                "presupuesto_actual": 50000000,
                "comprometido_cdps": 15000000,
                "comprometido_rps": 12000000
            },
            "vigencia": 2025,
            "estadisticas": {
                "cantidad_rps": 5,
                "valor_total": 12000000,
                "valor_expedidos": 10000000,
                "valor_borradores": 2000000,
                "valor_anulados": 0,
                "valor_ejecutados": 8000000,
                "valor_parcialmente_ejecutados": 2000000,
                "cantidad_contratos": 5,
                "valor_obligado_total": 6000000,
                "saldo_por_obligar_total": 6000000
            },
            "rps": [
                {
                    "id": 1,
                    "numero_rp": "RP-2025-0001",
                    "fecha_creacion": "2025-01-10",
                    "fecha_expedicion": "2025-01-12",
                    "objeto_contractual": "Servicios de consultoría técnica",
                    "tipo_contrato": "PRESTACION_SERVICIOS",
                    "valor_total_rp": 5000000,
                    "valor_rubro": 5000000,
                    "estado": "EXPEDIDO",
                    "beneficiario_nombre": "Consultor S.A.S.",
                    "beneficiario_documento": "900123456-1",
                    "es_multirrubro": false,
                    "cantidad_rubros": 1,
                    "cdp_numero": "CDP-2025-0001",
                    "cdp_fecha": "2025-01-10",
                    "numero_obligaciones": 2,
                    "valor_obligado": 3000000,
                    "saldo_por_obligar": 2000000
                },
                ...
            ]
        }
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from django.db.models import Sum, Q, Case, When, Value, CharField, F, Count, DecimalField
        from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal, RPDetalleRubro, RPDetalleCDP
        from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal
        from apps.presupuestal.models import RubroPresupuestal
        
        try:
            # Obtener parámetros
            rubro_id = request.query_params.get('rubro_id')
            vigencia = request.query_params.get('vigencia')
            
            if not rubro_id or not vigencia:
                return Response(
                    {'error': 'Los parámetros rubro_id y vigencia son requeridos'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            rubro_id = int(rubro_id)
            vigencia = int(vigencia)
            
            # Filtros opcionales
            estado = request.query_params.get('estado')
            tipo_contrato = request.query_params.get('tipo_contrato')
            fecha_desde_str = request.query_params.get('fecha_desde')
            fecha_hasta_str = request.query_params.get('fecha_hasta')
            
            fecha_desde = None
            fecha_hasta = None
            
            if fecha_desde_str:
                fecha_desde = datetime.strptime(fecha_desde_str, '%Y-%m-%d').date()
            if fecha_hasta_str:
                fecha_hasta = datetime.strptime(fecha_hasta_str, '%Y-%m-%d').date()
            
            # Verificar empresa del usuario
            if not hasattr(request.user, 'empresa') or not request.user.empresa:
                return Response(
                    {'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            empresa_id = request.user.empresa.id
            
            # Obtener el rubro
            try:
                rubro = RubroPresupuestal.objects.select_related('empresa').get(
                    id=rubro_id,
                    empresa_id=empresa_id,
                    vigencia=vigencia
                )
            except RubroPresupuestal.DoesNotExist:
                return Response(
                    {'error': 'Rubro no encontrado'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Construir filtro para RPs
            filtro_rps = Q(
                rubro_presupuestal_id=rubro_id
            )
            
            # Obtener RPs que afectan este rubro a través de RPDetalleRubro
            rp_detalles = RPDetalleRubro.objects.filter(filtro_rps).select_related(
                'rp',
                'rp__empresa',
                'rp__beneficiario',
                'rubro_presupuestal'
            ).filter(
                rp__empresa_id=empresa_id,
                rp__vigencia_fiscal=vigencia,
                rp__activo=True
            )
            
            # Aplicar filtros adicionales
            if estado:
                rp_detalles = rp_detalles.filter(rp__estado=estado)
            if tipo_contrato:
                rp_detalles = rp_detalles.filter(rp__tipo_contrato=tipo_contrato)
            if fecha_desde:
                rp_detalles = rp_detalles.filter(
                    Q(rp__fecha_expedicion__gte=fecha_desde) | 
                    Q(rp__fecha_expedicion__isnull=True, rp__created_at__gte=fecha_desde)
                )
            if fecha_hasta:
                rp_detalles = rp_detalles.filter(
                    Q(rp__fecha_expedicion__lte=fecha_hasta) | 
                    Q(rp__fecha_expedicion__isnull=True, rp__created_at__lte=fecha_hasta)
                )
            
            # Ordenar por fecha
            rp_detalles = rp_detalles.order_by('-rp__fecha_expedicion', '-rp__numero_rp')
            
            # Calcular estadísticas
            stats_query = rp_detalles.aggregate(
                cantidad_rps=Count('rp_id', distinct=True),
                valor_total=Sum('valor'),
                valor_expedidos=Sum(
                    Case(
                        When(rp__estado='EXPEDIDO', then='valor'),
                        default=Value(0),
                        output_field=DecimalField()
                    )
                ),
                valor_borradores=Sum(
                    Case(
                        When(rp__estado='BORRADOR', then='valor'),
                        default=Value(0),
                        output_field=DecimalField()
                    )
                ),
                valor_anulados=Sum(
                    Case(
                        When(rp__estado='ANULADO', then='valor'),
                        default=Value(0),
                        output_field=DecimalField()
                    )
                ),
                valor_ejecutados=Sum(
                    Case(
                        When(rp__estado='EJECUTADO', then='valor'),
                        default=Value(0),
                        output_field=DecimalField()
                    )
                ),
                valor_parcialmente_ejecutados=Sum(
                    Case(
                        When(rp__estado='PARCIALMENTE_EJECUTADO', then='valor'),
                        default=Value(0),
                        output_field=DecimalField()
                    )
                )
            )
            
            # Formatear RPs
            rps_data = []
            rps_procesados = set()
            
            for detalle in rp_detalles:
                rp = detalle.rp
                
                # Evitar duplicados si un RP tiene múltiples detalles del mismo rubro
                if rp.id in rps_procesados:
                    continue
                rps_procesados.add(rp.id)
                
                # Verificar si es multirrubro
                cantidad_rubros = rp.detalles_rubro.count()
                es_multirrubro = cantidad_rubros > 1
                
                # Obtener valor total del RP en este rubro
                valor_rubro = rp.detalles_rubro.filter(
                    rubro_presupuestal_id=rubro_id
                ).aggregate(total=Sum('valor'))['total'] or Decimal('0.00')
                
                # Información del beneficiario
                beneficiario_nombre = None
                beneficiario_documento = None
                if rp.beneficiario:
                    beneficiario_nombre = rp.beneficiario.nombre_completo
                    beneficiario_documento = rp.beneficiario.numero_identificacion
                
                # Obtener información del primer CDP relacionado (si existe)
                cdp_numero = None
                cdp_fecha = None
                primer_cdp = rp.cdps.select_related('cdp').first()
                if primer_cdp and primer_cdp.cdp:
                    cdp_numero = primer_cdp.cdp.numero_cdp
                    cdp_fecha = primer_cdp.cdp.fecha_expedicion.strftime('%Y-%m-%d') if primer_cdp.cdp.fecha_expedicion else None
                
                # Obtener información de obligaciones
                obligaciones = ObligacionPresupuestal.objects.filter(
                    rp=rp
                ).aggregate(
                    numero=Count('id'),
                    valor_obligado=Sum('valor_total')
                )
                
                numero_obligaciones = obligaciones['numero'] or 0
                valor_obligado = float(obligaciones['valor_obligado'] or Decimal('0.00'))
                saldo_por_obligar = float(rp.valor_contrato - (obligaciones['valor_obligado'] or Decimal('0.00')))
                
                rps_data.append({
                    'id': rp.id,
                    'numero_rp': rp.numero_rp,
                    'fecha_creacion': rp.created_at.date().strftime('%Y-%m-%d') if rp.created_at else None,
                    'fecha_expedicion': rp.fecha_expedicion.strftime('%Y-%m-%d') if rp.fecha_expedicion else None,
                    'objeto_contractual': rp.objeto_contrato,
                    'tipo_contrato': rp.tipo_contrato,
                    'valor_total_rp': m2(rp.valor_contrato),
                    'valor_rubro': m2(valor_rubro),
                    'estado': rp.estado,
                    'beneficiario_nombre': beneficiario_nombre,
                    'beneficiario_documento': beneficiario_documento,
                    'es_multirrubro': es_multirrubro,
                    'cantidad_rubros': cantidad_rubros,
                    'cdp_numero': cdp_numero,
                    'cdp_fecha': cdp_fecha,
                    'numero_obligaciones': numero_obligaciones,
                    'valor_obligado': valor_obligado,
                    'saldo_por_obligar': saldo_por_obligar if saldo_por_obligar > 0 else 0
                })
            
            # Calcular totales de obligaciones
            rps_ids = [rp['id'] for rp in rps_data]
            obligaciones_totales = ObligacionPresupuestal.objects.filter(
                rp_id__in=rps_ids
            ).aggregate(
                cantidad_contratos=Count('rp_id', distinct=True),
                valor_obligado_total=Sum('valor_total')
            )
            
            # Obtener saldo actualizado del rubro
            saldo_rubro = SaldoPresupuestalService.obtener_saldo_actualizado(
                rubro_id=rubro_id,
                empresa_id=empresa_id,
                vigencia=vigencia
            )
            
            return Response({
                'titulo': 'Reporte de RPs por Rubro',
                'rubro': {
                    'id': rubro.id,
                    'codigo_completo': rubro.codigo_completo,
                    'nombre': rubro.nombre_cuenta,
                    'presupuesto_inicial': m2(rubro.presupuesto_inicial or Decimal('0.00')),
                    'presupuesto_actual': m2(saldo_rubro.presupuesto_modificado),
                    'comprometido_cdps': m2(saldo_rubro.ejecutado),  # CDPs certificados
                    'comprometido_rps': m2(stats_query['valor_total'] or Decimal('0.00'))  # RPs expedidos
                },
                'vigencia': vigencia,
                'periodo': {
                    'fecha_desde': fecha_desde_str,
                    'fecha_hasta': fecha_hasta_str
                } if fecha_desde_str or fecha_hasta_str else None,
                'filtros': {
                    'estado': estado,
                    'tipo_contrato': tipo_contrato
                } if estado or tipo_contrato else None,
                'estadisticas': {
                    'cantidad_rps': stats_query['cantidad_rps'] or 0,
                    'valor_total': m2(stats_query['valor_total'] or Decimal('0.00')),
                    'valor_expedidos': m2(stats_query['valor_expedidos'] or Decimal('0.00')),
                    'valor_borradores': m2(stats_query['valor_borradores'] or Decimal('0.00')),
                    'valor_anulados': m2(stats_query['valor_anulados'] or Decimal('0.00')),
                    'valor_ejecutados': m2(stats_query['valor_ejecutados'] or Decimal('0.00')),
                    'valor_parcialmente_ejecutados': m2(stats_query['valor_parcialmente_ejecutados'] or Decimal('0.00')),
                    'cantidad_contratos': obligaciones_totales['cantidad_contratos'] or 0,
                    'valor_obligado_total': m2(obligaciones_totales['valor_obligado_total'] or Decimal('0.00')),
                    'saldo_por_obligar_total': m2((stats_query['valor_total'] or Decimal('0.00')) - (obligaciones_totales['valor_obligado_total'] or Decimal('0.00')))
                },
                'rps': rps_data
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class ReporteEjecucionGastosView(APIView):
    """
    GET /api/presupuestal/reportes/ejecucion-gastos/
    
    Genera el reporte de ejecución presupuestal de gastos.
    Incluye:
    - Modificaciones (adiciones, reducciones, créditos, contracréditos) con M.A./E.M./Total
    - Apropiación Final
    - Compromisos (RPs) con M.A./E.M./Total
    - Pagos (PPs) con M.A./E.M./Total
    - Saldo Por Pagar
    
    Query Parameters:
        - vigencia: Año fiscal (requerido)
        - fecha_ma_inicio: Fecha inicio Meses Anteriores (formato YYYY-MM-DD)
        - fecha_ma_fin: Fecha fin Meses Anteriores (formato YYYY-MM-DD)
        - fecha_em_inicio: Fecha inicio Este Mes/Período (formato YYYY-MM-DD)
        - fecha_em_fin: Fecha fin Este Mes/Período (formato YYYY-MM-DD)
        - incluir_jerarquia: Si incluir cálculos jerárquicos (default: true)
    
    Response:
        {
            "titulo": "Informe de Ejecución Presupuestal de Gastos",
            "periodo": {...},
            "vigencia": 2025,
            "totales": {
                "presupuesto_inicial": 227200000,
                "total_adiciones": 560000,
                "total_reducciones": 0,
                "total_creditos": 0,
                "total_contracreditos": 0,
                "presupuesto_modificado": 227760000,
                "compromisos_ma": 50000000,
                "compromisos_em": 10000000,
                "total_compromisos": 60000000,
                "pagos_ma": 40000000,
                "pagos_em": 8000000,
                "total_pagos": 48000000,
                "saldo_por_pagar": 12000000
            },
            "rubros": [...]
        }
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from django.db.models import Sum, Q
        from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal, RPDetalleRubro
        from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal
        from apps.presupuestal.infrastructure.models.pagos.pp_detalle_rubro_model import PPDetalleRubro
        
        try:
            # Obtener parámetros
            vigencia = request.query_params.get('vigencia')
            if not vigencia:
                return Response(
                    {'error': 'El parámetro vigencia es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            vigencia = int(vigencia)
            
            # Parsear fechas M.A./E.M.
            fecha_ma_inicio_str = request.query_params.get('fecha_ma_inicio')
            fecha_ma_fin_str = request.query_params.get('fecha_ma_fin')
            fecha_em_inicio_str = request.query_params.get('fecha_em_inicio')
            fecha_em_fin_str = request.query_params.get('fecha_em_fin')
            
            fecha_ma_inicio = None
            fecha_ma_fin = None
            fecha_em_inicio = None
            fecha_em_fin = None
            
            if fecha_ma_inicio_str:
                fecha_ma_inicio = datetime.strptime(fecha_ma_inicio_str, '%Y-%m-%d').date()
            if fecha_ma_fin_str:
                fecha_ma_fin = datetime.strptime(fecha_ma_fin_str, '%Y-%m-%d').date()
            if fecha_em_inicio_str:
                fecha_em_inicio = datetime.strptime(fecha_em_inicio_str, '%Y-%m-%d').date()
            if fecha_em_fin_str:
                fecha_em_fin = datetime.strptime(fecha_em_fin_str, '%Y-%m-%d').date()
            
            # Verificar empresa del usuario
            if not hasattr(request.user, 'empresa') or not request.user.empresa:
                return Response(
                    {'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            empresa_id = request.user.empresa.id
            
            # Obtener datos de modificaciones (apropiación final)
            rubros = SaldoPresupuestalService.obtener_reporte_modificaciones(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto='GASTO',
                fecha_ma_inicio=fecha_ma_inicio,
                fecha_ma_fin=fecha_ma_fin,
                fecha_em_inicio=fecha_em_inicio,
                fecha_em_fin=fecha_em_fin
            )
            
            # Calcular totales jerárquicos
            incluir_jerarquia = request.query_params.get('incluir_jerarquia', 'true').lower() == 'true'
            if incluir_jerarquia:
                rubros = SaldoPresupuestalService.calcular_totales_jerarquicos(rubros)
            
            # Ordenar por código
            rubros.sort(key=lambda x: x.codigo_completo)
            
            # =====================================================
            # PARTE 1: Consultar RPs (Compromisos) expedidos por rubro
            # =====================================================
            rps_ma_por_rubro = {}
            if fecha_ma_inicio or fecha_ma_fin:
                filtro_ma = Q(
                    rp__estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO'],
                    rp__vigencia_fiscal=vigencia,
                    rp__empresa_id=empresa_id,
                    rp__activo=True
                )
                if fecha_ma_inicio:
                    filtro_ma &= Q(rp__fecha_expedicion__gte=fecha_ma_inicio)
                if fecha_ma_fin:
                    filtro_ma &= Q(rp__fecha_expedicion__lte=fecha_ma_fin)
                
                rps_ma = RPDetalleRubro.objects.filter(
                    filtro_ma
                ).values('rubro_presupuestal_id').annotate(
                    total=Sum('valor')
                )
                
                for detalle in rps_ma:
                    rubro_id = detalle['rubro_presupuestal_id']
                    if rubro_id:
                        rps_ma_por_rubro[rubro_id] = detalle['total'] or Decimal('0.00')
            
            # RPs expedidos de Este Mes/Período (E.M.)
            rps_em_por_rubro = {}
            if fecha_em_inicio or fecha_em_fin:
                filtro_em = Q(
                    rp__estado__in=['EXPEDIDO', 'EJECUTADO', 'PARCIALMENTE_EJECUTADO'],
                    rp__vigencia_fiscal=vigencia,
                    rp__empresa_id=empresa_id,
                    rp__activo=True
                )
                if fecha_em_inicio:
                    filtro_em &= Q(rp__fecha_expedicion__gte=fecha_em_inicio)
                if fecha_em_fin:
                    filtro_em &= Q(rp__fecha_expedicion__lte=fecha_em_fin)
                
                rps_em = RPDetalleRubro.objects.filter(
                    filtro_em
                ).values('rubro_presupuestal_id').annotate(
                    total=Sum('valor')
                )
                
                for detalle in rps_em:
                    rubro_id = detalle['rubro_presupuestal_id']
                    if rubro_id:
                        rps_em_por_rubro[rubro_id] = detalle['total'] or Decimal('0.00')
            
            # =====================================================
            # PARTE 2: Consultar PPs (Pagos) por rubro
            # =====================================================
            pps_ma_por_rubro = {}
            if fecha_ma_inicio or fecha_ma_fin:
                filtro_pago_ma = Q(
                    pp__estado='PAGADO',
                    pp__vigencia_fiscal=vigencia,
                    pp__op__rp__empresa_id=empresa_id
                )
                if fecha_ma_inicio:
                    filtro_pago_ma &= Q(pp__fecha_expedicion__gte=fecha_ma_inicio)
                if fecha_ma_fin:
                    filtro_pago_ma &= Q(pp__fecha_expedicion__lte=fecha_ma_fin)
                
                pps_ma = PPDetalleRubro.objects.filter(
                    filtro_pago_ma
                ).values('rubro_presupuestal_id').annotate(
                    total=Sum('valor')
                )
                
                for detalle in pps_ma:
                    rubro_id = detalle['rubro_presupuestal_id']
                    if rubro_id:
                        pps_ma_por_rubro[rubro_id] = detalle['total'] or Decimal('0.00')
            
            # Pagos de Este Mes/Período (E.M.)
            pps_em_por_rubro = {}
            if fecha_em_inicio or fecha_em_fin:
                filtro_pago_em = Q(
                    pp__estado='PAGADO',
                    pp__vigencia_fiscal=vigencia,
                    pp__op__rp__empresa_id=empresa_id
                )
                if fecha_em_inicio:
                    filtro_pago_em &= Q(pp__fecha_expedicion__gte=fecha_em_inicio)
                if fecha_em_fin:
                    filtro_pago_em &= Q(pp__fecha_expedicion__lte=fecha_em_fin)
                
                pps_em = PPDetalleRubro.objects.filter(
                    filtro_pago_em
                ).values('rubro_presupuestal_id').annotate(
                    total=Sum('valor')
                )
                
                for detalle in pps_em:
                    rubro_id = detalle['rubro_presupuestal_id']
                    if rubro_id:
                        pps_em_por_rubro[rubro_id] = detalle['total'] or Decimal('0.00')
            
            # =====================================================
            # PARTE 3: Acumulación jerárquica (bottom-up)
            # =====================================================
            # Diccionarios para acumular valores por código de rubro
            rps_ma_acumulado = {}
            rps_em_acumulado = {}
            pps_ma_acumulado = {}
            pps_em_acumulado = {}
            
            # Inicializar con valores de rubros de detalle (tipo 'C')
            for rubro in rubros:
                if rubro.tipo == 'C':
                    rps_ma_acumulado[rubro.codigo_completo] = rps_ma_por_rubro.get(rubro.rubro_id, Decimal('0.00'))
                    rps_em_acumulado[rubro.codigo_completo] = rps_em_por_rubro.get(rubro.rubro_id, Decimal('0.00'))
                    pps_ma_acumulado[rubro.codigo_completo] = pps_ma_por_rubro.get(rubro.rubro_id, Decimal('0.00'))
                    pps_em_acumulado[rubro.codigo_completo] = pps_em_por_rubro.get(rubro.rubro_id, Decimal('0.00'))
                else:
                    # Inicializar agregadores en 0
                    rps_ma_acumulado[rubro.codigo_completo] = Decimal('0.00')
                    rps_em_acumulado[rubro.codigo_completo] = Decimal('0.00')
                    pps_ma_acumulado[rubro.codigo_completo] = Decimal('0.00')
                    pps_em_acumulado[rubro.codigo_completo] = Decimal('0.00')
            
            # Obtener nivel máximo
            nivel_max = max(r.nivel for r in rubros) if rubros else 0
            
            # Acumular de abajo hacia arriba (bottom-up)
            for nivel_actual in range(nivel_max, 0, -1):
                for rubro in rubros:
                    if rubro.nivel == nivel_actual:
                        codigo = rubro.codigo_completo
                        
                        # Buscar el padre inmediato
                        partes = codigo.split('.')
                        if len(partes) > 1:
                            codigo_padre = '.'.join(partes[:-1])
                            
                            # Si el padre existe, acumular valores del hijo
                            if codigo_padre in rps_ma_acumulado:
                                rps_ma_acumulado[codigo_padre] += rps_ma_acumulado.get(codigo, Decimal('0.00'))
                                rps_em_acumulado[codigo_padre] += rps_em_acumulado.get(codigo, Decimal('0.00'))
                                pps_ma_acumulado[codigo_padre] += pps_ma_acumulado.get(codigo, Decimal('0.00'))
                                pps_em_acumulado[codigo_padre] += pps_em_acumulado.get(codigo, Decimal('0.00'))
            
            # =====================================================
            # PARTE 4: Calcular totales y formatear respuesta
            # =====================================================
            totales = {
                'presupuesto_inicial': Decimal('0.00'),
                'total_adiciones': Decimal('0.00'),
                'total_reducciones': Decimal('0.00'),
                'total_creditos': Decimal('0.00'),
                'total_contracreditos': Decimal('0.00'),
                'presupuesto_modificado': Decimal('0.00'),
                'compromisos_ma': Decimal('0.00'),
                'compromisos_em': Decimal('0.00'),
                'total_compromisos': Decimal('0.00'),
                'pagos_ma': Decimal('0.00'),
                'pagos_em': Decimal('0.00'),
                'total_pagos': Decimal('0.00'),
                'saldo_por_pagar': Decimal('0.00')
            }
            
            rubros_data = []
            for rubro in rubros:
                if rubro.nivel == 1:
                    totales['presupuesto_inicial'] += rubro.presupuesto_inicial
                    totales['total_adiciones'] += rubro.total_adiciones
                    totales['total_reducciones'] += rubro.total_reducciones
                    totales['total_creditos'] += rubro.creditos
                    totales['total_contracreditos'] += rubro.contracreditos
                    totales['presupuesto_modificado'] += rubro.presupuesto_modificado
                
                # Obtener compromisos/RPs de este rubro desde el diccionario acumulado
                rps_ma = rps_ma_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
                rps_em = rps_em_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
                rps_total = rps_ma + rps_em
                
                # Obtener pagos/PPs de este rubro desde el diccionario acumulado
                pps_ma = pps_ma_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
                pps_em = pps_em_acumulado.get(rubro.codigo_completo, Decimal('0.00'))
                pps_total = pps_ma + pps_em
                
                # Calcular saldo por pagar (compromisos - pagos)
                saldo_por_pagar = rps_total - pps_total
                
                if rubro.nivel == 1:
                    totales['compromisos_ma'] += rps_ma
                    totales['compromisos_em'] += rps_em
                    totales['total_compromisos'] += rps_total
                    totales['pagos_ma'] += pps_ma
                    totales['pagos_em'] += pps_em
                    totales['total_pagos'] += pps_total
                    totales['saldo_por_pagar'] += saldo_por_pagar
                
                rubros_data.append({
                    'id': rubro.rubro_id,
                    'codigo': rubro.codigo_completo,
                    'nombre': rubro.nombre_cuenta,
                    'nivel': rubro.nivel,
                    'tipo': rubro.tipo,
                    'presupuesto_inicial': m2(rubro.presupuesto_inicial),
                    'adiciones': {
                        'ma': m2(rubro.adiciones_ma),
                        'em': m2(rubro.adiciones_em),
                        'total': m2(rubro.total_adiciones)
                    },
                    'reducciones': {
                        'ma': m2(rubro.reducciones_ma),
                        'em': m2(rubro.reducciones_em),
                        'total': m2(rubro.total_reducciones)
                    },
                    'traslados': {
                        'creditos': {
                            'ma': m2(rubro.creditos_ma),
                            'em': m2(rubro.creditos_em),
                            'total': m2(rubro.creditos)
                        },
                        'contracreditos': {
                            'ma': m2(rubro.contracreditos_ma),
                            'em': m2(rubro.contracreditos_em),
                            'total': m2(rubro.contracreditos)
                        }
                    },
                    'presupuesto_modificado': m2(rubro.presupuesto_modificado),
                    'compromisos': {
                        'ma': m2(rps_ma),
                        'em': m2(rps_em),
                        'total': m2(rps_total)
                    },
                    'pagos': {
                        'ma': m2(pps_ma),
                        'em': m2(pps_em),
                        'total': m2(pps_total)
                    },
                    'saldo_por_pagar': m2(saldo_por_pagar)
                })
            
            return Response({
                'titulo': 'Informe de Ejecución Presupuestal de Gastos',
                'subtitulo': 'Apropiación, compromisos, pagos y saldo por pagar',
                'periodo': {
                    'meses_anteriores': {
                        'inicio': fecha_ma_inicio_str,
                        'fin': fecha_ma_fin_str
                    } if fecha_ma_inicio_str or fecha_ma_fin_str else None,
                    'este_mes': {
                        'inicio': fecha_em_inicio_str or f'{vigencia}-01-01',
                        'fin': fecha_em_fin_str or f'{vigencia}-12-31'
                    }
                },
                'vigencia': vigencia,
                'totales': {
                    'presupuesto_inicial': m2(totales['presupuesto_inicial']),
                    'total_adiciones': m2(totales['total_adiciones']),
                    'total_reducciones': m2(totales['total_reducciones']),
                    'total_creditos': m2(totales['total_creditos']),
                    'total_contracreditos': m2(totales['total_contracreditos']),
                    'presupuesto_modificado': m2(totales['presupuesto_modificado']),
                    'compromisos_ma': m2(totales['compromisos_ma']),
                    'compromisos_em': m2(totales['compromisos_em']),
                    'total_compromisos': m2(totales['total_compromisos']),
                    'pagos_ma': m2(totales['pagos_ma']),
                    'pagos_em': m2(totales['pagos_em']),
                    'total_pagos': m2(totales['total_pagos']),
                    'saldo_por_pagar': m2(totales['saldo_por_pagar'])
                },
                'rubros': rubros_data
            })
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Error generando reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

