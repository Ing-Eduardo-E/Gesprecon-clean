from rest_framework import viewsets, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from apps.contabilidad.infrastructure.models import (
    TipoComprobante,
    ComprobanteContable,
    TaxonomiaSUI,
    MapeoTaxonomiaSUI,
    ReglaMapeoPUC,
    MapeoPersonalizadoEmpresa
)
from apps.contabilidad.presentation.api.serializers.contabilidad_serializers import (
    TipoComprobanteSerializer,
    ComprobanteContableSerializer,
    TaxonomiaSUISerializer,
    MapeoTaxonomiaSUISerializer,
    ReglaMapeoPUCSerializer,
    MapeoPersonalizadoEmpresaSerializer
)
from apps.contabilidad.domain.services.xbrl_generator_service import XBRLGeneratorService
from datetime import datetime
from apps.comun.utils.empresa_context import get_user_empresa

from apps.contabilidad.presentation.api.views.base import ContabilidadBaseViewSet

# Nota: El CentroCostoViewSet ha sido eliminado de este módulo porque
# los centros de costos ahora se gestionan exclusivamente en el módulo centros_costos
# Vea: apps/centros_costos/presentation/api/views/centros_costos_views.py

class TipoComprobanteViewSet(ContabilidadBaseViewSet):
    queryset = TipoComprobante.objects.all()
    serializer_class = TipoComprobanteSerializer
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(empresa=empresa)
        return self.queryset.none()

