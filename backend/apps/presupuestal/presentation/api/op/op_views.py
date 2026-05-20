from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from apps.comun.utils.money import m2
from django.db import transaction, models
from django.db.models import DecimalField
from django.db.models.expressions import RawSQL
from datetime import datetime

from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal, EstadoOP
from apps.presupuestal.presentation.serializers.op.op_serializers import (
    ObligacionPresupuestalSerializer, CrearOPSerializer,
    CausarOPSerializer, AnularOPSerializer
)
from apps.comun.utils.empresa_context import get_user_empresa, get_vigencia_activa
from apps.comun.utils.search_utils import get_beneficiarios_ids_unaccent


class OPPagination(PageNumberPagination):
    """Paginación para Obligaciones Presupuestales"""
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 500


class ObligacionPresupuestalViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar las Obligaciones Presupuestales (OP)
    """
    queryset = ObligacionPresupuestal.objects.all()
    serializer_class = ObligacionPresupuestalSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = OPPagination
    # Nota: SearchFilter removido porque manejamos búsqueda personalizada en get_queryset
    # con soporte para búsqueda insensible a acentos en beneficiarios
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['vigencia_fiscal', 'estado', 'rp_id']
    ordering_fields = ['fecha_elaboracion', 'numero_op', 'valor_total']

    def get_queryset(self):
        """Filtrar por empresa del usuario con búsqueda mejorada (insensible a acentos)"""
        from django.db.models import Q
        
        empresa = get_user_empresa(self.request)
        queryset = super().get_queryset().filter(empresa=empresa)
        
        # Búsqueda general mejorada (insensible a acentos)
        search = self.request.query_params.get('search')
        if search:
            search = search.strip()
            
            # Primero intentar búsqueda exacta por número de OP
            queryset_exacto = queryset.filter(numero_op__iexact=search)
            if queryset_exacto.exists():
                return queryset_exacto.order_by('-fecha_elaboracion')
            
            # Obtener IDs de beneficiarios que coinciden (búsqueda insensible a acentos)
            beneficiarios_ids = get_beneficiarios_ids_unaccent(search)
            
            # Búsqueda en múltiples campos
            queryset = queryset.filter(
                Q(numero_op__icontains=search) |
                Q(rp__numero_rp__icontains=search) |
                Q(rp__numero_contrato__icontains=search) |
                Q(objeto_obligacion__icontains=search) |
                Q(documento_numero__icontains=search) |
                Q(rp__beneficiario_id__in=beneficiarios_ids) |
                Q(detalles_rubro__rubro_presupuestal__codigo_completo__icontains=search) |
                Q(detalles_rubro__rubro_presupuestal__nombre_cuenta__icontains=search)
            ).distinct()
        
        return queryset

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        empresa = get_user_empresa(request)
        serializer = CrearOPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Generar número de OP — usar vigencia fiscal del request
        from apps.comun.utils.empresa_context import get_vigencia_activa
        vigencia_param = request.data.get('vigencia_fiscal')
        if vigencia_param:
            vigencia = int(vigencia_param)
        else:
            vigencia = get_vigencia_activa(request)
            if vigencia is None:
                from apps.comun.models import VigenciaFiscal
                vig = VigenciaFiscal.objects.filter(empresa=empresa).order_by('-anio').first()
                vigencia = vig.anio if vig else 0
        ultimo = ObligacionPresupuestal.objects.filter(
            empresa=empresa, vigencia_fiscal=vigencia
        ).order_by('-id').first()
        
        if ultimo:
            numero = int(ultimo.numero_op.split('-')[-1]) + 1
        else:
            numero = 1
            
        numero_op = f"OP-{vigencia}-{numero:04d}"
        
        # Obtener cuota del cronograma si viene el ID
        cuota_cronograma = None
        cuota_cronograma_id = request.data.get('cuota_cronograma_id')
        
        if cuota_cronograma_id:
            from apps.presupuestal.infrastructure.models.rp import CronogramaPago
            from django.core.exceptions import ValidationError as DjangoValidationError
            
            try:
                cuota_cronograma = CronogramaPago.objects.get(
                    id=cuota_cronograma_id,
                    rp_id=serializer.validated_data['rp'].id
                )
                
                # Validar que la cuota no tenga OP
                if cuota_cronograma.obligacion:
                    return Response(
                        {'error': f'La cuota {cuota_cronograma.numero_cuota} ya tiene una OP asociada'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                # Validar valor no exceda cuota
                if serializer.validated_data['valor_total'] > cuota_cronograma.valor_cuota:
                    return Response(
                        {'error': f'El valor de la OP no puede exceder el valor de la cuota ({cuota_cronograma.valor_cuota})'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                    
            except CronogramaPago.DoesNotExist:
                return Response(
                    {'error': 'Cuota del cronograma no encontrada o no pertenece al RP seleccionado'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        op = serializer.save(
            empresa=empresa,
            vigencia_fiscal=vigencia,
            numero_op=numero_op,
            created_by=request.user,
            estado=EstadoOP.ELABORADA,
            cuota_cronograma=cuota_cronograma
        )
        
        # Crear detalles de rubro heredando del RP
        # Si tiene cronograma, calcular cuántas cuotas tiene para dividir rubros
        rp = op.rp
        num_cuotas = rp.cronograma_pagos.count() if rp.tiene_cronograma else 1
        op.crear_detalles_rubro(usuario=request.user, num_cuotas=num_cuotas)
        
        # Actualizar estado del cronograma si hay cuota asociada
        if cuota_cronograma:
            from apps.presupuestal.infrastructure.models.rp import EstadoCronograma
            cuota_cronograma.estado = EstadoCronograma.OP_GENERADA
            cuota_cronograma.obligacion = op
            cuota_cronograma.fecha_generacion_op = timezone.now()
            cuota_cronograma.save()
        
        return Response(
            ObligacionPresupuestalSerializer(op).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def causar(self, request, pk=None):
        """Causar la obligación (ELABORADA -> CAUSADA)"""
        op = self.get_object()
        serializer = CausarOPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            op.causar(request.user)
            # La integración contable se genera automáticamente vía signals (contabilidad.signals)
            return Response({'status': 'Obligación causada correctamente'})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def anular(self, request, pk=None):
        """Anular la obligación"""
        op = self.get_object()
        serializer = AnularOPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            op.anular(request.user, serializer.validated_data['motivo_anulacion'])
            return Response({'status': 'Obligación anulada correctamente'})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], url_path='crear_desde_rp')
    @transaction.atomic
    def crear_desde_rp(self, request):
        """
        Crear OP desde RP (modo manual desde el frontend)
        
        Campos esperados:
        - rp_id: ID del RP
        - valor_obligacion: Valor de la OP (string)
        - concepto_obligacion: Descripción/concepto
        - periodo_causacion_inicio: Fecha inicio (YYYY-MM-DD)
        - periodo_causacion_fin: Fecha fin (YYYY-MM-DD)
        - numero_factura: Número de factura (opcional)
        - fecha_factura: Fecha de factura (opcional)
        - cuota_cronograma_id: ID de la cuota del cronograma (opcional)
        """
        from decimal import Decimal
        from apps.presupuestal.infrastructure.models.rp import RegistroPresupuestal, CronogramaPago, EstadoCronograma
        
        empresa = get_user_empresa(request)
        data = request.data
        
        # Validar campos requeridos
        campos_requeridos = ['rp_id', 'valor_obligacion', 'concepto_obligacion', 
                             'fecha_expedicion', 'periodo_causacion_inicio', 'periodo_causacion_fin']
        campos_faltantes = [c for c in campos_requeridos if not data.get(c)]
        
        if campos_faltantes:
            return Response(
                {'error': f'Campos faltantes: {", ".join(campos_faltantes)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Obtener el RP
        try:
            rp = RegistroPresupuestal.objects.get(
                id=data['rp_id'],
                empresa=empresa
            )
        except RegistroPresupuestal.DoesNotExist:
            return Response(
                {'error': 'RP no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Validar valor
        try:
            valor_total = Decimal(str(data['valor_obligacion']))
            if valor_total <= 0:
                raise ValueError("El valor debe ser positivo")
        except (ValueError, TypeError) as e:
            return Response(
                {'error': f'Valor inválido: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Manejar cuota del cronograma (opcional)
        cuota_cronograma = None
        cuota_cronograma_id = data.get('cuota_cronograma_id')
        
        if cuota_cronograma_id:
            try:
                cuota_cronograma = CronogramaPago.objects.get(
                    id=cuota_cronograma_id,
                    rp=rp
                )
                
                # Validar que la cuota no tenga OP
                if cuota_cronograma.obligacion:
                    return Response(
                        {'error': f'La cuota {cuota_cronograma.numero_cuota} ya tiene una OP asociada'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                # Validar valor no exceda cuota
                if valor_total > cuota_cronograma.valor_cuota:
                    return Response(
                        {'error': f'El valor de la OP ({valor_total}) no puede exceder el valor de la cuota ({cuota_cronograma.valor_cuota})'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                    
            except CronogramaPago.DoesNotExist:
                return Response(
                    {'error': 'Cuota del cronograma no encontrada o no pertenece al RP seleccionado'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Generar número de OP — usar vigencia del RP o la vigencia fiscal activa
        vigencia = rp.vigencia_fiscal if rp else get_vigencia_activa(request)
        if vigencia is None:
            from apps.comun.models import VigenciaFiscal
            vig = VigenciaFiscal.objects.filter(empresa=empresa).order_by('-anio').first()
            vigencia = vig.anio if vig else 0
        ultimo = ObligacionPresupuestal.objects.filter(
            empresa=empresa, vigencia_fiscal=vigencia
        ).order_by('-id').first()
        
        if ultimo:
            numero = int(ultimo.numero_op.split('-')[-1]) + 1
        else:
            numero = 1
            
        numero_op = f"OP-{vigencia}-{numero:04d}"
        
        # Crear la OP (sin datos de documento - se verifican en Contratación)
        try:
            op = ObligacionPresupuestal.objects.create(
                empresa=empresa,
                numero_op=numero_op,
                vigencia_fiscal=vigencia,
                rp=rp,
                # Campos de documento ahora son opcionales
                documento_tipo=None,
                documento_numero=None,
                documento_fecha=None,
                objeto_obligacion=data['concepto_obligacion'],
                valor_total=valor_total,
                estado=EstadoOP.ELABORADA,
                fecha_expedicion=datetime.strptime(data['fecha_expedicion'], '%Y-%m-%d').date(),
                observaciones=f"Período: {data['periodo_causacion_inicio']} a {data['periodo_causacion_fin']}",
                cuota_cronograma=cuota_cronograma,
                created_by=request.user
            )
            
            # Crear detalles de rubro heredando del RP
            num_cuotas = rp.cronograma_pagos.count() if rp.tiene_cronograma else 1
            op.crear_detalles_rubro(usuario=request.user, num_cuotas=num_cuotas)
            
            # Actualizar estado del cronograma si hay cuota asociada
            if cuota_cronograma:
                cuota_cronograma.estado = EstadoCronograma.OP_GENERADA
                cuota_cronograma.obligacion = op
                cuota_cronograma.fecha_generacion_op = timezone.now()
                cuota_cronograma.save()
            
            return Response(
                ObligacionPresupuestalSerializer(op).data,
                status=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            import traceback
            print(f"Error crear_desde_rp: {str(e)}")
            print(traceback.format_exc())
            return Response(
                {'error': f'Error al crear OP: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def resumen_estadistico(self, request):
        """Obtener resumen de OPs por estado y valores"""
        empresa = get_user_empresa(request)
        vigencia_param = request.query_params.get('vigencia')
        if vigencia_param and vigencia_param.isdigit():
            vigencia = int(vigencia_param)
        else:
            vigencia = get_vigencia_activa(request)
            if vigencia is None:
                from apps.comun.models import VigenciaFiscal
                vig = VigenciaFiscal.objects.filter(empresa=empresa).order_by('-anio').first()
                vigencia = vig.anio if vig else 0
        
        queryset = self.get_queryset().filter(vigencia_fiscal=vigencia)
        
        resumen = {
            'total_elaboradas': queryset.filter(estado=EstadoOP.ELABORADA).count(),
            'total_causadas': queryset.filter(estado=EstadoOP.CAUSADA).count(),
            'total_pagadas': queryset.filter(estado=EstadoOP.PAGADA).count(),
            'total_anuladas': queryset.filter(estado=EstadoOP.ANULADA).count(),
            'total_general': queryset.count()
        }
        
        # Valores sumados
        from django.db.models import Sum
        valores = queryset.values('estado').annotate(total_valor=Sum('valor_total'))
        
        for item in valores:
            resumen[f"valor_{item['estado'].lower()}s"] = float(item['total_valor'] or 0)
            
        return Response(resumen)

    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """Obtener estadísticas de OPs.

        Incluye los cuatro estados del ciclo de vida:
          ELABORADA → CAUSADA → PAGADA (+ ANULADA)

        Query params:
          vigencia_fiscal (int): Año fiscal. Si no se indica, usa la vigencia
                                  activa de la empresa.
        """
        empresa = get_user_empresa(request)
        vigencia_param = request.query_params.get('vigencia_fiscal')
        if vigencia_param and vigencia_param.isdigit():
            vigencia = int(vigencia_param)
        else:
            vigencia = get_vigencia_activa(request)
            if vigencia is None:
                from apps.comun.models import VigenciaFiscal
                vig = VigenciaFiscal.objects.filter(empresa=empresa).order_by('-anio').first()
                vigencia = vig.anio if vig else 0

        queryset = self.get_queryset().filter(vigencia_fiscal=vigencia)

        from django.db.models import Sum

        elaboradas = queryset.filter(estado=EstadoOP.ELABORADA)
        causadas   = queryset.filter(estado=EstadoOP.CAUSADA)
        pagadas    = queryset.filter(estado=EstadoOP.PAGADA)
        anuladas   = queryset.filter(estado=EstadoOP.ANULADA)

        def _sum(qs):
            return float(qs.aggregate(total=Sum('valor_total'))['total'] or 0)

        return Response({
            'total_ops': queryset.count(),
            'por_estado': {
                'elaboradas': elaboradas.count(),
                'causadas':   causadas.count(),
                'pagadas':    pagadas.count(),
                'anuladas':   anuladas.count(),
            },
            'valores': {
                'total':      _sum(queryset),
                'elaboradas': _sum(elaboradas),
                'causadas':   _sum(causadas),
                'pagadas':    _sum(pagadas),
                'anuladas':   _sum(anuladas),
            },
            'por_vigencia': {}
        })

    @action(detail=False, methods=['get'])
    def dashboard_pagos(self, request):
        """
        Dashboard de pagos programados para el módulo presupuestal.
        
        Devuelve métricas de cuotas de cronograma (pendientes, vencidas, con OP creada)
        en el formato esperado por el componente PresupuestalDashboardPage.
        
        GET /api/v1/obligaciones-presupuestales/dashboard_pagos/
        
        Query params opcionales:
        - fecha_desde: Filtrar desde fecha (YYYY-MM-DD)
        - fecha_hasta: Filtrar hasta fecha (YYYY-MM-DD)
        """
        from decimal import Decimal
        from apps.presupuestal.infrastructure.models.op.cronograma_op_model import (
            CronogramaPagoOP, EstadoCuotaOP
        )
        from django.db.models import Sum, Count, Q
        
        empresa = get_user_empresa(request)
        hoy = timezone.now().date()
        
        fecha_desde = request.query_params.get('fecha_desde', '')
        fecha_hasta = request.query_params.get('fecha_hasta', '')
        
        # Obtener todas las cuotas de OPs de esta empresa
        cuotas_qs = CronogramaPagoOP.objects.filter(
            op__empresa=empresa
        ).exclude(estado=EstadoCuotaOP.ANULADA)
        
        if fecha_desde:
            try:
                cuotas_qs = cuotas_qs.filter(fecha_pago_programada__gte=fecha_desde)
            except (ValueError, TypeError):
                pass
        if fecha_hasta:
            try:
                cuotas_qs = cuotas_qs.filter(fecha_pago_programada__lte=fecha_hasta)
            except (ValueError, TypeError):
                pass
        
        total_cuotas = cuotas_qs.count()
        cuotas_pendientes_qs = cuotas_qs.filter(estado=EstadoCuotaOP.PENDIENTE)
        cuotas_pagadas_qs = cuotas_qs.filter(estado=EstadoCuotaOP.PAGADA)
        cuotas_vencidas_qs = cuotas_qs.filter(
            estado=EstadoCuotaOP.PENDIENTE,
            fecha_pago_programada__lt=hoy
        )
        
        # Métricas agregadas
        valor_total = cuotas_qs.aggregate(total=Sum('valor_cuota'))['total'] or Decimal('0.00')
        valor_pendiente = cuotas_pendientes_qs.aggregate(total=Sum('valor_cuota'))['total'] or Decimal('0.00')
        valor_pagado = cuotas_pagadas_qs.aggregate(total=Sum('valor_cuota'))['total'] or Decimal('0.00')
        valor_vencido = cuotas_vencidas_qs.aggregate(total=Sum('valor_cuota'))['total'] or Decimal('0.00')
        
        # Cuotas vencidas detalladas (top 10)
        cuotas_vencidas_list = []
        for cuota in cuotas_vencidas_qs.select_related('op', 'op__rp').order_by('fecha_pago_programada')[:10]:
            dias_vencida = (hoy - cuota.fecha_pago_programada).days
            cuotas_vencidas_list.append({
                'id': cuota.id,
                'rp_numero': cuota.op.rp.numero_rp if cuota.op.rp else '',
                'numero_cuota': cuota.numero_cuota,
                'fecha_pago': str(cuota.fecha_pago_programada),
                'valor_cuota': str(cuota.valor_cuota),
                'descripcion': cuota.descripcion or '',
                'dias_vencida': dias_vencida,
            })
        
        # Cuotas pendientes detalladas (top 10)
        cuotas_pendientes_list = []
        for cuota in cuotas_pendientes_qs.filter(
            fecha_pago_programada__gte=hoy
        ).select_related('op', 'op__rp').order_by('fecha_pago_programada')[:10]:
            cuotas_pendientes_list.append({
                'id': cuota.id,
                'rp_numero': cuota.op.rp.numero_rp if cuota.op.rp else '',
                'numero_cuota': cuota.numero_cuota,
                'fecha_pago': str(cuota.fecha_pago_programada),
                'valor_cuota': str(cuota.valor_cuota),
                'descripcion': cuota.descripcion or '',
                'estado_cuota': cuota.estado,
            })
        
        return Response({
            'metricas': {
                'total_cuotas': total_cuotas,
                'cuotas_pendientes': cuotas_pendientes_qs.count(),
                'cuotas_con_op': cuotas_pagadas_qs.count(),
                'cuotas_vencidas': cuotas_vencidas_qs.count(),
                'valor_total': str(valor_total),
                'valor_pendiente': str(valor_pendiente),
                'valor_con_op': str(valor_pagado),
                'valor_vencido': str(valor_vencido),
            },
            'cuotas_por_mes': {},
            'cuotas_pendientes': cuotas_pendientes_list,
            'cuotas_vencidas': cuotas_vencidas_list,
            'fecha_desde': fecha_desde or '',
            'fecha_hasta': fecha_hasta or '',
        })

    @action(detail=False, methods=['get'])
    def cuotas_listas(self, request):
        """Obtener cuotas listas para generar OP - TODO: Implementar integración con cronogramas"""
        # Por ahora retornamos una lista vacía hasta implementar la lógica completa
        return Response({
            'count': 0,
            'cuotas': []
        })

    @action(detail=False, methods=['get'], url_path='causadas_para_pago')
    def causadas_para_pago(self, request):
        """
        Obtener OPs en estado CAUSADA disponibles para crear Pago Presupuestal (PP).
        
        GET /api/v1/obligaciones-presupuestales/causadas_para_pago/
        
        Query params opcionales:
        - vigencia_fiscal: Filtrar por vigencia (default: vigencia activa)
        - search: Buscar por número OP, beneficiario, concepto
        
        Retorna lista de OPs con datos necesarios para crear PP:
        - id, numero_op, valor_total, objeto_obligacion
        - beneficiario_nombre, beneficiario_documento
        - banco, tipo_cuenta, numero_cuenta, titular_cuenta (del RP/beneficiario)
        - saldo_disponible_pp: valor - pagos ya registrados
        """
        from django.db.models import Sum, F, Value, CharField
        from django.db.models.functions import Coalesce
        from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal, EstadoPP as EstadoPPEnum
        
        empresa = get_user_empresa(request)
        # Usar la vigencia activa del sistema, no el año actual
        vigencia_activa = get_vigencia_activa(request)
        vigencia = request.query_params.get('vigencia_fiscal', vigencia_activa)
        search = request.query_params.get('search', '')
        
        # Obtener OPs causadas de esta empresa y vigencia
        queryset = self.get_queryset().filter(
            vigencia_fiscal=vigencia,
            estado=EstadoOP.CAUSADA
        ).select_related('rp', 'rp__beneficiario', 'rp__beneficiario__banco')
        
        # Filtrar por búsqueda (con soporte para acentos)
        if search:
            # Obtener IDs de beneficiarios que coinciden (búsqueda insensible a acentos)
            beneficiarios_ids = get_beneficiarios_ids_unaccent(search)
            
            queryset = queryset.filter(
                models.Q(numero_op__icontains=search) |
                models.Q(objeto_obligacion__icontains=search) |
                models.Q(rp__beneficiario_id__in=beneficiarios_ids)
            )
        
        ops_para_pago = []
        
        for op in queryset:
            # Calcular total ya pagado de esta OP (PPs no anulados)
            total_pagado = PagoPresupuestal.objects.filter(
                op=op
            ).exclude(
                estado=EstadoPPEnum.ANULADO
            ).aggregate(
                total=Coalesce(Sum('valor_pago'), Value(0), output_field=DecimalField())
            )['total']
            
            saldo_disponible = float(op.valor_total) - float(total_pagado)
            
            # Solo incluir si hay saldo disponible para pagar
            if saldo_disponible <= 0:
                continue
            
            # Obtener datos del beneficiario
            beneficiario = op.rp.beneficiario if op.rp and op.rp.beneficiario else None
            
            # Construir nombre del beneficiario
            if beneficiario:
                if beneficiario.tipo_persona == 'JURIDICA':
                    beneficiario_nombre = beneficiario.razon_social or ''
                else:
                    nombres = ' '.join(filter(None, [
                        beneficiario.primer_nombre,
                        beneficiario.segundo_nombre
                    ]))
                    apellidos = ' '.join(filter(None, [
                        beneficiario.primer_apellido,
                        beneficiario.segundo_apellido
                    ]))
                    beneficiario_nombre = f"{nombres} {apellidos}".strip()
                
                beneficiario_documento = beneficiario.numero_identificacion
                
                # Información bancaria del beneficiario
                # banco es FK a CatalogoEntidad, obtener el nombre
                banco = beneficiario.banco.nombre if beneficiario.banco else ''
                tipo_cuenta = beneficiario.tipo_cuenta or ''
                numero_cuenta = beneficiario.numero_cuenta or ''
                # titular_cuenta puede no existir, usar nombre del beneficiario
                titular_cuenta = getattr(beneficiario, 'titular_cuenta', None) or beneficiario_nombre
            else:
                beneficiario_nombre = 'Sin beneficiario'
                beneficiario_documento = ''
                banco = ''
                tipo_cuenta = ''
                numero_cuenta = ''
                titular_cuenta = ''
            
            ops_para_pago.append({
                'id': op.id,
                'numero_op': op.numero_op,
                'valor_total': m2(op.valor_total),
                'valor_pagado': m2(total_pagado),
                'saldo_disponible': saldo_disponible,
                'objeto_obligacion': op.objeto_obligacion,
                'beneficiario_nombre': beneficiario_nombre,
                'beneficiario_documento': beneficiario_documento,
                'rp_numero': op.rp.numero_rp if op.rp else '',
                'contrato_numero': op.rp.numero_contrato if op.rp else '',
                # Información bancaria
                'banco': banco,
                'tipo_cuenta': tipo_cuenta,
                'numero_cuenta': numero_cuenta,
                'titular_cuenta': titular_cuenta,
                # Fechas
                'fecha_causacion': op.fecha_causacion.isoformat() if op.fecha_causacion else None,
            })
        
        return Response({
            'count': len(ops_para_pago),
            'results': ops_para_pago
        })

    # =========================================================================
    # IMPORTACIÓN EXCEL - Para migración de datos históricos
    # =========================================================================
    
    @action(detail=False, methods=['post'], url_path='importar_excel')
    def importar_excel(self, request):
        """
        Importar OPs desde archivo Excel.
        
        POST /api/v1/obligaciones-presupuestales/importar_excel/
        
        Body (form-data): 
            - file: archivo.xlsx
            - vigencia_fiscal: 2025
            - modo_historico: true/false (si es true, permite estados finales)
        
        Campos requeridos en Excel (solo presupuestales):
        - rp_numero: Número del RP asociado
        - objeto_obligacion: Descripción de la obligación
        - valor_total: Valor de la obligación
        
        Campos opcionales:
        - cuota_id: ID de cuota del cronograma (si aplica)
        - observaciones: Texto libre
        - estado: ELABORADA, CAUSADA, PAGADA (solo modo histórico)
        - fecha_causacion: Fecha de causación (si estado=CAUSADA/PAGADA)
        - fecha_pago: Fecha de pago (si estado=PAGADA)
        
        NOTA: Los campos de documento (tipo, número, fecha) NO se requieren
        porque son responsabilidad del área de contratación.
        """
        from datetime import datetime, date
        from decimal import Decimal
        from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal, EstadoRP
        from apps.presupuestal.infrastructure.models.rp.rp_detalle_model import CronogramaPago, EstadoCronograma
        
        # Validar archivo
        if 'file' not in request.FILES:
            return Response(
                {'error': 'No se proporcionó archivo'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        archivo = request.FILES['file']
        
        if not archivo.name.endswith(('.xlsx', '.xls')):
            return Response(
                {'error': 'El archivo debe ser formato Excel (.xlsx o .xls)'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = get_user_empresa(request)
        vigencia_fiscal = request.data.get('vigencia_fiscal')
        modo_historico = request.data.get('modo_historico', 'false').lower() == 'true'
        
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not vigencia_fiscal:
            return Response(
                {'error': 'Debe proporcionar la vigencia fiscal'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            vigencia_fiscal = int(vigencia_fiscal)
        except ValueError:
            return Response(
                {'error': 'La vigencia fiscal debe ser un número válido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            import openpyxl
            from io import BytesIO
            
            wb = openpyxl.load_workbook(BytesIO(archivo.read()))
            
            # Seleccionar hoja correcta (buscar Importar_OPs o usar activa)
            if 'Importar_OPs' in wb.sheetnames:
                ws = wb['Importar_OPs']
            else:
                ws = wb.active
            
            resultados = {
                'importados': 0,
                'errores': [],
                'total_procesados': 0,
                'ops_creadas': [],
                'advertencias': [],
                'modo_historico': modo_historico
            }
            
            # Leer encabezados desde fila 1
            encabezados = [str(cell.value).strip() if cell.value else f'col_{i}' for i, cell in enumerate(ws[1])]
            
            ESTADOS_VALIDOS = ['ELABORADA', 'CAUSADA', 'PAGADA']
            
            with transaction.atomic():
                for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                    datos = dict(zip(encabezados, row))
                    
                    # Ignorar filas de metadatos de la plantilla
                    primer_valor = str(row[0]) if row[0] else ''
                    if primer_valor in ['REQUERIDO', 'Opcional', 'rp_numero']:
                        continue
                    if 'Número del RP' in primer_valor or 'INGRESE SUS DATOS' in primer_valor:
                        continue
                    if 'EJEMPLOS' in str(datos):
                        continue
                    
                    # Verificar fila vacía
                    if not datos.get('rp_numero') and not datos.get('valor_total'):
                        continue
                    
                    resultados['total_procesados'] += 1
                    
                    try:
                        # Validar campos requeridos (SOLO presupuestales)
                        campos_requeridos = ['rp_numero', 'objeto_obligacion', 'valor_total']
                        campos_faltantes = [c for c in campos_requeridos if not datos.get(c)]
                        
                        if campos_faltantes:
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': f'Campos faltantes: {", ".join(campos_faltantes)}'
                            })
                            continue
                        
                        # Buscar RP
                        rp_numero = str(datos['rp_numero']).strip()
                        try:
                            rp = RegistroPresupuestal.objects.get(
                                empresa=empresa,
                                numero_rp=rp_numero,
                                vigencia_fiscal=vigencia_fiscal
                            )
                        except RegistroPresupuestal.DoesNotExist:
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': f'RP no encontrado: {rp_numero}'
                            })
                            continue
                        
                        # Validar que RP esté expedido y activo
                        if rp.estado != EstadoRP.EXPEDIDO or not rp.activo:
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': f'RP {rp_numero} no está disponible (estado: {rp.estado})'
                            })
                            continue
                        
                        # Procesar valor
                        try:
                            val_str = str(datos['valor_total']).strip().replace(',', '')
                            valor_total = Decimal(val_str)
                            if valor_total <= 0:
                                raise ValueError("Debe ser positivo")
                        except (ValueError, TypeError):
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': f'Valor inválido: {datos["valor_total"]}'
                            })
                            continue
                        
                        # Validar saldo disponible del RP
                        if valor_total > rp.saldo_disponible:
                            resultados['advertencias'].append({
                                'fila': row_num,
                                'advertencia': f'Valor ({valor_total}) excede saldo disponible del RP ({rp.saldo_disponible})'
                            })
                        
                        # Procesar cuota_id si existe
                        cuota_cronograma = None
                        cuota_id = datos.get('cuota_id')
                        if cuota_id:
                            try:
                                cuota_id = int(cuota_id)
                                cuota_cronograma = CronogramaPago.objects.get(id=cuota_id, rp=rp)
                                
                                if cuota_cronograma.obligacion:
                                    resultados['errores'].append({
                                        'fila': row_num,
                                        'error': f'Cuota {cuota_id} ya tiene OP asociada'
                                    })
                                    continue
                                
                                if valor_total > cuota_cronograma.valor_cuota:
                                    resultados['errores'].append({
                                        'fila': row_num,
                                        'error': f'Valor ({valor_total}) excede valor de cuota ({cuota_cronograma.valor_cuota})'
                                    })
                                    continue
                                    
                            except (ValueError, TypeError):
                                resultados['errores'].append({
                                    'fila': row_num,
                                    'error': f'cuota_id inválido: {cuota_id}'
                                })
                                continue
                            except CronogramaPago.DoesNotExist:
                                resultados['errores'].append({
                                    'fila': row_num,
                                    'error': f'Cuota {cuota_id} no encontrada o no pertenece al RP'
                                })
                                continue
                        
                        # Estado (solo en modo histórico)
                        estado = EstadoOP.ELABORADA
                        if modo_historico and datos.get('estado'):
                            estado_str = str(datos['estado']).strip().upper()
                            if estado_str in ESTADOS_VALIDOS:
                                estado = estado_str
                            else:
                                resultados['advertencias'].append({
                                    'fila': row_num,
                                    'advertencia': f'Estado "{estado_str}" inválido, se usará ELABORADA.'
                                })
                        
                        # Generar número de OP
                        ultimo = ObligacionPresupuestal.objects.filter(
                            empresa=empresa, vigencia_fiscal=vigencia_fiscal
                        ).order_by('-id').first()
                        
                        if ultimo:
                            numero = int(ultimo.numero_op.split('-')[-1]) + 1
                        else:
                            numero = 1
                        
                        numero_op = f"OP-{vigencia_fiscal}-{numero:04d}"
                        
                        # Crear OP (sin campos de documento - responsabilidad de contratación)
                        op = ObligacionPresupuestal.objects.create(
                            empresa=empresa,
                            numero_op=numero_op,
                            vigencia_fiscal=vigencia_fiscal,
                            rp=rp,
                            cuota_cronograma=cuota_cronograma,
                            objeto_obligacion=str(datos['objeto_obligacion']).strip().upper(),
                            valor_total=valor_total,
                            estado=estado,
                            observaciones=str(datos.get('observaciones', '') or '') + (' [Importado]' if not datos.get('observaciones') else ''),
                            created_by=request.user
                        )
                        
                        # Si el estado es CAUSADA o PAGADA en modo histórico, actualizar fechas
                        if modo_historico:
                            fecha_causacion = None
                            fecha_pago = None
                            
                            # Procesar fecha_causacion (soporta DD/MM/AAAA y YYYY-MM-DD)
                            if datos.get('fecha_causacion'):
                                fc = datos['fecha_causacion']
                                if isinstance(fc, str):
                                    fc = fc.strip()
                                    for fmt in ['%d/%m/%Y', '%Y-%m-%d']:
                                        try:
                                            fecha_causacion = datetime.strptime(fc, fmt).date()
                                            break
                                        except ValueError:
                                            continue
                                elif isinstance(fc, datetime):
                                    fecha_causacion = fc.date()
                                elif hasattr(fc, 'date'):
                                    fecha_causacion = fc
                            
                            # Procesar fecha_pago (soporta DD/MM/AAAA y YYYY-MM-DD)
                            if datos.get('fecha_pago'):
                                fp = datos['fecha_pago']
                                if isinstance(fp, str):
                                    fp = fp.strip()
                                    for fmt in ['%d/%m/%Y', '%Y-%m-%d']:
                                        try:
                                            fecha_pago = datetime.strptime(fp, fmt).date()
                                            break
                                        except ValueError:
                                            continue
                                elif isinstance(fp, datetime):
                                    fecha_pago = fp.date()
                                elif hasattr(fp, 'date'):
                                    fecha_pago = fp
                            
                            if estado in ['CAUSADA', 'PAGADA']:
                                op.fecha_causacion = fecha_causacion or timezone.now().date()
                                op.causado_por = request.user
                            if estado == 'PAGADA':
                                op.fecha_pago = fecha_pago or timezone.now().date()
                            op.save()
                        
                        # Crear detalles de rubro heredando del RP (solo para trazabilidad/reportes)
                        num_cuotas = rp.cronograma_pagos.count() if rp.tiene_cronograma else 1
                        op.crear_detalles_rubro(usuario=request.user, num_cuotas=num_cuotas)
                        
                        # NOTA: No se afecta el rubro aquí porque ya se hizo al crear el RP
                        # (Decreto 111 de 1996 - El RP afecta definitivamente el rubro)
                        
                        # Actualizar cuota del cronograma si existe
                        if cuota_cronograma:
                            cuota_cronograma.obligacion = op
                            cuota_cronograma.estado = EstadoCronograma.OP_GENERADA
                            cuota_cronograma.fecha_generacion_op = timezone.now()
                            cuota_cronograma.save(update_fields=['obligacion', 'estado', 'fecha_generacion_op'])
                        
                        resultados['importados'] += 1
                        resultados['ops_creadas'].append({
                            'fila': row_num,
                            'numero_op': numero_op,
                            'rp': rp_numero,
                            'valor': m2(valor_total),
                            'estado': estado,
                            'cuota_vinculada': cuota_cronograma.numero_cuota if cuota_cronograma else None
                        })
                        
                    except Exception as e:
                        resultados['errores'].append({
                            'fila': row_num,
                            'error': str(e)
                        })
            
            return Response(resultados)
            
        except Exception as e:
            return Response(
                {'error': f'Error al procesar archivo: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'], url_path='descargar_plantilla')
    def descargar_plantilla(self, request):
        """
        Descargar plantilla Excel para importación de OPs
        
        GET /api/v1/obligaciones-presupuestales/descargar_plantilla/
        
        Genera plantilla simplificada enfocada en el área de presupuesto.
        Los campos de documento son responsabilidad de contratación.
        """
        from django.http import HttpResponse
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        from openpyxl.comments import Comment
        from io import BytesIO
        
        from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal, EstadoRP
        from apps.presupuestal.infrastructure.models.rp.rp_detalle_model import CronogramaPago
        from apps.comun.utils.empresa_context import get_vigencia_activa
        
        empresa = get_user_empresa(request)
        vigencia_fiscal = request.query_params.get('vigencia_fiscal')
        
        if not vigencia_fiscal:
            vigencia_fiscal = get_vigencia_activa(request)
        
        try:
            vigencia_fiscal = int(vigencia_fiscal) if vigencia_fiscal else None
        except (ValueError, TypeError):
            vigencia_fiscal = None
        
        if not vigencia_fiscal:
            return Response(
                {'error': 'No hay vigencia fiscal activa configurada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        wb = openpyxl.Workbook()
        
        # Estilos comunes
        header_font = Font(bold=True, color='FFFFFF')
        header_fill_blue = PatternFill(start_color='1E40AF', end_color='1E40AF', fill_type='solid')
        header_fill_green = PatternFill(start_color='059669', end_color='059669', fill_type='solid')
        ref_fill = PatternFill(start_color='F3F4F6', end_color='F3F4F6', fill_type='solid')
        available_fill = PatternFill(start_color='D4EDDA', end_color='D4EDDA', fill_type='solid')
        used_fill = PatternFill(start_color='F8D7DA', end_color='F8D7DA', fill_type='solid')
        thin_border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin')
        )
        
        # ============ HOJA 1: RPs Disponibles (REFERENCIA) ============
        ws_rps = wb.active
        ws_rps.title = "RPs_Disponibles"
        
        rp_headers = ['rp_numero', 'beneficiario', 'nit', 'objeto', 'valor_contrato', 
                      'valor_obligado', 'saldo_disponible', 'tiene_cronograma']
        
        for col, h in enumerate(rp_headers, 1):
            cell = ws_rps.cell(row=1, column=col, value=h)
            cell.font = header_font
            cell.fill = header_fill_blue
            cell.border = thin_border
            ws_rps.column_dimensions[get_column_letter(col)].width = 18 if h not in ['objeto', 'beneficiario'] else 35
        
        # Obtener RPs expedidos con saldo disponible
        rps = RegistroPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia_fiscal,
            estado=EstadoRP.EXPEDIDO,
            activo=True
        ).select_related('beneficiario').order_by('numero_rp')
        
        for row, rp in enumerate(rps, 2):
            ws_rps.cell(row=row, column=1, value=rp.numero_rp)
            ws_rps.cell(row=row, column=2, value=rp.beneficiario.nombre_completo if rp.beneficiario else '')
            ws_rps.cell(row=row, column=3, value=rp.beneficiario.numero_identificacion if rp.beneficiario else '')
            ws_rps.cell(row=row, column=4, value=(rp.objeto_contrato or '')[:60])
            ws_rps.cell(row=row, column=5, value=m2(rp.valor_contrato or 0))
            ws_rps.cell(row=row, column=6, value=m2(rp.valor_obligado))
            ws_rps.cell(row=row, column=7, value=m2(rp.saldo_disponible))
            ws_rps.cell(row=row, column=8, value='SÍ' if rp.tiene_cronograma else 'NO')
            
            for c in range(1, len(rp_headers) + 1):
                ws_rps.cell(row=row, column=c).fill = ref_fill
                ws_rps.cell(row=row, column=c).border = thin_border
        
        # ============ HOJA 2: Cuotas del Cronograma (REFERENCIA) ============
        ws_cuotas = wb.create_sheet("Cuotas_Cronograma")
        
        cuota_headers = ['cuota_id', 'rp_numero', 'beneficiario', 'cuota_num', 
                         'fecha_programada', 'valor_cuota', 'disponible']
        
        for col, h in enumerate(cuota_headers, 1):
            cell = ws_cuotas.cell(row=1, column=col, value=h)
            cell.font = header_font
            cell.fill = header_fill_blue
            cell.border = thin_border
            ws_cuotas.column_dimensions[get_column_letter(col)].width = 18 if h != 'beneficiario' else 30
        
        cuotas = CronogramaPago.objects.filter(
            rp__empresa=empresa,
            rp__vigencia_fiscal=vigencia_fiscal,
            rp__estado=EstadoRP.EXPEDIDO,
            rp__activo=True
        ).select_related('rp', 'rp__beneficiario', 'obligacion').order_by('rp__numero_rp', 'numero_cuota')
        
        for row, cuota in enumerate(cuotas, 2):
            tiene_op = cuota.obligacion is not None
            disponible = 'NO' if tiene_op else 'SÍ'
            
            ws_cuotas.cell(row=row, column=1, value=cuota.id)
            ws_cuotas.cell(row=row, column=2, value=cuota.rp.numero_rp)
            ws_cuotas.cell(row=row, column=3, value=cuota.rp.beneficiario.nombre_completo if cuota.rp.beneficiario else '')
            ws_cuotas.cell(row=row, column=4, value=cuota.numero_cuota)
            ws_cuotas.cell(row=row, column=5, value=cuota.fecha_pago_programada.isoformat() if cuota.fecha_pago_programada else '')
            ws_cuotas.cell(row=row, column=6, value=m2(cuota.valor_cuota))
            ws_cuotas.cell(row=row, column=7, value=disponible)
            
            row_fill = used_fill if tiene_op else available_fill
            for c in range(1, len(cuota_headers) + 1):
                ws_cuotas.cell(row=row, column=c).fill = row_fill
                ws_cuotas.cell(row=row, column=c).border = thin_border
        
        # ============ HOJA 3: Importar OPs (PRINCIPAL) ============
        ws_import = wb.create_sheet("Importar_OPs")
        
        # Solo campos presupuestales - SIN campos de documento (responsabilidad de contratación)
        import_headers = [
            ('rp_numero', 'Número del RP (copiar de RPs_Disponibles)', True),
            ('cuota_id', 'ID de cuota si aplica (copiar de Cuotas_Cronograma)', False),
            ('objeto_obligacion', 'Descripción de la obligación/pago', True),
            ('valor_total', 'Valor de la obligación (sin separadores)', True),
            ('observaciones', 'Notas adicionales', False),
            ('estado', 'Solo modo histórico: ELABORADA, CAUSADA, PAGADA', False),
            ('fecha_causacion', 'Solo si estado=CAUSADA/PAGADA (DD/MM/AAAA)', False),
            ('fecha_pago', 'Solo si estado=PAGADA (DD/MM/AAAA)', False),
        ]
        
        required_fill = PatternFill(start_color='FFE699', end_color='FFE699', fill_type='solid')
        optional_fill = PatternFill(start_color='E2EFDA', end_color='E2EFDA', fill_type='solid')
        
        for col, (name, desc, is_required) in enumerate(import_headers, 1):
            # Fila 1: Nombre del campo
            cell = ws_import.cell(row=1, column=col, value=name)
            cell.font = header_font
            cell.fill = header_fill_blue if is_required else header_fill_green
            cell.border = thin_border
            cell.alignment = Alignment(horizontal='center')
            ws_import.column_dimensions[get_column_letter(col)].width = 22
            
            # Fila 2: Indicador REQUERIDO/Opcional
            indicator = ws_import.cell(row=2, column=col, value='REQUERIDO' if is_required else 'Opcional')
            indicator.fill = required_fill if is_required else optional_fill
            indicator.alignment = Alignment(horizontal='center')
            indicator.border = thin_border
            
            # Fila 3: Descripción
            desc_cell = ws_import.cell(row=3, column=col, value=desc)
            desc_cell.alignment = Alignment(wrap_text=True)
            desc_cell.border = thin_border
        
        ws_import.row_dimensions[3].height = 40
        
        # Fila 4: Ejemplo
        ejemplo = ['RP-2025-0001', '', 'Pago servicios mes enero', '5000000', 'Primera cuota', '', '', '']
        for col, val in enumerate(ejemplo, 1):
            cell = ws_import.cell(row=4, column=col, value=val)
            cell.fill = PatternFill(start_color='FFF2CC', end_color='FFF2CC', fill_type='solid')
            cell.border = thin_border
        
        # Nota: Los datos del usuario inician en fila 5
        nota = ws_import.cell(row=5, column=1, value="↓ INGRESE SUS DATOS DESDE ESTA FILA ↓")
        nota.font = Font(bold=True, color="FF0000")
        ws_import.merge_cells(start_row=5, start_column=1, end_row=5, end_column=len(import_headers))
        
        # ============ HOJA 4: Instrucciones ============
        ws_inst = wb.create_sheet("Instrucciones")
        
        instrucciones = [
            "═══════════════════════════════════════════════════════════════════",
            f"PLANTILLA PARA IMPORTACIÓN DE OPs - Vigencia {vigencia_fiscal}",
            "═══════════════════════════════════════════════════════════════════",
            "",
            "NOTA IMPORTANTE:",
            "Los campos de documento soporte (tipo, número, fecha) NO se incluyen",
            "porque son responsabilidad del área de contratación, no de presupuesto.",
            "El área de presupuesto crea las OPs cuando recibe la carpeta aprobada.",
            "",
            "HOJAS DEL ARCHIVO:",
            "─────────────────────────────────────────────────────────────────────",
            "1. RPs_Disponibles: Lista de RPs expedidos con saldo (REFERENCIA)",
            "2. Cuotas_Cronograma: Cuotas programadas disponibles (REFERENCIA)",  
            "3. Importar_OPs: Hoja donde debe llenar los datos a importar",
            "4. Instrucciones: Esta guía",
            "",
            "CAMPOS REQUERIDOS (Azul/Amarillo):",
            "─────────────────────────────────────────────────────────────────────",
            "• rp_numero: Copiar exactamente desde RPs_Disponibles",
            "• objeto_obligacion: Descripción del pago o servicio",
            "• valor_total: Valor numérico SIN separadores de miles",
            "",
            "CAMPOS OPCIONALES (Verde):",
            "─────────────────────────────────────────────────────────────────────",
            "• cuota_id: Si el RP tiene cronograma, copiar el ID desde Cuotas_Cronograma",
            "• observaciones: Notas adicionales",
            "• estado/fecha_causacion/fecha_pago: Solo para modo histórico (migración)",
            "",
            "VALIDACIONES:",
            "─────────────────────────────────────────────────────────────────────",
            "✓ El RP debe existir y estar EXPEDIDO",
            "✓ El valor no puede exceder el saldo disponible del RP",
            "✓ Si usa cuota_id, el valor no puede exceder el valor de la cuota",
            "✓ Las cuotas en ROJO ya tienen OP y no se pueden usar",
            "",
            f"Generado: {timezone.now().strftime('%Y-%m-%d %H:%M')}",
        ]
        
        for row, text in enumerate(instrucciones, 1):
            cell = ws_inst.cell(row=row, column=1, value=text)
            if text.startswith("═") or text.startswith("PLANTILLA") or text.startswith("NOTA") or text.startswith("HOJAS") or text.startswith("CAMPOS") or text.startswith("VALIDACIONES"):
                cell.font = Font(bold=True)
        ws_inst.column_dimensions['A'].width = 75
        
        # Generar archivo
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        response = HttpResponse(
            output.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename=plantilla_ops_{vigencia_fiscal}.xlsx'
        return response

