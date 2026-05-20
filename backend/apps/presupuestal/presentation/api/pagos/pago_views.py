from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.utils import timezone
from apps.comun.utils.money import m2
from django.db import transaction

from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal, EstadoPP
from apps.presupuestal.infrastructure.models.pagos.pp_detalle_rubro_model import PPDetalleRubro
from apps.presupuestal.presentation.serializers.pagos.pago_serializers import (
    PagoPresupuestalSerializer, CrearPagoSerializer, EditarPagoSerializer,
    ConfirmarPagoSerializer, AnularPagoSerializer
)
from apps.comun.utils.empresa_context import get_user_empresa, get_vigencia_activa
from apps.comun.utils.search_utils import get_beneficiarios_ids_unaccent


class PagoPresupuestalViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar los Pagos Presupuestales (PP)
    
    Flujo simplificado:
    - ELABORADO: PP creado, pendiente de pago
    - PAGADO: Pago confirmado con fecha_expedicion
    - ANULADO: Pago anulado (solo desde ELABORADO)
    """
    queryset = PagoPresupuestal.objects.all()
    serializer_class = PagoPresupuestalSerializer
    permission_classes = [IsAuthenticated]
    # Nota: SearchFilter removido porque manejamos búsqueda personalizada en get_queryset
    # con soporte para búsqueda insensible a acentos en beneficiarios
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['vigencia_fiscal', 'estado', 'op_id', 'medio_pago']
    ordering_fields = ['numero_pp', 'valor_pago', 'created_at']

    def get_queryset(self):
        """Filtrar por empresa del usuario con búsqueda mejorada"""
        from django.db.models import Q
        
        empresa = get_user_empresa(self.request)
        queryset = super().get_queryset().filter(empresa=empresa).select_related(
            'op', 'op__rp', 'op__rp__beneficiario'
        ).prefetch_related('detalles_rubro', 'detalles_rubro__rubro_presupuestal')
        
        # Búsqueda general mejorada (como en CDPs)
        search = self.request.query_params.get('search')
        if search:
            search = search.strip()
            # Primero intentar búsqueda exacta por número de PP
            queryset_exacto = queryset.filter(numero_pp__iexact=search)
            if queryset_exacto.exists():
                return queryset_exacto.order_by('-created_at')
            
            # Obtener IDs de beneficiarios con búsqueda insensible a acentos
            beneficiarios_ids = get_beneficiarios_ids_unaccent(search)
            
            # Si no hay coincidencia exacta, buscar en múltiples campos
            queryset = queryset.filter(
                Q(numero_pp__icontains=search) |
                Q(op__numero_op__icontains=search) |
                Q(op__rp__numero_rp__icontains=search) |
                Q(op__rp__numero_contrato__icontains=search) |
                Q(concepto_pago__icontains=search) |
                Q(numero_comprobante_pago__icontains=search) |
                Q(op__rp__beneficiario_id__in=beneficiarios_ids) |
                Q(detalles_rubro__rubro_presupuestal__codigo_completo__icontains=search) |
                Q(detalles_rubro__rubro_presupuestal__nombre_cuenta__icontains=search)
            ).distinct()
        
        return queryset

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """Crear un nuevo Pago Presupuestal en estado ELABORADO"""
        empresa = get_user_empresa(request)
        serializer = CrearPagoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Generar número de PP
        vigencia = request.data.get('vigencia_fiscal', get_vigencia_activa(request))
        ultimo = PagoPresupuestal.objects.filter(
            empresa=empresa, vigencia_fiscal=vigencia
        ).order_by('-id').first()
        
        if ultimo:
            numero = int(ultimo.numero_pp.split('-')[-1]) + 1
        else:
            numero = 1
            
        numero_pp = f"PP-{vigencia}-{numero:04d}"
        
        pago = serializer.save(
            empresa=empresa,
            vigencia_fiscal=vigencia,
            numero_pp=numero_pp,
            created_by=request.user,
            estado=EstadoPP.ELABORADO
        )
        
        # Crear detalles de rubro desde la OP
        PPDetalleRubro.crear_desde_op(pago, usuario=request.user)
        
        # Refrescar para incluir detalles
        pago.refresh_from_db()
        
        return Response(
            PagoPresupuestalSerializer(pago).data,
            status=status.HTTP_201_CREATED
        )

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        """Actualizar un PP - Solo permitido en estado ELABORADO"""
        pago = self.get_object()
        
        if pago.estado != EstadoPP.ELABORADO:
            return Response(
                {'error': 'Solo se pueden editar pagos en estado ELABORADO'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Guardar el valor anterior para detectar cambios
        valor_anterior = pago.valor_pago
        
        serializer = EditarPagoSerializer(pago, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        pago = serializer.save()
        
        # Si cambió el valor del pago, recalcular los detalles de rubro
        if pago.valor_pago != valor_anterior:
            # Eliminar detalles anteriores
            pago.detalles_rubro.all().delete()
            # Crear nuevos detalles con el nuevo valor
            PPDetalleRubro.crear_desde_op(pago, request.user)
        
        return Response(PagoPresupuestalSerializer(pago).data)

    @transaction.atomic
    def partial_update(self, request, *args, **kwargs):
        """Actualización parcial de un PP - Solo permitido en estado ELABORADO"""
        return self.update(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def confirmar_pago(self, request, pk=None):
        """
        Confirmar el pago (ELABORADO → PAGADO)
        Requiere fecha_expedicion
        """
        import logging
        logger = logging.getLogger(__name__)
        
        pago = self.get_object()
        serializer = ConfirmarPagoSerializer(data=request.data)
        
        if not serializer.is_valid():
            logger.error(f"Error de validación: {serializer.errors}")
            return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            vd = serializer.validated_data

            # Campos obligatorios / siempre presentes
            pago.fecha_expedicion = vd['fecha_expedicion']

            if vd.get('numero_comprobante'):
                pago.numero_comprobante_pago = vd['numero_comprobante']

            if vd.get('observaciones'):
                pago.observaciones = vd['observaciones']

            # ── Contingencia: cambio de medio de pago al confirmar ──
            # Permite al tesorero cambiar a CHEQUE cuando el portal
            # bancario no está disponible, sin salir del flujo de confirmación.
            if vd.get('medio_pago'):
                pago.medio_pago = vd['medio_pago']

            if vd.get('numero_cheque') is not None:
                pago.numero_cheque = vd['numero_cheque'] or None

            if vd.get('banco') is not None:
                pago.banco = vd['banco'] or None

            if vd.get('tipo_cuenta') is not None:
                pago.tipo_cuenta = vd['tipo_cuenta'] or None

            if vd.get('numero_cuenta') is not None:
                pago.numero_cuenta = vd['numero_cuenta'] or None

            if vd.get('titular_cuenta') is not None:
                pago.titular_cuenta = vd['titular_cuenta'] or None

            pago.save()

            # Confirmar el pago usando el método del modelo
            pago.confirmar_pago(request.user)

            # La integración contable se genera automáticamente vía signals (contabilidad.signals)
            return Response({
                'status': 'Pago confirmado exitosamente',
                'data': PagoPresupuestalSerializer(pago).data
            })
        except Exception as e:
            logger.error(f"Error al confirmar pago: {str(e)}", exc_info=True)
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'])
    def anular(self, request, pk=None):
        """
        Anular un pago (ELABORADO → ANULADO)
        Solo se puede anular desde estado ELABORADO
        """
        pago = self.get_object()
        serializer = AnularPagoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            pago.anular(serializer.validated_data['motivo_anulacion'])
            
            return Response({
                'status': 'Pago anulado correctamente',
                'data': PagoPresupuestalSerializer(pago).data
            })
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """
        Obtener estadísticas de pagos - formato simplificado
        Estados: ELABORADO, PAGADO, ANULADO
        """
        empresa = get_user_empresa(request)
        vigencia = request.query_params.get('vigencia', get_vigencia_activa(request))
        
        queryset = self.get_queryset().filter(vigencia_fiscal=vigencia)
        
        from django.db.models import Sum
        
        elaborados = queryset.filter(estado=EstadoPP.ELABORADO)
        pagados = queryset.filter(estado=EstadoPP.PAGADO)
        anulados = queryset.filter(estado=EstadoPP.ANULADO)
        
        return Response({
            'empresa_id': empresa.id if empresa else None,
            'vigencia': vigencia,
            'total_elaborados': elaborados.count(),
            'total_pagados': pagados.count(),
            'total_anulados': anulados.count(),
            'total_general': queryset.count(),
            'valor_elaborados': m2(elaborados.aggregate(total=Sum('valor_pago'))['total'] or 0),
            'valor_pagados': m2(pagados.aggregate(total=Sum('valor_pago'))['total'] or 0),
            'valor_anulados': m2(anulados.aggregate(total=Sum('valor_pago'))['total'] or 0),
            'valor_total': m2(queryset.aggregate(total=Sum('valor_pago'))['total'] or 0),
            'pps_pendientes': elaborados.count(),
        })

    # =========================================================================
    # IMPORTACIÓN EXCEL - Para migración de datos históricos
    # =========================================================================
    
    @action(detail=False, methods=['post'], url_path='importar_excel')
    def importar_excel(self, request):
        """
        Importar Pagos desde archivo Excel (migración de datos históricos)
        
        POST /api/v1/pagos-presupuestales/importar_excel/
        Body (form-data): 
            - file: archivo.xlsx
            - vigencia_fiscal: 2025
            - modo_historico: true/false (si es true, permite estados PAGADO)
        
        Campos requeridos en Excel:
        - op_numero: Número de la OP asociada (debe existir)
        - medio_pago: TRANSFERENCIA, CHEQUE, CONSIGNACION, EFECTIVO, NOTA_CREDITO
        - valor_pago: Monto del pago
        - concepto_pago: Descripción del pago
        
        Campos opcionales:
        - banco: Nombre del banco
        - tipo_cuenta: AHORROS, CORRIENTE
        - numero_cuenta: Número de cuenta bancaria
        - titular_cuenta: Nombre del titular
        - fecha_expedicion: Fecha del pago (YYYY-MM-DD) - obligatoria si estado=PAGADO
        - numero_comprobante: Comprobante de tesorería
        - estado: ELABORADO, PAGADO (default: ELABORADO, o PAGADO si hay fecha_expedicion en modo histórico)
        - observaciones: Texto libre
        """
        from datetime import datetime, date
        from decimal import Decimal
        from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal
        from apps.presupuestal.infrastructure.models.pagos.pago_model import MedioPago
        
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
            ws = wb.active
            
            resultados = {
                'importados': 0,
                'errores': [],
                'total_procesados': 0,
                'pagos_creados': [],
                'advertencias': [],
                'modo_historico': modo_historico
            }
            
            encabezados = [cell.value for cell in ws[1]]
            
            # Mapeos válidos
            MEDIOS_PAGO = ['TRANSFERENCIA', 'CHEQUE', 'CONSIGNACION', 'EFECTIVO', 'NOTA_CREDITO']
            TIPOS_CUENTA = ['AHORROS', 'CORRIENTE']
            ESTADOS_VALIDOS = ['ELABORADO', 'PAGADO']
            
            with transaction.atomic():
                for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                    resultados['total_procesados'] += 1
                    datos = dict(zip(encabezados, row))
                    
                    # Verificar fila vacía
                    if not any(datos.get(campo) for campo in ['op_numero', 'valor_pago']):
                        resultados['errores'].append({
                            'fila': row_num,
                            'error': 'Fila vacía'
                        })
                        continue
                    
                    try:
                        # Validar campos requeridos
                        campos_requeridos = ['op_numero', 'medio_pago', 'valor_pago', 'concepto_pago']
                        campos_faltantes = [c for c in campos_requeridos if not datos.get(c)]
                        
                        if campos_faltantes:
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': f'Campos faltantes: {", ".join(campos_faltantes)}'
                            })
                            continue
                        
                        # Buscar OP
                        op_numero = str(datos['op_numero']).strip()
                        try:
                            op = ObligacionPresupuestal.objects.get(
                                empresa=empresa,
                                numero_op=op_numero,
                                vigencia_fiscal=vigencia_fiscal
                            )
                        except ObligacionPresupuestal.DoesNotExist:
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': f'OP no encontrada: {op_numero}'
                            })
                            continue
                        
                        # Validar medio de pago
                        medio_pago = str(datos['medio_pago']).strip().upper()
                        if medio_pago not in MEDIOS_PAGO:
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': f'Medio de pago inválido: {medio_pago}. Válidos: {", ".join(MEDIOS_PAGO)}'
                            })
                            continue
                        
                        # Procesar valor
                        try:
                            valor_pago = Decimal(str(datos['valor_pago']))
                            if valor_pago <= 0:
                                raise ValueError("Debe ser positivo")
                        except (ValueError, TypeError):
                            resultados['errores'].append({
                                'fila': row_num,
                                'error': f'Valor inválido: {datos["valor_pago"]}'
                            })
                            continue
                        
                        # Procesar fecha de expedición (si existe)
                        fecha_expedicion = None
                        if datos.get('fecha_expedicion'):
                            fecha_exp = datos['fecha_expedicion']
                            if isinstance(fecha_exp, str):
                                fecha_exp = fecha_exp.strip()
                                # Soportar formatos: dd-mm-aaaa, dd/mm/aaaa, aaaa-mm-dd
                                for fmt in ['%d-%m-%Y', '%d/%m/%Y', '%Y-%m-%d']:
                                    try:
                                        fecha_expedicion = datetime.strptime(fecha_exp, fmt).date()
                                        break
                                    except ValueError:
                                        continue
                            elif isinstance(fecha_exp, datetime):
                                fecha_expedicion = fecha_exp.date()
                            elif isinstance(fecha_exp, date):
                                fecha_expedicion = fecha_exp
                        
                        # Estado
                        estado = EstadoPP.ELABORADO
                        if modo_historico:
                            # En modo histórico, si hay fecha de expedición, asumir PAGADO
                            if fecha_expedicion:
                                estado = EstadoPP.PAGADO
                            elif datos.get('estado'):
                                estado_str = str(datos['estado']).strip().upper()
                                if estado_str in ESTADOS_VALIDOS:
                                    estado = estado_str
                        
                        # Tipo de cuenta
                        tipo_cuenta = None
                        if datos.get('tipo_cuenta'):
                            tipo_cuenta_str = str(datos['tipo_cuenta']).strip().upper()
                            if tipo_cuenta_str in TIPOS_CUENTA:
                                tipo_cuenta = tipo_cuenta_str
                        
                        # Generar número de PP
                        ultimo = PagoPresupuestal.objects.filter(
                            empresa=empresa, vigencia_fiscal=vigencia_fiscal
                        ).order_by('-id').first()
                        
                        if ultimo:
                            numero = int(ultimo.numero_pp.split('-')[-1]) + 1
                        else:
                            numero = 1
                        
                        numero_pp = f"PP-{vigencia_fiscal}-{numero:04d}"
                        
                        # Crear Pago
                        pago = PagoPresupuestal.objects.create(
                            empresa=empresa,
                            numero_pp=numero_pp,
                            vigencia_fiscal=vigencia_fiscal,
                            op=op,
                            medio_pago=medio_pago,
                            valor_pago=valor_pago,
                            concepto_pago=str(datos['concepto_pago']).strip(),
                            banco=str(datos.get('banco', '') or ''),
                            tipo_cuenta=tipo_cuenta,
                            numero_cuenta=str(datos.get('numero_cuenta', '') or ''),
                            titular_cuenta=str(datos.get('titular_cuenta', '') or ''),
                            numero_comprobante_pago=str(datos.get('numero_comprobante', '') or ''),
                            estado=estado,
                            fecha_expedicion=fecha_expedicion,
                            observaciones=str(datos.get('observaciones', '') or ''),
                            created_by=request.user
                        )
                        
                        # Crear detalles de rubro
                        PPDetalleRubro.crear_desde_op(pago, usuario=request.user)
                        
                        # Si es modo histórico y está PAGADO, marcar la OP también
                        if modo_historico and estado == EstadoPP.PAGADO:
                            pago.pagado_por = request.user
                            pago.save()
                            
                            # Actualizar OP si está totalmente pagada
                            from django.db.models import Sum
                            total_pagado = PagoPresupuestal.objects.filter(
                                op=op,
                                estado=EstadoPP.PAGADO
                            ).aggregate(total=Sum('valor_pago'))['total'] or Decimal('0.00')
                            
                            if total_pagado >= op.valor_total:
                                op.estado = 'PAGADA'
                                op.fecha_pago = fecha_expedicion
                                op.save()
                        
                        resultados['importados'] += 1
                        resultados['pagos_creados'].append({
                            'fila': row_num,
                            'numero_pp': numero_pp,
                            'op': op_numero,
                            'valor': m2(valor_pago),
                            'estado': estado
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
        Descargar plantilla Excel para importación de Pagos con OPs disponibles
        
        GET /api/v1/pagos-presupuestales/descargar_plantilla/?vigencia_fiscal=2025
        
        Genera plantilla con:
        - Hoja OPs_Disponibles: OPs causadas con saldo disponible para pago
        - Hoja Beneficiarios: Información bancaria de beneficiarios
        - Hoja Importar_Pagos: Plantilla para llenar los pagos
        - Hoja Instrucciones: Guía de uso
        """
        from django.http import HttpResponse
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        from io import BytesIO
        from django.db.models import Sum
        from django.db.models.functions import Coalesce
        from decimal import Decimal
        
        from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal, EstadoOP
        from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal, EstadoPP as EstadoPPEnum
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
        header_fill_purple = PatternFill(start_color='7030A0', end_color='7030A0', fill_type='solid')
        header_fill_blue = PatternFill(start_color='1E40AF', end_color='1E40AF', fill_type='solid')
        header_fill_green = PatternFill(start_color='059669', end_color='059669', fill_type='solid')
        ref_fill = PatternFill(start_color='F3F4F6', end_color='F3F4F6', fill_type='solid')
        available_fill = PatternFill(start_color='D4EDDA', end_color='D4EDDA', fill_type='solid')
        low_balance_fill = PatternFill(start_color='FFF3CD', end_color='FFF3CD', fill_type='solid')
        thin_border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin')
        )
        
        # ============ HOJA 1: OPs Disponibles (REFERENCIA) ============
        ws_ops = wb.active
        ws_ops.title = "OPs_Disponibles"
        
        op_headers = ['op_numero', 'rp_numero', 'beneficiario', 'nit', 'objeto', 
                      'valor_total', 'valor_pagado', 'saldo_disponible', 'banco', 
                      'tipo_cuenta', 'numero_cuenta', 'fecha_causacion']
        
        for col, h in enumerate(op_headers, 1):
            cell = ws_ops.cell(row=1, column=col, value=h)
            cell.font = header_font
            cell.fill = header_fill_purple
            cell.border = thin_border
            cell.alignment = Alignment(horizontal='center')
            width = 18
            if h == 'objeto':
                width = 60
            elif h == 'beneficiario':
                width = 35
            elif h in ['numero_cuenta']:
                width = 20
            ws_ops.column_dimensions[get_column_letter(col)].width = width
        
        # Obtener OPs causadas con saldo disponible
        ops_causadas = ObligacionPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia_fiscal,
            estado=EstadoOP.CAUSADA
        ).select_related('rp', 'rp__beneficiario', 'rp__beneficiario__banco').order_by('numero_op')
        
        row_num = 2
        for op in ops_causadas:
            # Calcular total ya pagado de esta OP (PPs no anulados)
            from django.db.models import Value, DecimalField
            total_pagado = PagoPresupuestal.objects.filter(
                op=op
            ).exclude(
                estado=EstadoPPEnum.ANULADO
            ).aggregate(
                total=Coalesce(Sum('valor_pago'), Value(0), output_field=DecimalField())
            )['total']
            
            saldo_disponible = float(op.valor_total) - float(total_pagado)
            
            # Solo incluir si hay saldo disponible
            if saldo_disponible <= 0:
                continue
            
            # Datos del beneficiario
            beneficiario = op.rp.beneficiario if op.rp and op.rp.beneficiario else None
            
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
                banco = beneficiario.banco.nombre if beneficiario.banco else ''
                tipo_cuenta = beneficiario.tipo_cuenta or ''
                numero_cuenta = beneficiario.numero_cuenta or ''
            else:
                beneficiario_nombre = 'Sin beneficiario'
                beneficiario_documento = ''
                banco = ''
                tipo_cuenta = ''
                numero_cuenta = ''
            
            ws_ops.cell(row=row_num, column=1, value=op.numero_op)
            ws_ops.cell(row=row_num, column=2, value=op.rp.numero_rp if op.rp else '')
            ws_ops.cell(row=row_num, column=3, value=beneficiario_nombre)
            ws_ops.cell(row=row_num, column=4, value=beneficiario_documento)
            ws_ops.cell(row=row_num, column=5, value=op.objeto_obligacion or '')
            ws_ops.cell(row=row_num, column=6, value=m2(op.valor_total))
            ws_ops.cell(row=row_num, column=7, value=m2(total_pagado))
            ws_ops.cell(row=row_num, column=8, value=saldo_disponible)
            ws_ops.cell(row=row_num, column=9, value=banco)
            ws_ops.cell(row=row_num, column=10, value=tipo_cuenta)
            ws_ops.cell(row=row_num, column=11, value=numero_cuenta)
            ws_ops.cell(row=row_num, column=12, value=op.fecha_causacion.isoformat() if op.fecha_causacion else '')
            
            # Color según saldo
            row_fill = available_fill if saldo_disponible > float(op.valor_total) * 0.5 else low_balance_fill
            for c in range(1, len(op_headers) + 1):
                ws_ops.cell(row=row_num, column=c).fill = row_fill
                ws_ops.cell(row=row_num, column=c).border = thin_border
            
            row_num += 1
        
        # ============ HOJA 2: Beneficiarios (REFERENCIA) ============
        ws_benef = wb.create_sheet("Beneficiarios")
        
        benef_headers = ['nit', 'nombre', 'banco', 'tipo_cuenta', 'numero_cuenta', 'titular']
        
        for col, h in enumerate(benef_headers, 1):
            cell = ws_benef.cell(row=1, column=col, value=h)
            cell.font = header_font
            cell.fill = header_fill_blue
            cell.border = thin_border
            ws_benef.column_dimensions[get_column_letter(col)].width = 22 if h not in ['nombre', 'titular'] else 35
        
        # Obtener beneficiarios únicos de las OPs causadas
        beneficiarios_vistos = set()
        row_num = 2
        for op in ops_causadas:
            if op.rp and op.rp.beneficiario:
                benef = op.rp.beneficiario
                if benef.id in beneficiarios_vistos:
                    continue
                beneficiarios_vistos.add(benef.id)
                
                if benef.tipo_persona == 'JURIDICA':
                    nombre = benef.razon_social or ''
                else:
                    nombres = ' '.join(filter(None, [benef.primer_nombre, benef.segundo_nombre]))
                    apellidos = ' '.join(filter(None, [benef.primer_apellido, benef.segundo_apellido]))
                    nombre = f"{nombres} {apellidos}".strip()
                
                ws_benef.cell(row=row_num, column=1, value=benef.numero_identificacion)
                ws_benef.cell(row=row_num, column=2, value=nombre)
                ws_benef.cell(row=row_num, column=3, value=benef.banco.nombre if benef.banco else '')
                ws_benef.cell(row=row_num, column=4, value=benef.tipo_cuenta or '')
                ws_benef.cell(row=row_num, column=5, value=benef.numero_cuenta or '')
                ws_benef.cell(row=row_num, column=6, value=nombre)
                
                for c in range(1, len(benef_headers) + 1):
                    ws_benef.cell(row=row_num, column=c).fill = ref_fill
                    ws_benef.cell(row=row_num, column=c).border = thin_border
                
                row_num += 1
        
        # ============ HOJA 3: Importar Pagos (PRINCIPAL) ============
        ws_import = wb.create_sheet("Importar_Pagos")
        
        import_headers = [
            ('op_numero', 'Número de la OP (copiar de OPs_Disponibles)', True),
            ('medio_pago', 'TRANSFERENCIA, CHEQUE, CONSIGNACION, EFECTIVO, NOTA_CREDITO', True),
            ('valor_pago', 'Monto del pago (sin separadores)', True),
            ('concepto_pago', 'Descripción del pago', True),
            ('banco', 'Nombre del banco (ver Beneficiarios)', False),
            ('tipo_cuenta', 'AHORROS o CORRIENTE', False),
            ('numero_cuenta', 'Número de cuenta bancaria', False),
            ('titular_cuenta', 'Nombre del titular de la cuenta', False),
            ('fecha_expedicion', 'Fecha del pago DD-MM-AAAA (obligatoria si PAGADO)', False),
            ('numero_comprobante', 'Número de comprobante de tesorería', False),
            ('estado', 'ELABORADO o PAGADO (modo histórico)', False),
            ('observaciones', 'Observaciones adicionales', False),
        ]
        
        required_fill = PatternFill(start_color='FFE699', end_color='FFE699', fill_type='solid')
        optional_fill = PatternFill(start_color='E2EFDA', end_color='E2EFDA', fill_type='solid')
        
        for col, (name, desc, is_required) in enumerate(import_headers, 1):
            cell = ws_import.cell(row=1, column=col, value=name)
            cell.font = header_font
            cell.fill = header_fill_blue if is_required else header_fill_green
            cell.border = thin_border
            cell.alignment = Alignment(horizontal='center')
            ws_import.column_dimensions[get_column_letter(col)].width = 22
            
            indicator = ws_import.cell(row=2, column=col, value='REQUERIDO' if is_required else 'Opcional')
            indicator.fill = required_fill if is_required else optional_fill
            indicator.alignment = Alignment(horizontal='center')
            indicator.border = thin_border
            
            desc_cell = ws_import.cell(row=3, column=col, value=desc)
            desc_cell.alignment = Alignment(wrap_text=True)
            desc_cell.border = thin_border
        
        ws_import.row_dimensions[3].height = 40
        
        # Fila de ejemplo
        ejemplo = [
            'OP-2025-0001', 'TRANSFERENCIA', '5000000', 'Pago factura FV-12345',
            'Bancolombia', 'AHORROS', '123456789', 'Proveedor ABC S.A.S',
            '25-01-2025', 'CP-2025-0150', 'PAGADO', 'Pago importado'
        ]
        for col, val in enumerate(ejemplo, 1):
            cell = ws_import.cell(row=4, column=col, value=val)
            cell.fill = PatternFill(start_color='FFF2CC', end_color='FFF2CC', fill_type='solid')
            cell.border = thin_border
        
        nota = ws_import.cell(row=5, column=1, value="↓ INGRESE SUS DATOS DESDE ESTA FILA ↓")
        nota.font = Font(bold=True, color="FF0000")
        ws_import.merge_cells(start_row=5, start_column=1, end_row=5, end_column=len(import_headers))
        
        # ============ HOJA 4: Instrucciones ============
        ws_inst = wb.create_sheet("Instrucciones")
        
        instrucciones = [
            "═══════════════════════════════════════════════════════════════════",
            f"PLANTILLA PARA IMPORTACIÓN DE PAGOS - Vigencia {vigencia_fiscal}",
            "═══════════════════════════════════════════════════════════════════",
            "",
            "HOJAS DEL ARCHIVO:",
            "─────────────────────────────────────────────────────────────────────",
            "1. OPs_Disponibles: OPs causadas con saldo disponible para pago",
            "   → Verde: Saldo > 50%  |  Amarillo: Saldo < 50%",
            "2. Beneficiarios: Información bancaria de cada beneficiario",
            "3. Importar_Pagos: Hoja donde debe llenar los pagos a importar",
            "4. Instrucciones: Esta guía",
            "",
            "CAMPOS REQUERIDOS (Azul/Amarillo):",
            "─────────────────────────────────────────────────────────────────────",
            "• op_numero: Copiar exactamente desde OPs_Disponibles",
            "• medio_pago: TRANSFERENCIA, CHEQUE, CONSIGNACION, EFECTIVO, NOTA_CREDITO",
            "• valor_pago: Valor numérico SIN separadores de miles",
            "• concepto_pago: Descripción del motivo del pago",
            "",
            "CAMPOS OPCIONALES (Verde):",
            "─────────────────────────────────────────────────────────────────────",
            "• banco/tipo_cuenta/numero_cuenta/titular: Datos bancarios (ver Beneficiarios)",
            "• fecha_expedicion: Fecha de pago (obligatoria si estado=PAGADO)",
            "• numero_comprobante: Comprobante de tesorería",
            "• estado: ELABORADO (default) o PAGADO (modo histórico)",
            "• observaciones: Notas adicionales",
            "",
            "MEDIOS DE PAGO VÁLIDOS:",
            "─────────────────────────────────────────────────────────────────────",
            "• TRANSFERENCIA: Transferencia bancaria (requiere cuenta)",
            "• CHEQUE: Cheque girado",
            "• CONSIGNACION: Consignación bancaria (requiere cuenta)",
            "• EFECTIVO: Pago en efectivo",
            "• NOTA_CREDITO: Nota crédito (compensación)",
            "",
            "MODO HISTÓRICO:",
            "─────────────────────────────────────────────────────────────────────",
            "Active 'modo_historico' al importar para crear PPs directamente",
            "en estado PAGADO. Requiere fecha_expedicion.",
            "Si el total pagado iguala el valor de la OP, esta se marca como PAGADA.",
            "",
            "FLUJO: OP Causada → Crear PP (ELABORADO) → Confirmar Pago → PAGADO",
            "",
            f"Generado: {timezone.now().strftime('%Y-%m-%d %H:%M')}",
        ]
        
        for row, text in enumerate(instrucciones, 1):
            cell = ws_inst.cell(row=row, column=1, value=text)
            if text.startswith("═") or text.startswith("PLANTILLA") or text.startswith("HOJAS") or text.startswith("CAMPOS") or text.startswith("MEDIOS") or text.startswith("MODO") or text.startswith("FLUJO"):
                cell.font = Font(bold=True)
        ws_inst.column_dimensions['A'].width = 75
        
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        response = HttpResponse(
            output.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename=plantilla_pagos_{vigencia_fiscal}.xlsx'
        return response