class ComprobanteContableViewSet(ContabilidadBaseViewSet):
    queryset = ComprobanteContable.objects.all()
    serializer_class = ComprobanteContableSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['empresa', 'tipo', 'estado', 'fecha', 'vigencia', 'referencia_modulo', 'referencia_id']
    search_fields = ['numero', 'concepto']
    ordering_fields = ['fecha', 'numero']

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return self.queryset.none()
        qs = self.queryset.filter(empresa=empresa)
        vigencia = self.request.query_params.get('vigencia')
        if vigencia:
            qs = qs.filter(vigencia=vigencia)
        return qs

    def perform_create(self, serializer):
        empresa = get_user_empresa(self.request)
        serializer.save(empresa=empresa, creado_por=self.request.user)

    @action(detail=False, methods=['get'])
    def por_modulo(self, request):
        """
        Retorna conteo de comprobantes agrupados por módulo origen (referencia_modulo).
        Usado por el dashboard slider para mostrar actividad por módulo.
        """
        from django.db.models import Count
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)

        vigencia = request.query_params.get('vigencia')
        qs = ComprobanteContable.objects.filter(empresa=empresa)
        if vigencia:
            qs = qs.filter(vigencia=vigencia)

        resumen = (
            qs.values('referencia_modulo')
            .annotate(total=Count('id'))
            .order_by('referencia_modulo')
        )

        # Índice por módulo para acceso O(1)
        por_modulo = {r['referencia_modulo'] or 'MANUAL': r['total'] for r in resumen}

        return Response({
            'success': True,
            'data': {
                'presupuestal': {
                    'causaciones_op': por_modulo.get('PRESUPUESTO_OP', 0),
                    'egresos_pp':     por_modulo.get('PRESUPUESTO_PAGO', 0),
                    'ingresos_rec':   por_modulo.get('PRESUPUESTO_INGRESO_REC', 0),
                    'ingresos_rca':   por_modulo.get('PRESUPUESTO_INGRESO_RCA', 0),
                },
                'nomina': {
                    'causaciones':   por_modulo.get('NOMINA_PERIODO', 0),
                    'egresos':       por_modulo.get('NOMINA_EGRESO', 0),
                    'pila':          por_modulo.get('NOMINA_PILA', 0),
                },
                'manual': por_modulo.get('MANUAL', 0),
                'total':  qs.count(),
            }
        })

    @action(detail=False, methods=['get'])
    def pendientes(self, request):
        """
        Retorna documentos de otros módulos que aún no tienen comprobante contable generado.
        Permite al usuario identificar y generar comprobantes faltantes desde el dashboard.
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)

        vigencia = request.query_params.get('vigencia')
        modulo = request.query_params.get('modulo')  # opcional: filtrar por módulo

        # IDs ya contabilizados por tipo
        def ids_contabilizados(referencia_modulo):
            qs = ComprobanteContable.objects.filter(
                empresa=empresa, referencia_modulo=referencia_modulo
            )
            return set(qs.values_list('referencia_id', flat=True))

        resultado = {}

        if not modulo or modulo == 'presupuestal':
            try:
                from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal, EstadoOP
                from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal, EstadoPP

                ids_op = ids_contabilizados('PRESUPUESTO_OP')
                ops_qs = ObligacionPresupuestal.objects.filter(
                    empresa=empresa, estado=EstadoOP.CAUSADA
                ).exclude(id__in=ids_op)
                if vigencia:
                    ops_qs = ops_qs.filter(vigencia_fiscal=vigencia)

                ids_pp = ids_contabilizados('PRESUPUESTO_PAGO')
                pps_qs = PagoPresupuestal.objects.filter(
                    empresa=empresa, estado=EstadoPP.PAGADO
                ).exclude(id__in=ids_pp)
                if vigencia:
                    pps_qs = pps_qs.filter(vigencia_fiscal=vigencia)

                resultado['presupuestal'] = {
                    'ops_sin_comprobante': ops_qs.count(),
                    'pps_sin_comprobante': pps_qs.count(),
                    'detalle_ops': list(ops_qs.values('id', 'numero_op', 'fecha_causacion', 'valor_total')[:20]),
                    'detalle_pps': list(pps_qs.values('id', 'numero_pp', 'fecha_expedicion', 'valor_pago')[:20]),
                }
            except Exception:
                resultado['presupuestal'] = {'error': 'Módulo presupuestal no disponible'}

        if not modulo or modulo == 'nomina':
            try:
                from apps.nomina.infrastructure.models import PeriodoNomina
                ids_nom = ids_contabilizados('NOMINA_PERIODO')
                nom_qs = PeriodoNomina.objects.filter(
                    empresa=empresa, estado='aprobado'
                ).exclude(id__in=ids_nom)
                if vigencia:
                    nom_qs = nom_qs.filter(anio=vigencia)

                resultado['nomina'] = {
                    'periodos_sin_comprobante': nom_qs.count(),
                    'detalle': list(nom_qs.values('id', 'nombre', 'fecha_inicio', 'fecha_fin')[:20]),
                }
            except Exception:
                resultado['nomina'] = {'error': 'Módulo nómina no disponible'}

        return Response({'success': True, 'data': resultado})

    @action(detail=False, methods=['post'])
    def generar(self, request):
        """
        Genera un comprobante contable para un documento pendiente específico.
        Body: { tipo_documento: str, referencia_id: int }
        tipo_documento válidos: OP, PP, INGRESO_REC, INGRESO_RCA, NOMINA_PERIODO
        """
        from apps.contabilidad.domain.services.motor_contabilidad import MotorContabilidad

        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=status.HTTP_404_NOT_FOUND)

        tipo_documento = request.data.get('tipo_documento')
        referencia_id = request.data.get('referencia_id')

        if not tipo_documento:
            return Response(
                {'success': False, 'message': 'El campo tipo_documento es obligatorio'},
                status=status.HTTP_400_BAD_REQUEST
            )
        if referencia_id is None:
            return Response(
                {'success': False, 'message': 'El campo referencia_id es obligatorio'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Mapa tipo_documento → referencia_modulo
        MAPA_MODULO = {
            'OP':            'PRESUPUESTO_OP',
            'PP':            'PRESUPUESTO_PAGO',
            'INGRESO_REC':   'PRESUPUESTO_INGRESO_REC',
            'INGRESO_RCA':   'PRESUPUESTO_INGRESO_RCA',
            'NOMINA_PERIODO':'NOMINA_PERIODO',
        }

        referencia_modulo = MAPA_MODULO.get(tipo_documento)
        if not referencia_modulo:
            return Response(
                {
                    'success': False,
                    'message': (
                        f"tipo_documento '{tipo_documento}' no válido. "
                        f"Valores aceptados: {', '.join(MAPA_MODULO.keys())}"
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Verificar que no exista ya un comprobante para ese documento
        ya_existe = ComprobanteContable.objects.filter(
            empresa=empresa,
            referencia_modulo=referencia_modulo,
            referencia_id=referencia_id
        ).exists()
        if ya_existe:
            return Response(
                {'success': False, 'message': 'Ya existe un comprobante para este documento'},
                status=status.HTTP_409_CONFLICT
            )

        try:
            if tipo_documento == 'OP':
                from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal
                documento = ObligacionPresupuestal.objects.get(id=referencia_id, empresa=empresa)
                comprobante = MotorContabilidad.generar_asiento_presupuestal(
                    empresa=empresa,
                    documento_presupuestal=documento,
                    tipo_evento='OP'
                )

            elif tipo_documento == 'PP':
                from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal
                documento = PagoPresupuestal.objects.get(id=referencia_id, empresa=empresa)
                comprobante = MotorContabilidad.generar_asiento_pago(
                    empresa=empresa,
                    pago=documento
                )

            elif tipo_documento == 'INGRESO_REC':
                from apps.presupuestal.infrastructure.models.ingresos.ingreso_reconocido_model import IngresoReconocido
                documento = IngresoReconocido.objects.get(id=referencia_id, empresa=empresa)
                comprobante = MotorContabilidad.generar_asiento_ingreso_reconocido(
                    empresa=empresa,
                    reconocimiento=documento
                )

            elif tipo_documento == 'INGRESO_RCA':
                from apps.presupuestal.infrastructure.models.ingresos.ingreso_recaudado_model import IngresoRecaudado
                documento = IngresoRecaudado.objects.get(id=referencia_id, empresa=empresa)
                comprobante = MotorContabilidad.generar_asiento_recaudo(
                    empresa=empresa,
                    recaudo=documento
                )

            elif tipo_documento == 'NOMINA_PERIODO':
                from apps.nomina.infrastructure.models import PeriodoNomina
                periodo = PeriodoNomina.objects.get(id=referencia_id, empresa=empresa)
                comprobante = MotorContabilidad.generar_asiento_nomina(
                    empresa=empresa,
                    periodo=periodo,
                    liquidaciones=periodo.nominas.all()
                )

        except Exception as exc:
            # DoesNotExist sube como ObjectDoesNotExist; cualquier otra excepción
            # (mapeo faltante, cuenta no configurada, etc.) también se captura aquí
            exc_name = type(exc).__name__
            if 'DoesNotExist' in exc_name:
                return Response(
                    {'success': False, 'message': 'Documento no encontrado para esta empresa'},
                    status=status.HTTP_404_NOT_FOUND
                )
            return Response(
                {'success': False, 'message': str(exc)},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {
                'success': True,
                'data': {
                    'comprobante_id': comprobante.id,
                    'numero':         comprobante.numero,
                    'tipo':           str(comprobante.tipo),
                    'concepto':       comprobante.concepto,
                }
            },
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['post'])
    def crear_completo(self, request):
        """Crea un comprobante contable con sus asientos de forma atómica.
        Payload: {tipo, fecha, concepto, vigencia, lineas: [{cuenta_id, debito, credito, descripcion}]}
        """
        from django.db import transaction
        from apps.contabilidad.infrastructure.models import AsientoContable

        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)

        tipo_id = request.data.get('tipo')
        fecha = request.data.get('fecha')
        concepto = request.data.get('concepto', '')
        vigencia = request.data.get('vigencia')
        lineas = request.data.get('lineas', [])

        if not tipo_id:
            return Response({'success': False, 'message': 'El tipo de comprobante es obligatorio'}, status=400)
        if not fecha:
            return Response({'success': False, 'message': 'La fecha es obligatoria'}, status=400)
        if not lineas:
            return Response({'success': False, 'message': 'Debe ingresar al menos una línea'}, status=400)

        try:
            total_d = sum(float(l.get('debito', 0)) for l in lineas)
            total_c = sum(float(l.get('credito', 0)) for l in lineas)
        except (TypeError, ValueError):
            return Response({'success': False, 'message': 'Valores inválidos en las líneas'}, status=400)

        if abs(total_d - total_c) > 0.01:
            return Response({
                'success': False,
                'message': f'Débitos ({total_d:.2f}) ≠ Créditos ({total_c:.2f}). Partida doble no cuadra.'
            }, status=400)

        try:
            with transaction.atomic():
                tipo = TipoComprobante.objects.get(pk=tipo_id, empresa=empresa)
                tipo.consecutivo_actual += 1
                tipo.save(update_fields=['consecutivo_actual'])

                vig = int(vigencia) if vigencia else int(fecha[:4])
                comprobante = ComprobanteContable.objects.create(
                    empresa=empresa,
                    tipo=tipo,
                    numero=tipo.consecutivo_actual,
                    fecha=fecha,
                    concepto=concepto,
                    vigencia=vig,
                    creado_por=request.user
                )

                for linea in lineas:
                    cuenta_id = linea.get('cuenta_id')
                    if not cuenta_id:
                        raise ValueError('Cada línea debe tener cuenta_id')
                    AsientoContable.objects.create(
                        comprobante=comprobante,
                        cuenta_id=cuenta_id,
                        debito=linea.get('debito', 0),
                        credito=linea.get('credito', 0),
                        detalle=linea.get('descripcion', '')
                    )

            return Response(ComprobanteContableSerializer(comprobante).data, status=201)
        except TipoComprobante.DoesNotExist:
            return Response({'success': False, 'message': 'Tipo de comprobante no encontrado'}, status=404)
        except Exception as e:
            return Response({'success': False, 'message': str(e)}, status=400)

from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable
from apps.presupuestal.presentation.serializers.catalogos_serializers import CatalogoContableSerializer

class PlanCuentasViewSet(ContabilidadBaseViewSet):
    queryset = CatalogoContable.objects.all().order_by('codigo')
    serializer_class = CatalogoContableSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    search_fields = ['codigo', 'denominacion']

    def get_queryset(self):
        return self.queryset

    @action(detail=False, methods=['get'])
    def metricas(self, request):
        from django.db.models import Max
        queryset = self.get_queryset()
        total = queryset.count()
        
        # Cuentas de movimiento (ej: 6+ dígitos)
        movimiento = [c for c in queryset if c.es_cuenta_movimiento]
        
        # Niveles máximos
        max_nivel = queryset.aggregate(Max('nivel'))['nivel__max'] or 0

        return Response({
            'total_cuentas': total,
            'cuentas_activas': len(movimiento),
            'total_niveles': max_nivel,
            'cuentas_con_movimiento': len(movimiento)
        })

from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum
from apps.comun.utils.money import m2

class DashboardViewSet(viewsets.ViewSet):
    """ViewSet para el dashboard de contabilidad"""
    permission_classes = [IsAuthenticated]

    def list(self, request):
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)

        from django.db.models import Count
        from apps.contabilidad.infrastructure.models import AsientoContable

        vigencia = request.query_params.get('vigencia')

        qs_comp = ComprobanteContable.objects.filter(empresa=empresa)
        if vigencia:
            qs_comp = qs_comp.filter(vigencia=vigencia)

        total_comprobantes = qs_comp.count()

        balances = AsientoContable.objects.filter(comprobante__empresa=empresa).aggregate(
            total_debito=Sum('debito'),
            total_credito=Sum('credito')
        )

        # Agrupación por módulo origen para el slider del dashboard
        resumen_modulos_raw = (
            qs_comp.values('referencia_modulo')
            .annotate(total=Count('id'))
            .order_by('referencia_modulo')
        )
        por_modulo = {r['referencia_modulo'] or 'MANUAL': r['total'] for r in resumen_modulos_raw}

        return Response({
            'success': True,
            'status': 200,
            'data': {
                'metricas': [
                    {'etiqueta': 'Total Comprobantes', 'valor': total_comprobantes, 'formato': 'numero'},
                    {'etiqueta': 'Balance Débito', 'valor': m2(balances['total_debito'] or 0), 'formato': 'moneda'},
                    {'etiqueta': 'Balance Crédito', 'valor': m2(balances['total_credito'] or 0), 'formato': 'moneda'},
                    {'etiqueta': 'Pendientes', 'valor': qs_comp.filter(estado='BORRADOR').count(), 'formato': 'numero'},
                ],
                'resumen_periodo_actual': {
                    'periodo': vigencia or str(qs_comp.order_by('-vigencia').values_list('vigencia', flat=True).first() or ''),
                    'total_debitos': m2(balances['total_debito'] or 0),
                    'total_creditos': m2(balances['total_credito'] or 0),
                    'saldo': m2((balances['total_debito'] or 0) - (balances['total_credito'] or 0)),
                    'numero_asientos': AsientoContable.objects.filter(comprobante__empresa=empresa).count(),
                    'asientos_pendientes': qs_comp.filter(estado='BORRADOR').count(),
                },
                # Datos para el slider de módulos en el dashboard frontend
                'por_modulo': {
                    'presupuestal': {
                        'causaciones_op': por_modulo.get('PRESUPUESTO_OP', 0),
                        'egresos_pp':     por_modulo.get('PRESUPUESTO_PAGO', 0),
                        'ingresos_rec':   por_modulo.get('PRESUPUESTO_INGRESO_REC', 0),
                        'ingresos_rca':   por_modulo.get('PRESUPUESTO_INGRESO_RCA', 0),
                    },
                    'nomina': {
                        'causaciones': por_modulo.get('NOMINA_PERIODO', 0),
                        'egresos':     por_modulo.get('NOMINA_EGRESO', 0),
                        'pila':        por_modulo.get('NOMINA_PILA', 0),
                    },
                    'manual': por_modulo.get('MANUAL', 0),
                },
                'actividades_recientes': list(
                    qs_comp.select_related('tipo').order_by('-fecha', '-numero')[:5].values(
                        'id', 'numero', 'fecha', 'concepto', 'estado', 'referencia_modulo',
                        'tipo__codigo', 'tipo__nombre'
                    )
                ),
                'alertas': []
            }
        })

class TaxonomiaSUIViewSet(ContabilidadBaseViewSet):
    queryset = TaxonomiaSUI.objects.all()
    serializer_class = TaxonomiaSUISerializer
    
    @action(detail=False, methods=['get'])
    def generar_xbrl(self, request):
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'error': 'Empresa no encontrada'}, status=404)
            
        periodo_inicio = request.query_params.get('fecha_inicio')
        periodo_fin = request.query_params.get('fecha_fin')
        
        if not periodo_inicio or not periodo_fin:
            return Response({'error': 'Se requieren fecha_inicio y fecha_fin'}, status=400)
            
        try:
            inicio = datetime.strptime(periodo_inicio, '%Y-%m-%d').date()
            fin = datetime.strptime(periodo_fin, '%Y-%m-%d').date()
        except ValueError:
            return Response({'error': 'Formato de fecha inválido. use AAAA-MM-DD'}, status=400)
            
        resultado = XBRLGeneratorService.generar_sui_r414(empresa, inicio, fin)
        
        if resultado['success']:
            return Response(resultado)
        else:
            return Response(resultado, status=400)

class MapeoTaxonomiaSUIViewSet(ContabilidadBaseViewSet):
    queryset = MapeoTaxonomiaSUI.objects.all()
    serializer_class = MapeoTaxonomiaSUISerializer

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(empresa=empresa)
        return self.queryset.none()


class ReglaMapeoPUCViewSet(ContabilidadBaseViewSet):
    """
    Reglas globales PUC→Excel SSPD (catálogo compartido).
    GET /reglas-mapeo/?taxonomia=R414
    """
    queryset = ReglaMapeoPUC.objects.all()
    serializer_class = ReglaMapeoPUCSerializer
    pagination_class = None  # catálogo completo en una sola respuesta

    def get_queryset(self):
        qs = self.queryset.filter(es_activo=True)
        taxonomia = self.request.query_params.get('taxonomia')
        if taxonomia:
            qs = qs.filter(taxonomia=taxonomia)
        return qs.order_by('hoja', 'fila')


class MapeoPersonalizadoEmpresaViewSet(ContabilidadBaseViewSet):
    """
    Personalizaciones por empresa de las reglas globales.
    Aislado por tenant (empresa del usuario).
    """
    queryset = MapeoPersonalizadoEmpresa.objects.all()
    serializer_class = MapeoPersonalizadoEmpresaSerializer

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return self.queryset.none()
        qs = self.queryset.filter(empresa=empresa, activo=True)
        taxonomia = self.request.query_params.get('taxonomia')
        if taxonomia:
            qs = qs.filter(regla__taxonomia=taxonomia)
        return qs.select_related('regla')

    def perform_create(self, serializer):
        empresa = get_user_empresa(self.request)
        serializer.save(empresa=empresa)

# ViewSets para Libros Contables
from apps.contabilidad.infrastructure.models import LibroDiario, LibroMayor, LibroAuxiliarBancos
from apps.contabilidad.presentation.api.serializers.contabilidad_serializers import (
    LibroDiarioSerializer,
    LibroMayorSerializer,
    LibroAuxiliarBancosSerializer
)
from apps.contabilidad.domain.services.libros_service import LibrosContablesService

class LibroDiarioViewSet(ContabilidadBaseViewSet):
    """
    ViewSet para el Libro Diario
    Decreto 1693/2023: Libro Principal Obligatorio
    """
    queryset = LibroDiario.objects.all()
    serializer_class = LibroDiarioSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['fecha_registro', 'cuenta']
    search_fields = ['numero_folio', 'descripcion', 'cuenta__codigo', 'cuenta__nombre_cuenta']
    ordering_fields = ['fecha_registro', 'numero_folio']
    ordering = ['-fecha_registro', '-numero_folio']
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(empresa=empresa).select_related('cuenta', 'comprobante')
        return self.queryset.none()
    
    @action(detail=False, methods=['get'])
    def balance_comprobacion(self, request):
        """
        Genera el Balance de Comprobación para un rango de fechas
        """
        empresa = get_user_empresa(request)
        fecha_inicio = request.query_params.get('fecha_inicio')
        fecha_fin = request.query_params.get('fecha_fin')
        
        if not fecha_inicio or not fecha_fin:
            return Response({
                'success': False,
                'message': 'Se requieren fecha_inicio y fecha_fin'
            }, status=400)
        
        try:
            inicio = datetime.strptime(fecha_inicio, '%Y-%m-%d').date()
            fin = datetime.strptime(fecha_fin, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'success': False,
                'message': 'Formato de fecha inválido. Use YYYY-MM-DD'
            }, status=400)
        
        balance = LibrosContablesService.obtener_balance_comprobacion(empresa, inicio, fin)
        
        return Response({
            'success': True,
            'data': balance,
            'metadata': {
                'fecha_inicio': fecha_inicio,
                'fecha_fin': fecha_fin,
                'total_cuentas': len(balance) - 1  # Excluir fila de totales
            }
        })

class LibroMayorViewSet(ContabilidadBaseViewSet):
    """
    ViewSet para el Libro Mayor
    Decreto 1693/2023: Libro Principal Obligatorio
    """
    queryset = LibroMayor.objects.all()
    serializer_class = LibroMayorSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['periodo', 'cuenta']
    search_fields = ['cuenta__codigo', 'cuenta__nombre_cuenta']
    ordering_fields = ['periodo', 'cuenta__codigo']
    ordering = ['-periodo', 'cuenta__codigo']
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(empresa=empresa).select_related('cuenta')
        return self.queryset.none()
    
    @action(detail=False, methods=['post'])
    def actualizar_periodo(self, request):
        """
        Actualiza el Libro Mayor para un período específico
        """
        empresa = get_user_empresa(request)
        periodo = request.data.get('periodo')  # Formato: YYYY-MM
        
        if not periodo:
            return Response({
                'success': False,
                'message': 'Se requiere el período en formato YYYY-MM'
            }, status=400)
        
        try:
            LibrosContablesService.actualizar_libro_mayor(empresa, periodo)
            
            # Contar cuentas actualizadas
            cuentas_actualizadas = LibroMayor.objects.filter(
                empresa=empresa,
                periodo=periodo
            ).count()
            
            return Response({
                'success': True,
                'message': f'Libro Mayor actualizado para {periodo}',
                'data': {
                    'periodo': periodo,
                    'cuentas_actualizadas': cuentas_actualizadas
                }
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error al actualizar Libro Mayor: {str(e)}'
            }, status=500)

class LibroAuxiliarBancosViewSet(ContabilidadBaseViewSet):
    """
    ViewSet para el Libro Auxiliar de Bancos
    """
    queryset = LibroAuxiliarBancos.objects.all()
    serializer_class = LibroAuxiliarBancosSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['cuenta_bancaria', 'tipo_movimiento', 'conciliado', 'fecha_movimiento']
    search_fields = ['numero_documento', 'beneficiario', 'concepto']
    ordering_fields = ['fecha_movimiento']
    ordering = ['-fecha_movimiento']
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(empresa=empresa).select_related('cuenta_bancaria', 'comprobante')
        return self.queryset.none()
    
    @action(detail=False, methods=['get'])
    def pendientes_conciliacion(self, request):
        """
        Obtiene movimientos bancarios pendientes de conciliación
        """
        empresa = get_user_empresa(request)
        cuenta_bancaria_id = request.query_params.get('cuenta_bancaria')
        
        queryset = self.get_queryset().filter(conciliado=False)
        
        if cuenta_bancaria_id:
            queryset = queryset.filter(cuenta_bancaria_id=cuenta_bancaria_id)
        
        serializer = self.get_serializer(queryset, many=True)
        
        return Response({
            'success': True,
            'data': serializer.data,
            'metadata': {
                'total_pendientes': queryset.count()
            }
        })

# ViewSet para Configuración Contable
from apps.contabilidad.infrastructure.models import ConfiguracionContable
from apps.contabilidad.presentation.api.serializers.contabilidad_serializers import ConfiguracionContableSerializer

class ConfiguracionContableViewSet(ContabilidadBaseViewSet):
    """
    ViewSet para Configuración Contable
    Permite configurar las cuentas del sistema sin hardcoding
    """
    queryset = ConfiguracionContable.objects.all()
    serializer_class = ConfiguracionContableSerializer
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if empresa:
            return self.queryset.filter(empresa=empresa)
        return self.queryset.none()
    
    @action(detail=False, methods=['get'])
    def obtener_configuracion(self, request):
        """
        Obtiene o crea la configuración para la empresa del usuario
        """
        empresa = get_user_empresa(request)
        config = ConfiguracionContable.obtener_o_crear(empresa)
        serializer = self.get_serializer(config)
        
        # Validar si la configuración está completa
        es_valida, errores = config.validar_configuracion_completa()
        
        return Response({
            'success': True,
            'data': serializer.data,
            'metadata': {
                'configuracion_completa': es_valida,
                'errores': errores if not es_valida else []
            }
        })
    
    @action(detail=False, methods=['post'])
    def actualizar_configuracion(self, request):
        """
        Actualiza la configuración contable de la empresa
        """
        empresa = get_user_empresa(request)
        config = ConfiguracionContable.obtener_o_crear(empresa)
        
        serializer = self.get_serializer(config, data=request.data, partial=True)
        
        if serializer.is_valid():
            serializer.save()
            
            # Validar si la configuración está completa
            es_valida, errores = config.validar_configuracion_completa()
            
            return Response({
                'success': True,
                'message': 'Configuración actualizada correctamente',
                'data': serializer.data,
                'metadata': {
                    'configuracion_completa': es_valida,
                    'errores': errores if not es_valida else []
                }
            })
        else:
            return Response({
                'success': False,
                'message': 'Error al actualizar configuración',
                'errors': serializer.errors
            }, status=400)

# ViewSets para Informes Trimestrales y Cierre Anual
from apps.contabilidad.domain.services.informes_trimestrales_service import InformesTrimestralesService
from apps.contabilidad.domain.services.cierre_anual_service import CierreAnualService

class InformesTrimestralesViewSet(ContabilidadBaseViewSet):
    """
    ViewSet para generación de informes financieros trimestrales
    Resolución 356/2022
    """
    
    @action(detail=False, methods=['post'])
    def generar_informe(self, request):
        """
        Genera el paquete completo de informes trimestrales
        Body: {trimestre: 1|2|3, vigencia: 2024}
        """
        empresa = get_user_empresa(request)
        trimestre = request.data.get('trimestre')
        vigencia = request.data.get('vigencia')
        
        if not trimestre or not vigencia:
            return Response({
                'success': False,
                'message': 'Se requieren trimestre y vigencia'
            }, status=400)
        
        if trimestre not in [1, 2, 3]:
            return Response({
                'success': False,
                'message': 'Trimestre debe ser 1, 2 o 3'
            }, status=400)
        
        try:
            resultado = InformesTrimestralesService.generar_paquete_informes_trimestrales(
                empresa, trimestre, vigencia
            )
            
            if resultado['success']:
                return Response(resultado)
            else:
                return Response(resultado, status=400)
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error al generar informes: {str(e)}'
            }, status=500)
    
    @action(detail=False, methods=['get'])
    def validar_periodo(self, request):
        """
        Valida si el período está listo para generar informes
        """
        empresa = get_user_empresa(request)
        trimestre = int(request.query_params.get('trimestre', 0))
        vigencia = int(request.query_params.get('vigencia', 0))
        
        if not trimestre or not vigencia:
            return Response({
                'success': False,
                'message': 'Se requieren trimestre y vigencia'
            }, status=400)
        
        validaciones = InformesTrimestralesService.validar_periodo_trimestral(
            empresa, trimestre, vigencia
        )
        
        return Response({
            'success': all(validaciones.values()),
            'validaciones': validaciones
        })

class CierreAnualViewSet(ContabilidadBaseViewSet):
    """
    ViewSet para cierre contable anual
    Decreto 1693/2023
    """
    
    @action(detail=False, methods=['post'])
    def ejecutar_cierre(self, request):
        """
        Ejecuta el proceso completo de cierre anual
        Body: {vigencia: 2024}
        """
        empresa = get_user_empresa(request)
        vigencia = request.data.get('vigencia')
        
        if not vigencia:
            return Response({
                'success': False,
                'message': 'Se requiere vigencia'
            }, status=400)
        
        try:
            resultado = CierreAnualService.ejecutar_cierre_anual_completo(
                empresa, vigencia
            )
            
            if resultado['success']:
                return Response(resultado)
            else:
                return Response(resultado, status=400)
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error al ejecutar cierre: {str(e)}'
            }, status=500)
    
    @action(detail=False, methods=['get'])
    def validar_pre_cierre(self, request):
        """
        Valida si el período está listo para cierre
        """
        empresa = get_user_empresa(request)
        vigencia = int(request.query_params.get('vigencia', 0))
        
        if not vigencia:
            return Response({
                'success': False,
                'message': 'Se requiere vigencia'
            }, status=400)
        
        validaciones = CierreAnualService.validar_pre_cierre_anual(empresa, vigencia)
        
        return Response({
            'success': all(validaciones.values()),
            'validaciones': validaciones
        })
    
    @action(detail=False, methods=['post'])
    def cerrar_ingresos(self, request):
        """
        Cierra solo las cuentas de ingresos
        """
        empresa = get_user_empresa(request)
        vigencia = request.data.get('vigencia')
        
        try:
            comprobante, total = CierreAnualService.cerrar_cuentas_ingresos(empresa, vigencia)
            
            return Response({
                'success': True,
                'comprobante_id': comprobante.id if comprobante else None,
                'total_ingresos': total
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=500)
    
    @action(detail=False, methods=['post'])
    def cerrar_gastos(self, request):
        """
        Cierra solo las cuentas de gastos
        """
        empresa = get_user_empresa(request)
        vigencia = request.data.get('vigencia')
        
        try:
            comprobante, total = CierreAnualService.cerrar_cuentas_gastos(empresa, vigencia)
            
            return Response({
                'success': True,
                'comprobante_id': comprobante.id if comprobante else None,
                'total_gastos': total
            })
        except Exception as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=500)


# ──────────────────────────────────────────────────────
# NUEVOS VIEWSETS RCP-CGN
# ──────────────────────────────────────────────────────

from apps.contabilidad.infrastructure.models import (
    PeriodoContable, SoporteContable, PoliticaContable,
    ParametrizacionEntidad, NotaEstadosFinancieros
)
from apps.contabilidad.presentation.api.serializers.contabilidad_serializers import (
    PeriodoContableSerializer, SoporteContableSerializer,
    PoliticaContableSerializer, ParametrizacionEntidadSerializer,
    NotaEstadosFinancierosSerializer
)
from apps.contabilidad.domain.services.contabilidad_inicial_service import ContabilidadInicialService
from apps.contabilidad.domain.services.balance_comprobacion_service import BalanceComprobacionService


class PeriodoContableViewSet(ContabilidadBaseViewSet):
    """Gestón de períodos contables mensuales"""
    queryset = PeriodoContable.objects.all()
    serializer_class = PeriodoContableSerializer

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return self.queryset.none()
        qs = self.queryset.filter(empresa=empresa)
        vigencia = self.request.query_params.get('vigencia')
        if vigencia:
            qs = qs.filter(vigencia=vigencia)
        return qs

    @action(detail=False, methods=['post'])
    def abrir_periodo(self, request):
        """Abre un período contable"""
        empresa = get_user_empresa(request)
        periodo_id = request.data.get('periodo_id')
        from django.utils import timezone as tz
        try:
            periodo = PeriodoContable.objects.get(pk=periodo_id, empresa=empresa)
            if periodo.esta_cerrado:
                return Response({'success': False, 'message': 'El período ya está cerrado.'}, status=400)
            from apps.contabilidad.infrastructure.models import EstadoPeriodo
            import datetime
            periodo.estado = EstadoPeriodo.ABIERTO
            periodo.fecha_apertura = datetime.date.today()
            periodo.usuario_apertura = request.user
            periodo.save(update_fields=['estado', 'fecha_apertura', 'usuario_apertura'])
            return Response({'success': True, 'periodo': PeriodoContableSerializer(periodo).data})
        except PeriodoContable.DoesNotExist:
            return Response({'success': False, 'message': 'Período no encontrado.'}, status=404)

    @action(detail=False, methods=['post'])
    def cerrar_periodo(self, request):
        """Cierra un período contable"""
        empresa = get_user_empresa(request)
        periodo_id = request.data.get('periodo_id')
        notas = request.data.get('notas_cierre', '')
        from apps.contabilidad.infrastructure.models import EstadoPeriodo
        import datetime
        try:
            periodo = PeriodoContable.objects.get(pk=periodo_id, empresa=empresa)
            if not periodo.esta_abierto:
                return Response({'success': False, 'message': 'Solo se puede cerrar un período ABIERTO.'}, status=400)
            periodo.estado = EstadoPeriodo.CERRADO
            periodo.fecha_cierre = datetime.date.today()
            periodo.usuario_cierre = request.user
            periodo.notas_cierre = notas
            periodo.save(update_fields=['estado', 'fecha_cierre', 'usuario_cierre', 'notas_cierre'])
            return Response({'success': True, 'periodo': PeriodoContableSerializer(periodo).data})
        except PeriodoContable.DoesNotExist:
            return Response({'success': False, 'message': 'Período no encontrado.'}, status=404)


class SoporteContableViewSet(ContabilidadBaseViewSet):
    """Gestión de soportes contables (documentos fuente)"""
    queryset = SoporteContable.objects.all()
    serializer_class = SoporteContableSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['tipo', 'vigencia']
    search_fields = ['numero', 'descripcion', 'descripcion_tercero']
    ordering_fields = ['fecha', 'valor_total']

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return self.queryset.none()
        qs = self.queryset.filter(empresa=empresa)
        vigencia = self.request.query_params.get('vigencia')
        if vigencia:
            qs = qs.filter(vigencia=vigencia)
        return qs

    def perform_create(self, serializer):
        empresa = get_user_empresa(self.request)
        serializer.save(empresa=empresa, creado_por=self.request.user)


class ParametrizacionEntidadViewSet(ContabilidadBaseViewSet):
    """Parametrización del marco normativo de la entidad"""
    queryset = ParametrizacionEntidad.objects.all()
    serializer_class = ParametrizacionEntidadSerializer

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return self.queryset.none()
        return self.queryset.filter(empresa=empresa)

    def perform_create(self, serializer):
        empresa = get_user_empresa(self.request)
        serializer.save(empresa=empresa)

    @action(detail=False, methods=['get', 'post', 'put', 'patch'])
    def mi_entidad(self, request):
        """Obtiene o crea/actualiza la parametrización de la empresa actual"""
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)
        instance, created = ParametrizacionEntidad.objects.get_or_create(empresa=empresa)
        if request.method == 'GET':
            return Response(ParametrizacionEntidadSerializer(instance).data)
        serializer = ParametrizacionEntidadSerializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class PoliticaContableViewSet(ContabilidadBaseViewSet):
    """CRUD de políticas contables según RCP-CGN"""
    queryset = PoliticaContable.objects.all()
    serializer_class = PoliticaContableSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['tipo', 'categoria', 'activa', 'vigencia']
    search_fields = ['titulo', 'contenido']

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return self.queryset.none()
        qs = self.queryset.filter(empresa=empresa)
        vigencia = self.request.query_params.get('vigencia')
        if vigencia:
            qs = qs.filter(vigencia=vigencia)
        return qs

    def perform_create(self, serializer):
        empresa = get_user_empresa(self.request)
        serializer.save(empresa=empresa, creado_por=self.request.user)


class NotaEstadosFinancierosViewSet(ContabilidadBaseViewSet):
    """Notas a los estados financieros"""
    queryset = NotaEstadosFinancieros.objects.all()
    serializer_class = NotaEstadosFinancierosSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['estado_financiero', 'publicada', 'vigencia']
    search_fields = ['titulo', 'contenido']

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return self.queryset.none()
        qs = self.queryset.filter(empresa=empresa)
        vigencia = self.request.query_params.get('vigencia')
        if vigencia:
            qs = qs.filter(vigencia=vigencia)
        return qs

    def perform_create(self, serializer):
        empresa = get_user_empresa(self.request)
        serializer.save(empresa=empresa, creado_por=self.request.user)

    def perform_update(self, serializer):
        serializer.save(modificado_por=self.request.user)


class BalanceComprobacionViewSet(viewsets.ViewSet):
    """Balance de Comprobación - calculado desde asientos"""
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'])
    def generar(self, request):
        """
        Genera el balance de comprobación.
        Params: vigencia, mes (opcional), tipo_entidad (opcional)
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)

        vigencia = request.query_params.get('vigencia')
        if not vigencia:
            return Response({'success': False, 'message': 'Se requiere el parámetro vigencia'}, status=400)

        mes = request.query_params.get('mes')
        tipo_entidad = request.query_params.get('tipo_entidad')

        try:
            resultado = BalanceComprobacionService.generar_balance(
                empresa=empresa,
                vigencia=int(vigencia),
                periodo_mes=int(mes) if mes else None,
                tipo_entidad=tipo_entidad,
            )
            return Response({'success': True, **resultado})
        except Exception as e:
            return Response({'success': False, 'message': str(e)}, status=500)

    @action(detail=False, methods=['get'])
    def estados_financieros(self, request):
        """Genera datos para todos los estados financieros"""
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)

        vigencia = request.query_params.get('vigencia')
        if not vigencia:
            return Response({'success': False, 'message': 'Se requiere vigencia'}, status=400)

        tipo_entidad = request.query_params.get('tipo_entidad')
        # Auto-detectar tipo de entidad segun empresa si no se especifica
        if not tipo_entidad:
            tipo_entidad = 'EICE' if empresa.tipo == 'EICE' else 'PUBLICA'

        try:
            resultado = BalanceComprobacionService.generar_balance_estados_financieros(
                empresa=empresa,
                vigencia=int(vigencia),
                tipo_entidad=tipo_entidad,
            )
            return Response({'success': True, **resultado})
        except Exception as e:
            return Response({'success': False, 'message': str(e)}, status=500)


