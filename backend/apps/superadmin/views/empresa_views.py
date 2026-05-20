"""
Vistas para gestión de empresas por SuperAdmin
Sistema GESPRECON - Módulo SuperAdmin
"""
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.permissions import IsAuthenticated
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend

from apps.comun.models.empresa import Empresa
from apps.comun.api.serializers.empresa_serializers import EmpresaSerializer
from ..services.empresa_service import SuperAdminEmpresaService
from ..services.permissions import IsSuperAdminPermission


class SuperAdminEmpresaViewSet(ViewSet):
    """
    ViewSet para gestión completa de empresas por SuperAdmin
    
    Funcionalidades:
    - Listar todas las empresas con estadísticas
    - Crear nueva empresa
    - Actualizar empresa existente
    - Activar/Desactivar empresa con auditoría
    - Ver estadísticas generales del sistema
    - Gestionar vigencias y vencimientos
    """
    permission_classes = [IsAuthenticated, IsSuperAdminPermission]
    filter_backends = [DjangoFilterBackend, OrderingFilter, SearchFilter]
    filterset_fields = ['activa', 'tipo']
    ordering_fields = ['nombre', 'created_at', 'nit']
    search_fields = ['nombre', 'nit', 'email']
    ordering = ['-created_at']

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.empresa_service = SuperAdminEmpresaService()

    def list(self, request):
        """
        Listar todas las empresas del sistema con estadísticas
        GET /api/superadmin/empresas/

        Query params:
        - activa: filtrar por estado (true/false)
        - tipo: filtrar por tipo (PUBLICA/EICE)
        - departamento: filtrar por departamento
        - search: buscar en nombre, NIT, email
        - ordering: ordenar por campos permitidos
        """
        try:
            # Obtener parámetros de filtrado
            filters = {}
            if request.query_params.get('activa'):
                filters['activa'] = request.query_params.get('activa').lower() == 'true'
            if request.query_params.get('tipo'):
                filters['tipo'] = request.query_params.get('tipo')
            if request.query_params.get('departamento'):
                filters['departamento'] = request.query_params.get('departamento')

            search = request.query_params.get('search', '').strip()
            ordering = request.query_params.get('ordering', '-created_at')

            empresas_data = self.empresa_service.get_all_empresas_with_stats(
                filters=filters,
                search=search,
                ordering=ordering
            )

            return Response({
                "success": True,
                "message": "Empresas obtenidas exitosamente",
                "data": empresas_data,
                "total": len(empresas_data),
                "timestamp": timezone.now().isoformat()
            })

        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al obtener empresas: {str(e)}",
                "data": None,
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def create(self, request):
        """
        Crear nueva empresa
        POST /api/superadmin/empresas/
        
        Body:
        - nombre: Nombre de la empresa
        - nit: NIT sin puntos ni guiones
        - tipo: PUBLICA o EICE
        - email: Email corporativo
        - telefono: Teléfono opcional
        - direccion: Dirección opcional
        """
        try:
            # DEBUG: Ver qué llega en request.data
            print(f"📥 request.data type: {type(request.data)}")
            print(f"📥 request.data keys: {request.data.keys() if hasattr(request.data, 'keys') else 'NO KEYS'}")
            print(f"📥 request.data: {request.data}")
            if 'nit' in request.data:
                print(f"📥 NIT en request.data: '{request.data['nit']}' (tipo: {type(request.data.get('nit'))})")
            else:
                print("⚠️  NIT NO ESTÁ EN request.data")
            
            empresa_data = self.empresa_service.create_empresa(
                request.data,
                created_by=request.user
            )
            
            return Response({
                "success": True,
                "message": f"Empresa \"{empresa_data['nombre']}\" creada exitosamente",
                "data": empresa_data,
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al crear empresa: {str(e)}",
                "errors": getattr(e, 'detail', None),
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_400_BAD_REQUEST)

    def retrieve(self, request, pk=None):
        """
        Obtener detalles completos de una empresa
        GET /api/superadmin/empresas/{id}/
        """
        try:
            empresa_data = self.empresa_service.get_empresa_details(pk)
            
            return Response({
                "success": True,
                "message": "Empresa obtenida exitosamente",
                "data": empresa_data,
                "timestamp": timezone.now().isoformat()
            })
            
        except Empresa.DoesNotExist:
            return Response({
                "success": False,
                "message": "Empresa no encontrada",
                "data": None,
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al obtener empresa: {str(e)}",
                "data": None,
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def update(self, request, pk=None):
        """
        Actualizar empresa existente
        PUT /api/superadmin/empresas/{id}/
        """
        try:
            empresa_data = self.empresa_service.update_empresa(
                pk,
                request.data,
                updated_by=request.user,
                partial=False
            )
            
            return Response({
                "success": True,
                "message": f"Empresa \"{empresa_data['nombre']}\" actualizada exitosamente",
                "data": empresa_data,
                "timestamp": timezone.now().isoformat()
            })
            
        except Empresa.DoesNotExist:
            return Response({
                "success": False,
                "message": "Empresa no encontrada",
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al actualizar empresa: {str(e)}",
                "errors": getattr(e, 'detail', None),
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        """
        Actualización parcial de empresa existente
        PATCH /api/superadmin/empresas/{id}/
        """
        try:
            empresa_data = self.empresa_service.update_empresa(
                pk,
                request.data,
                updated_by=request.user,
                partial=True
            )
            
            return Response({
                "success": True,
                "message": f"Empresa \"{empresa_data['nombre']}\" actualizada exitosamente",
                "data": empresa_data,
                "timestamp": timezone.now().isoformat()
            })
            
        except Empresa.DoesNotExist:
            return Response({
                "success": False,
                "message": "Empresa no encontrada",
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al actualizar empresa: {str(e)}",
                "errors": getattr(e, 'detail', None),
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["post"])
    def activar(self, request, pk=None):
        """
        Activar empresa y extender vigencia por 1 año
        POST /api/superadmin/empresas/{id}/activar/
        
        Body:
        - motivo: Motivo de la activación (opcional)
        - vigencia_dias: Días de vigencia (default: 365)
        """
        try:
            result = self.empresa_service.activate_empresa(
                pk,
                motivo=request.data.get('motivo', 'Activación por SuperAdmin'),
                vigencia_dias=request.data.get('vigencia_dias', 365),
                activated_by=request.user
            )
            
            return Response({
                "success": True,
                "message": f"Empresa \"{result['nombre']}\" activada exitosamente",
                "data": result,
                "timestamp": timezone.now().isoformat()
            })
            
        except Empresa.DoesNotExist:
            return Response({
                "success": False,
                "message": "Empresa no encontrada",
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al activar empresa: {str(e)}",
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["post"])
    def desactivar(self, request, pk=None):
        """
        Desactivar empresa con auditoría
        POST /api/superadmin/empresas/{id}/desactivar/
        
        Body:
        - motivo: Motivo obligatorio de desactivación
        """
        try:
            motivo = request.data.get("motivo")
            if not motivo:
                return Response({
                    "success": False,
                    "message": "El motivo de desactivación es obligatorio",
                    "timestamp": timezone.now().isoformat()
                }, status=status.HTTP_400_BAD_REQUEST)
            
            result = self.empresa_service.deactivate_empresa(
                pk,
                motivo=motivo,
                deactivated_by=request.user
            )
            
            return Response({
                "success": True,
                "message": f"Empresa \"{result['nombre']}\" desactivada exitosamente",
                "data": result,
                "timestamp": timezone.now().isoformat()
            })
            
        except Empresa.DoesNotExist:
            return Response({
                "success": False,
                "message": "Empresa no encontrada",
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al desactivar empresa: {str(e)}",
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["patch"], url_path='toggle-estado')
    def toggle_estado(self, request, pk=None):
        """
        Activar/Desactivar empresa automáticamente según su estado actual
        PATCH /api/superadmin/empresas/{id}/toggle-estado/

        Body:
        - razon: str (opcional) - Motivo del cambio de estado
        """
        try:
            # Obtener empresa para verificar estado actual
            empresa = Empresa.objects.get(pk=pk)
            razon = request.data.get('razon', '')

            if empresa.activa:
                # Si está activa -> desactivar
                if not razon:
                    razon = "Desactivación manual por SuperAdmin"
                result = self.empresa_service.deactivate_empresa(
                    pk,
                    motivo=razon,
                    deactivated_by=request.user
                )
                mensaje = f"Empresa \"{result['nombre']}\" desactivada exitosamente"
            else:
                # Si está inactiva -> activar
                if not razon:
                    razon = "Activación manual por SuperAdmin"
                result = self.empresa_service.activate_empresa(
                    pk,
                    motivo=razon,
                    vigencia_dias=365,
                    activated_by=request.user
                )
                mensaje = f"Empresa \"{result['nombre']}\" activada exitosamente"

            return Response({
                "success": True,
                "message": mensaje,
                "data": result,
                "timestamp": timezone.now().isoformat()
            })

        except Empresa.DoesNotExist:
            return Response({
                "success": False,
                "message": "Empresa no encontrada",
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al cambiar estado de empresa: {str(e)}",
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=["get"])
    def estadisticas(self, request):
        """
        Estadísticas generales del sistema
        GET /api/superadmin/empresas/estadisticas/
        """
        try:
            estadisticas = self.empresa_service.get_system_statistics()
            
            return Response({
                "success": True,
                "message": "Estadísticas obtenidas exitosamente",
                "data": estadisticas,
                "timestamp": timezone.now().isoformat()
            })
            
        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al obtener estadísticas: {str(e)}",
                "data": None,
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=["get"])
    def vencimientos(self, request):
        """
        Empresas próximas a vencer o vencidas
        GET /api/superadmin/empresas/vencimientos/

        Query params:
        - dias: días de anticipación para alertas (default: 30)
        """
        try:
            dias_anticipacion = int(request.query_params.get('dias', 30))
            vencimientos = self.empresa_service.get_vencimientos(dias_anticipacion)

            return Response({
                "success": True,
                "message": "Información de vencimientos obtenida exitosamente",
                "data": vencimientos,
                "timestamp": timezone.now().isoformat()
            })

        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al obtener vencimientos: {str(e)}",
                "data": None,
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=["patch"], url_path='gestionar-licencia')
    def gestionar_licencia(self, request, pk=None):
        """
        Gestionar licencia de empresa (período de prueba o estándar)
        PATCH /api/superadmin/empresas/{id}/gestionar-licencia/

        Body:
        - dias_licencia: int (requerido) - Días de licencia (7, 30, 90, 180, 365, personalizado)
        - fecha_inicio: str ISO (opcional) - Fecha de inicio, default: ahora
        - motivo: str (opcional) - Motivo de la gestión
        """
        try:
            # Validar dias_licencia requerido
            dias_licencia = request.data.get('dias_licencia')
            if not dias_licencia:
                return Response({
                    "success": False,
                    "message": "El campo dias_licencia es obligatorio",
                    "timestamp": timezone.now().isoformat()
                }, status=status.HTTP_400_BAD_REQUEST)

            try:
                dias_licencia = int(dias_licencia)
            except (ValueError, TypeError):
                return Response({
                    "success": False,
                    "message": "dias_licencia debe ser un número entero",
                    "timestamp": timezone.now().isoformat()
                }, status=status.HTTP_400_BAD_REQUEST)

            # Parsear fecha_inicio si existe
            fecha_inicio = None
            if request.data.get('fecha_inicio'):
                try:
                    from dateutil import parser
                    fecha_inicio = parser.isoparse(request.data.get('fecha_inicio'))
                except Exception:
                    return Response({
                        "success": False,
                        "message": "fecha_inicio debe estar en formato ISO 8601",
                        "timestamp": timezone.now().isoformat()
                    }, status=status.HTTP_400_BAD_REQUEST)

            motivo = request.data.get('motivo', None)

            # Gestionar licencia
            result = self.empresa_service.gestionar_licencia(
                pk,
                dias_licencia,
                fecha_inicio,
                motivo,
                gestionado_por=request.user
            )

            return Response({
                "success": True,
                "message": f"Licencia de '{result['nombre']}' actualizada exitosamente",
                "data": result,
                "timestamp": timezone.now().isoformat()
            })

        except Empresa.DoesNotExist:
            return Response({
                "success": False,
                "message": "Empresa no encontrada",
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                "success": False,
                "message": f"Error al gestionar licencia: {str(e)}",
                "timestamp": timezone.now().isoformat()
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)