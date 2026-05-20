"""
ViewSet para gestión de Aprobaciones Presupuestales
Maneja el workflow de aprobación/desaprobación de presupuestos
"""
import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Sum, Count
from apps.comun.utils.money import m2
from django.utils import timezone
from django.core.exceptions import ValidationError as DjangoValidationError

logger = logging.getLogger(__name__)

from apps.comun.models.empresa import Empresa
from ....infrastructure.models.aprobacion_presupuestal import AprobacionPresupuestalInicial
from ....infrastructure.models.rubro import RubroPresupuestal
from ....infrastructure.repositories.rubro_repository import RubroPresupuestalRepository
from ....application.use_cases.rubros.aprobar_presupuesto_use_case import AprobarPresupuestoUseCase
from ....application.use_cases.rubros.desaprobar_presupuesto_use_case import DesaprobarPresupuestoUseCase
from ....domain.value_objects.tipos_presupuestales import TipoPresupuesto, EstadoAprobacion, TipoCuenta
from apps.presupuestal.presentation.serializers.aprobacion_presupuestal_serializer import (
    AprobacionPresupuestalSerializer,
    AprobarPresupuestoSerializer
)


class AprobacionPresupuestalViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para consultar y gestionar aprobaciones presupuestales
    
    Endpoints:
    - GET /aprobaciones-presupuestales/ - Lista de aprobaciones
    - GET /aprobaciones-presupuestales/{id}/ - Detalle de aprobación
    - POST /aprobaciones-presupuestales/aprobar/ - Aprobar presupuesto
    - POST /aprobaciones-presupuestales/desaprobar/ - Desaprobar presupuesto
    - GET /aprobaciones-presupuestales/estado/ - Estado de aprobación por vigencia
    - GET /aprobaciones-presupuestales/estadisticas/ - Estadísticas de aprobaciones
    - GET /aprobaciones-presupuestales/permisos/ - Permisos del usuario
    """
    queryset = AprobacionPresupuestalInicial.objects.all()
    serializer_class = AprobacionPresupuestalSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filtrar por empresa del usuario autenticado"""
        queryset = super().get_queryset()
        
        # Filtrar por empresa del usuario
        if hasattr(self.request.user, 'empresa'):
            queryset = queryset.filter(empresa=self.request.user.empresa)
        
        # Filtros adicionales
        vigencia = self.request.query_params.get('vigencia_fiscal')
        tipo_presupuesto = self.request.query_params.get('tipo_presupuesto')
        estado = self.request.query_params.get('estado')
        
        if vigencia:
            queryset = queryset.filter(vigencia_fiscal=vigencia)
        if tipo_presupuesto:
            queryset = queryset.filter(tipo_presupuesto=tipo_presupuesto)
        if estado:
            queryset = queryset.filter(estado=estado)
        
        return queryset.order_by('-vigencia_fiscal', '-created_at')

    @action(detail=False, methods=['post'])
    def aprobar(self, request):
        """Aprobar presupuesto de una empresa/vigencia/tipo"""
        serializer = AprobarPresupuestoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'success': False, 'error': 'Datos inválidos', 'errores': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Obtener empresa del usuario
        if not hasattr(request.user, 'empresa'):
            return Response(
                {'success': False, 'error': 'Usuario no tiene empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Obtener datos validados
            data = serializer.validated_data
            empresa_id = data['empresa_id']
            vigencia = data['vigencia']
            tipo_presupuesto = data['tipo_presupuesto']
            usuario = data.get('usuario') or request.user.email
            observaciones = data.get('observaciones')
            
            # Verificar que el usuario tenga acceso a la empresa
            if request.user.empresa.id != empresa_id:
                return Response(
                    {'success': False, 'error': 'No tiene permisos para esta empresa'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            # Ejecutar use case
            repository = RubroPresupuestalRepository()
            use_case = AprobarPresupuestoUseCase(repository)
            
            resultado = use_case.execute(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto=tipo_presupuesto,
                usuario=usuario,
                observaciones=observaciones
            )
            
            return Response({
                'success': True,
                'data': resultado,
                'mensaje': resultado.get('mensaje', 'Presupuesto aprobado exitosamente')
            }, status=status.HTTP_200_OK)
            
        except DjangoValidationError as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error al aprobar presupuesto: {str(e)}", exc_info=True)
            return Response(
                {'success': False, 'error': f'Error interno: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['post'])
    def desaprobar(self, request):
        """Desaprobar presupuesto para permitir modificaciones"""
        serializer = AprobarPresupuestoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'success': False, 'error': 'Datos inválidos', 'errores': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Obtener empresa del usuario
        if not hasattr(request.user, 'empresa'):
            return Response(
                {'success': False, 'error': 'Usuario no tiene empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Obtener datos validados
            data = serializer.validated_data
            empresa_id = data['empresa_id']
            vigencia = data['vigencia']
            tipo_presupuesto = data['tipo_presupuesto']
            observaciones = data.get('observaciones')
            
            # Verificar que el usuario tenga acceso a la empresa
            if request.user.empresa.id != empresa_id:
                return Response(
                    {'success': False, 'error': 'No tiene permisos para esta empresa'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            # Ejecutar use case
            repository = RubroPresupuestalRepository()
            use_case = DesaprobarPresupuestoUseCase(repository)
            
            resultado = use_case.execute(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto=tipo_presupuesto,
                observaciones=observaciones
            )
            
            return Response({
                'success': True,
                'data': resultado,
                'mensaje': resultado.get('mensaje', 'Presupuesto desaprobado exitosamente')
            }, status=status.HTTP_200_OK)
            
        except DjangoValidationError as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Error al desaprobar presupuesto: {str(e)}", exc_info=True)
            return Response(
                {'success': False, 'error': f'Error interno: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def estado(self, request):
        """Consultar estado de aprobación por vigencia"""
        vigencia = request.query_params.get('vigencia')
        
        if not vigencia:
            return Response(
                {'error': 'Parámetro vigencia es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Obtener empresa del usuario
        if not hasattr(request.user, 'empresa'):
            return Response(
                {'error': 'Usuario no tiene empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Buscar estado de INGRESOS
        try:
            aprobacion_ingreso = AprobacionPresupuestalInicial.objects.get(
                empresa=request.user.empresa,
                vigencia_fiscal=vigencia,
                tipo_presupuesto='INGRESO'
            )
            estado_ingreso = {
                'aprobado': aprobacion_ingreso.esta_aprobado,
                'fecha_aprobacion': aprobacion_ingreso.fecha_aprobacion,
                'aprobado_por': aprobacion_ingreso.aprobado_por,
                'observaciones': aprobacion_ingreso.observaciones,
                # Indica si existe registro (fue aprobado alguna vez)
                'fue_aprobado_alguna_vez': True,
            }
        except AprobacionPresupuestalInicial.DoesNotExist:
            estado_ingreso = {
                'aprobado': False,
                'fecha_aprobacion': None,
                'aprobado_por': None,
                'observaciones': None,
                'fue_aprobado_alguna_vez': False,
            }

        # Buscar estado de GASTOS
        try:
            aprobacion_gasto = AprobacionPresupuestalInicial.objects.get(
                empresa=request.user.empresa,
                vigencia_fiscal=vigencia,
                tipo_presupuesto='GASTO'
            )
            estado_gasto = {
                'aprobado': aprobacion_gasto.esta_aprobado,
                'fecha_aprobacion': aprobacion_gasto.fecha_aprobacion,
                'aprobado_por': aprobacion_gasto.aprobado_por,
                'observaciones': aprobacion_gasto.observaciones,
                # Indica si existe registro (fue aprobado alguna vez)
                'fue_aprobado_alguna_vez': True,
            }
        except AprobacionPresupuestalInicial.DoesNotExist:
            estado_gasto = {
                'aprobado': False,
                'fecha_aprobacion': None,
                'aprobado_por': None,
                'observaciones': None,
                'fue_aprobado_alguna_vez': False,
            }

        # Retornar estados de ambos tipos con claves en MAYÚSCULAS
        response_data = {
            'INGRESO': estado_ingreso,
            'GASTO': estado_gasto
        }

        return Response(response_data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """Obtener estadísticas de aprobaciones"""
        vigencia = request.query_params.get('vigencia')
        
        # Obtener empresa del usuario
        if not hasattr(request.user, 'empresa'):
            return Response(
                {'error': 'Usuario no tiene empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        filtros = {'empresa': request.user.empresa}
        if vigencia:
            filtros['vigencia_fiscal'] = vigencia
        
        aprobaciones = AprobacionPresupuestalInicial.objects.filter(**filtros)
        
        resultado = {
            'total': aprobaciones.count(),
            'aprobados': aprobaciones.filter(estado=EstadoAprobacion.APROBADO).count(),
            'borradores': aprobaciones.filter(estado=EstadoAprobacion.BORRADOR).count(),
            'por_tipo': {
                'ingresos': aprobaciones.filter(tipo_presupuesto=TipoPresupuesto.INGRESO).count(),
                'gastos': aprobaciones.filter(tipo_presupuesto=TipoPresupuesto.GASTO).count()
            }
        }
        
        return Response(resultado)

    @action(detail=False, methods=['get'])
    def permisos(self, request):
        """Verificar permisos del usuario para aprobar"""
        # Por ahora, todos los usuarios autenticados pueden aprobar
        # TODO: Implementar lógica de roles específicos
        return Response({
            'puede_aprobar': True,
            'puede_desaprobar': True,
            'limitaciones': []
        })

    @action(detail=False, methods=['get'], url_path='balance')
    def balance(self, request):
        """
        Consultar balance presupuestal (ingresos vs gastos)

        Query params:
        - vigencia: Año fiscal (opcional, usa vigencia actual si no se proporciona)

        Response:
        {
            "balanceado": true/false,
            "total_ingresos": 10000000.00,
            "total_gastos": 10000000.00,
            "diferencia": 0.00,
            "ingreso_aprobado": true,
            "gasto_aprobado": true,
            "puede_ejecutar": true,
            "mensaje": "Balance correcto. Presupuesto listo para ejecutar."
        }
        """
        try:
            vigencia = request.query_params.get('vigencia')

            # Obtener empresa del usuario
            if not hasattr(request.user, 'empresa'):
                return Response(
                    {'success': False, 'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_403_FORBIDDEN
                )

            empresa_id = request.user.empresa.id

            if not vigencia:
                from apps.comun.models import VigenciaFiscal
                try:
                    vigencia_obj = VigenciaFiscal.objects.filter(
                        empresa_id=empresa_id,
                        estado='ABIERTA'
                    ).first()
                    if vigencia_obj:
                        vigencia = vigencia_obj.anio
                    else:
                        return Response(
                            {'success': False, 'error': 'No hay vigencia fiscal activa configurada'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                except Exception as e:
                    return Response(
                        {'success': False, 'error': f'Error al obtener vigencia: {str(e)}'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            else:
                vigencia = int(vigencia)

            # Consultar balance usando el repositorio
            repository = RubroPresupuestalRepository()
            balance_data = repository.validar_balance_presupuestal(
                empresa_id=empresa_id,
                vigencia=vigencia
            )

            # Generar mensaje descriptivo
            if balance_data['puede_ejecutar']:
                mensaje = "✅ Balance correcto. Presupuesto listo para ejecutar."
            elif not balance_data['balanceado']:
                mensaje = (
                    f"⚠️ Balance incorrecto: "
                    f"Ingresos ${balance_data['total_ingresos']:,.2f} != "
                    f"Gastos ${balance_data['total_gastos']:,.2f}. "
                    f"Diferencia: ${balance_data['diferencia']:,.2f}"
                )
            elif not (balance_data['ingreso_aprobado'] and balance_data['gasto_aprobado']):
                pendientes = []
                if not balance_data['ingreso_aprobado']:
                    pendientes.append('Ingresos')
                if not balance_data['gasto_aprobado']:
                    pendientes.append('Gastos')
                mensaje = f"⏳ Pendiente aprobar: {', '.join(pendientes)}"
            else:
                mensaje = "Estado desconocido"

            return Response({
                'success': True,
                'data': {
                    'balanceado': balance_data['balanceado'],
                    'total_ingresos': m2(balance_data['total_ingresos']),
                    'total_gastos': m2(balance_data['total_gastos']),
                    'diferencia': m2(balance_data['diferencia']),
                    'ingreso_aprobado': balance_data['ingreso_aprobado'],
                    'gasto_aprobado': balance_data['gasto_aprobado'],
                    'puede_ejecutar': balance_data['puede_ejecutar'],
                    'vigencia': vigencia,
                    'mensaje': mensaje
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error al consultar balance: {str(e)}", exc_info=True)
            return Response(
                {'success': False, 'error': f'Error interno: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'], url_path='validar-campos-contables')
    def validar_campos_contables(self, request):
        """
        Validar que todos los rubros tipo C tengan los campos contables requeridos
        
        Query params:
        - vigencia: Año fiscal (opcional)
        - tipo_presupuesto: INGRESO o GASTO
        
        Response:
        {
            "valido": true/false,
            "total_rubros": 10,
            "rubros_validos": 8,
            "rubros_invalidos": 2,
            "rubros_con_errores": [
                {
                    "codigo": "1.1.01.001",
                    "nombre": "Impuesto Predial",
                    "campos_faltantes": ["contabilidad_1", "contraloria"]
                }
            ]
        }
        """
        try:
            vigencia = request.query_params.get('vigencia')
            tipo_presupuesto = request.query_params.get('tipo_presupuesto')
            
            if not tipo_presupuesto:
                return Response(
                    {'success': False, 'error': 'tipo_presupuesto es requerido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Obtener empresa del usuario
            if not hasattr(request.user, 'empresa'):
                return Response(
                    {'success': False, 'error': 'Usuario no tiene empresa asignada'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            empresa_id = request.user.empresa.id
            
            # Si no se proporciona vigencia, usar vigencia actual
            if not vigencia:
                from apps.comun.models import VigenciaFiscal
                try:
                    vigencia_obj = VigenciaFiscal.objects.filter(
                        empresa_id=empresa_id,
                        estado='ABIERTA'
                    ).first()
                    if vigencia_obj:
                        vigencia = vigencia_obj.anio
                    else:
                        return Response(
                            {'success': False, 'error': 'No hay vigencia fiscal activa configurada'},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                except Exception as e:
                    return Response(
                        {'success': False, 'error': f'Error al obtener vigencia: {str(e)}'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            else:
                vigencia = int(vigencia)
            
            # Obtener todos los rubros tipo C (cuentas finales)
            rubros = RubroPresupuestal.objects.filter(
                empresa_id=empresa_id,
                vigencia=vigencia,
                tipo_presupuesto=tipo_presupuesto,
                tipo=TipoCuenta.CUENTA_FINAL,
                activo=True
            ).order_by('codigo_completo')
            
            total_rubros = rubros.count()
            rubros_con_errores = []
            
            for rubro in rubros:
                campos_faltantes = []
                
                # Validar contabilidad_1
                if not rubro.contabilidad_1 or rubro.contabilidad_1.strip() == '':
                    campos_faltantes.append('contabilidad_1')
                
                # Validar contabilidad_2
                if not rubro.contabilidad_2 or rubro.contabilidad_2.strip() == '':
                    campos_faltantes.append('contabilidad_2')
                
                # Validar contraloria
                if not rubro.contraloria or rubro.contraloria.strip() == '':
                    campos_faltantes.append('contraloria')
                
                if campos_faltantes:
                    rubros_con_errores.append({
                        'id': rubro.id,
                        'codigo': rubro.codigo_completo,
                        'nombre': rubro.nombre_cuenta,
                        'campos_faltantes': campos_faltantes
                    })
            
            rubros_validos = total_rubros - len(rubros_con_errores)
            
            return Response({
                'success': True,
                'data': {
                    'valido': len(rubros_con_errores) == 0,
                    'total_rubros': total_rubros,
                    'rubros_validos': rubros_validos,
                    'rubros_invalidos': len(rubros_con_errores),
                    'rubros_con_errores': rubros_con_errores
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error al validar campos contables: {str(e)}", exc_info=True)
            return Response(
                {'success': False, 'error': f'Error interno: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