class ContabilidadInicialViewSet(viewsets.ViewSet):
    """Apertura contable y gestión de la contabilidad inicial de una vigencia"""
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'])
    def estado_vigencia(self, request):
        """Verifica el estado de inicialización de una vigencia"""
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)
        vigencia = request.query_params.get('vigencia')
        if not vigencia:
            return Response({'success': False, 'message': 'Se requiere vigencia'}, status=400)
        estado = ContabilidadInicialService.verificar_vigencia_inicializada(
            empresa, int(vigencia)
        )
        return Response({'success': True, **estado})

    @action(detail=False, methods=['get'])
    def saldos_vigencia_anterior(self, request):
        """Obtiene saldos del cierre de la vigencia anterior para pre-cargar apertura"""
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)
        vigencia = request.query_params.get('vigencia')
        if not vigencia:
            return Response({'success': False, 'message': 'Se requiere vigencia'}, status=400)
        saldos = ContabilidadInicialService.obtener_saldos_cierre_vigencia(
            empresa, int(vigencia) - 1
        )
        return Response({'success': True, 'saldos': saldos})

    @action(detail=False, methods=['post'])
    def inicializar(self, request):
        """
        Inicializa la contabilidad de una vigencia fiscal.
        Crea los 12 períodos y el asiento de apertura.
        
        Body: {
            vigencia: 2025,
            saldos_apertura: [
                {cuenta_id: 1, debito: 1000000, credito: 0},
                {cuenta_id: 5, debito: 0, credito: 1000000}
            ]
        }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)

        vigencia = request.data.get('vigencia')
        saldos = request.data.get('saldos_apertura', [])

        if not vigencia:
            return Response({'success': False, 'message': 'Se requiere vigencia'}, status=400)

        try:
            comprobante = ContabilidadInicialService.inicializar_vigencia(
                empresa=empresa,
                vigencia_anio=int(vigencia),
                saldos_apertura=saldos,
                usuario=request.user,
            )
            from apps.contabilidad.presentation.api.serializers.contabilidad_serializers import ComprobanteContableSerializer
            return Response({
                'success': True,
                'message': f'Contabilidad inicializada para vigencia {vigencia}',
                'comprobante': ComprobanteContableSerializer(comprobante).data
            })
        except ValueError as e:
            return Response({'success': False, 'message': str(e)}, status=400)
        except Exception as e:
            return Response({'success': False, 'message': f'Error: {str(e)}'}, status=500)


# ── ViewSet Comprobante Egreso Nómina ──
from apps.contabilidad.infrastructure.models import ComprobanteEgresoNomina
from apps.contabilidad.presentation.api.serializers.contabilidad_serializers import (
    ComprobanteEgresoNominaSerializer,
)


class ComprobanteEgresoNominaViewSet(ContabilidadBaseViewSet):
    queryset = ComprobanteEgresoNomina.objects.select_related(
        'periodo_nomina', 'comprobante_contable', 'pago_presupuestal',
    ).prefetch_related(
        'detalles__beneficiario',
        'detalles__nomina_empleado__empleado',
    )
    serializer_class = ComprobanteEgresoNominaSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['estado', 'fecha']
    search_fields = ['numero', 'concepto']
    ordering_fields = ['fecha', 'numero']

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return self.queryset.none()
        return self.queryset.filter(empresa=empresa)

    @action(detail=False, methods=['get'], url_path='por-empleado')
    def por_empleado(self, request):
        """
        GET /api/contabilidad/egresos-nomina/por-empleado/?empleado_id=X
        o   /api/contabilidad/egresos-nomina/por-empleado/?identificacion=123456

        Retorna todos los detalles de egreso de un empleado específico,
        agrupados por periodo.
        """
        from apps.contabilidad.infrastructure.models import DetalleEgresoNomina
        from apps.contabilidad.presentation.api.serializers.contabilidad_serializers import (
            DetalleEgresoNominaSerializer,
        )

        empresa = get_user_empresa(self.request)
        if not empresa:
            return Response(
                {'detail': 'No se encontró empresa asociada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        empleado_id = request.query_params.get('empleado_id')
        identificacion = request.query_params.get('identificacion')

        if not empleado_id and not identificacion:
            return Response(
                {'detail': 'Debe proporcionar empleado_id o identificacion.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        qs = DetalleEgresoNomina.objects.filter(
            egreso__empresa=empresa,
        ).select_related(
            'egreso', 'beneficiario', 'nomina_empleado__empleado',
        ).order_by('-egreso__fecha', 'tipo_concepto')

        if empleado_id:
            qs = qs.filter(nomina_empleado__empleado_id=empleado_id)
        elif identificacion:
            qs = qs.filter(beneficiario__numero_identificacion=identificacion)

        serializer = DetalleEgresoNominaSerializer(qs, many=True)

        # Agrupar por egreso (periodo)
        from collections import OrderedDict
        agrupado = OrderedDict()
        for detalle_data in serializer.data:
            egreso_id = detalle_data['egreso']
            if egreso_id not in agrupado:
                egreso_obj = qs.filter(egreso_id=egreso_id).first().egreso
                agrupado[egreso_id] = {
                    'egreso_id': egreso_obj.id,
                    'egreso_numero': egreso_obj.numero,
                    'egreso_fecha': str(egreso_obj.fecha),
                    'egreso_concepto': egreso_obj.concepto,
                    'egreso_estado': egreso_obj.estado,
                    'detalles': [],
                }
            agrupado[egreso_id]['detalles'].append(detalle_data)

        return Response(list(agrupado.values()))


# ── ViewSet Comprobante Pago PILA ──
from apps.contabilidad.infrastructure.models import ComprobantePagoPILA
from apps.contabilidad.presentation.api.serializers.contabilidad_serializers import (
    ComprobantePagoPILASerializer,
)


class ComprobantePagoPILAViewSet(ContabilidadBaseViewSet):
    queryset = ComprobantePagoPILA.objects.select_related(
        'periodo_nomina', 'comprobante_contable', 'pago_presupuestal',
    ).prefetch_related('detalles_empleado')
    serializer_class = ComprobantePagoPILASerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['estado', 'periodo_cotizacion']
    search_fields = ['numero', 'numero_planilla']
    ordering_fields = ['fecha_liquidacion', 'numero']

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return self.queryset.none()
        return self.queryset.filter(empresa=empresa)


# ── ViewSet Estado de Cambios en el Patrimonio Neto (ECPN) ──
from apps.contabilidad.domain.services.ecpn_service import ECPNService


class ECPNViewSet(viewsets.ViewSet):
    """Estado de Cambios en el Patrimonio Neto - NICSP (GOB) / NIC 1 (EICE)"""
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'])
    def generar(self, request):
        """
        GET /api/contabilidad/ecpn/generar/?vigencia=2025
        Genera el ECPN con comparativo de la vigencia anterior.
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)

        vigencia = request.query_params.get('vigencia')
        if not vigencia:
            return Response({'success': False, 'message': 'Se requiere vigencia'}, status=400)

        tipo_entidad = request.query_params.get('tipo_entidad')
        if not tipo_entidad:
            tipo_entidad = 'EICE' if empresa.tipo == 'EICE' else 'PUBLICA'

        try:
            resultado = ECPNService.generar_ecpn(
                empresa=empresa,
                vigencia=int(vigencia),
                tipo_entidad=tipo_entidad,
            )
            return Response({'success': True, **resultado})
        except Exception as e:
            return Response({'success': False, 'message': str(e)}, status=500)


# ── ViewSet Estado de Flujos de Efectivo (EFE) ──
from apps.contabilidad.domain.services.efe_service import EFEService


class EFEViewSet(viewsets.ViewSet):
    """Estado de Flujos de Efectivo - NICSP 2 (GOB) / NIC 7 (EICE)"""
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['get'])
    def generar(self, request):
        """
        GET /api/contabilidad/efe/generar/?vigencia=2025&metodo=directo
        Genera el EFE con comparativo de la vigencia anterior.
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'success': False, 'message': 'Empresa no encontrada'}, status=404)

        vigencia = request.query_params.get('vigencia')
        if not vigencia:
            return Response({'success': False, 'message': 'Se requiere vigencia'}, status=400)

        tipo_entidad = request.query_params.get('tipo_entidad')
        if not tipo_entidad:
            tipo_entidad = 'EICE' if empresa.tipo == 'EICE' else 'PUBLICA'

        metodo = request.query_params.get('metodo', 'directo')
        if metodo not in ('directo', 'indirecto'):
            return Response({'success': False, 'message': 'Método debe ser "directo" o "indirecto"'}, status=400)

        try:
            resultado = EFEService.generar_efe(
                empresa=empresa,
                vigencia=int(vigencia),
                tipo_entidad=tipo_entidad,
                metodo=metodo,
            )
            return Response({'success': True, **resultado})
        except Exception as e:
            return Response({'success': False, 'message': str(e)}, status=500)
