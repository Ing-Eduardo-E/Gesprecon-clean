'''
ViewSets SuperAdmin para Catálogos Contables y Maestros Presupuestales
'''
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.paginator import Paginator
from django.http import HttpResponse
import logging

logger = logging.getLogger(__name__)

class CatalogoContableViewSet(viewsets.ViewSet):
    """
    ViewSet para gestión SuperAdmin de Catálogos Contables

    IMPORTANTE: Solo accesible para usuarios SUPERADMIN

    Endpoints:
    - GET /catalogos-contables/?tipo_entidad=PUBLICA&page=1&search=... - Listar cuentas
    - GET /catalogos-contables/{id}/ - Obtener detalle de cuenta
    - POST /catalogos-contables/ - Crear cuenta individual
    - PUT /catalogos-contables/{id}/ - Actualizar cuenta
    - DELETE /catalogos-contables/{id}/ - Eliminar cuenta individual
    - POST /catalogos-contables/importar/ - Importar CSV masivo (PUBLICA o EICE)
    - DELETE /catalogos-contables/eliminar-catalogo/ - Eliminar catálogo completo
    - GET /catalogos-contables/estadisticas/?tipo_entidad=PUBLICA - Estadísticas
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def _verificar_permiso_superadmin(self, request):
        """Verificar que el usuario sea SuperAdmin"""
        if not request.user.is_staff:
            return Response(
                {'error': 'Solo usuarios SuperAdmin pueden acceder a esta funcionalidad'},
                status=status.HTTP_403_FORBIDDEN
            )
        return None

    def list(self, request):
        """
        GET /superadmin/catalogos-contables/?tipo_entidad=PUBLICA&page=1&page_size=50&search=...&clase=1
        Listar cuentas contables con paginación y filtros
        """
        from apps.presupuestal.presentation.serializers.catalogo_contable_maestro_serializer import (
            CatalogoContableSerializer
        )
        from apps.presupuestal.infrastructure.models import CatalogoContable

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        tipo_entidad = request.query_params.get('tipo_entidad')
        if not tipo_entidad:
            return Response(
                {'error': 'El parámetro tipo_entidad es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Obtener cuentas filtradas
        queryset = CatalogoContable.objects.filter(tipo_entidad=tipo_entidad).order_by('codigo')

        # Filtro por búsqueda
        search = request.query_params.get('search', '').strip()
        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(codigo__icontains=search) | Q(denominacion__icontains=search)
            )

        # Filtro por clase contable
        clase = request.query_params.get('clase')
        if clase:
            queryset = queryset.filter(clase_contable=clase)

        # Filtro por naturaleza
        naturaleza = request.query_params.get('naturaleza')
        if naturaleza:
            queryset = queryset.filter(naturaleza=naturaleza)

        # Paginación
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 50))

        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)

        serializer = CatalogoContableSerializer(page_obj.object_list, many=True)

        return Response({
            'results': serializer.data,
            'total': paginator.count,
            'page': page,
            'page_size': page_size,
            'total_pages': paginator.num_pages,
        })

    def retrieve(self, request, pk=None):
        """
        GET /superadmin/catalogos-contables/{id}/
        Obtener detalle de una cuenta contable
        """
        from apps.presupuestal.presentation.serializers.catalogo_contable_maestro_serializer import (
            CatalogoContableSerializer
        )
        from apps.presupuestal.infrastructure.models import CatalogoContable

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        try:
            cuenta = CatalogoContable.objects.get(pk=pk)
            serializer = CatalogoContableSerializer(cuenta)
            return Response(serializer.data)
        except CatalogoContable.DoesNotExist:
            return Response(
                {'error': 'Cuenta contable no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )

    def create(self, request):
        """
        POST /superadmin/catalogos-contables/
        Crear una cuenta contable individual
        """
        from apps.presupuestal.application.use_cases.catalogos_contables.crear_cuenta_contable_use_case import (
            CrearCuentaContableUseCase
        )
        from apps.presupuestal.presentation.serializers.catalogo_contable_maestro_serializer import (
            CrearCuentaContableSerializer,
            CatalogoContableSerializer
        )

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        serializer = CrearCuentaContableSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            use_case = CrearCuentaContableUseCase()
            cuenta = use_case.execute(serializer.validated_data)

            result_serializer = CatalogoContableSerializer(cuenta)
            return Response(result_serializer.data, status=status.HTTP_201_CREATED)

        except DjangoValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error creando cuenta contable: {e}")
            return Response(
                {'error': f'Error al crear cuenta: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def update(self, request, pk=None):
        """
        PUT /superadmin/catalogos-contables/{id}/
        Actualizar una cuenta contable
        """
        from apps.presupuestal.application.use_cases.catalogos_contables.actualizar_cuenta_contable_use_case import (
            ActualizarCuentaContableUseCase
        )
        from apps.presupuestal.presentation.serializers.catalogo_contable_maestro_serializer import (
            ActualizarCuentaContableSerializer,
            CatalogoContableSerializer
        )
        from apps.presupuestal.infrastructure.models import CatalogoContable

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        try:
            cuenta = CatalogoContable.objects.get(pk=pk)
        except CatalogoContable.DoesNotExist:
            return Response(
                {'error': 'Cuenta contable no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ActualizarCuentaContableSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            use_case = ActualizarCuentaContableUseCase()
            cuenta_actualizada = use_case.execute(pk, serializer.validated_data)

            result_serializer = CatalogoContableSerializer(cuenta_actualizada)
            return Response(result_serializer.data)

        except DjangoValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error actualizando cuenta contable: {e}")
            return Response(
                {'error': f'Error al actualizar cuenta: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def destroy(self, request, pk=None):
        """
        DELETE /superadmin/catalogos-contables/{id}/
        Eliminar una cuenta contable individual
        """
        from apps.presupuestal.application.use_cases.catalogos_contables.eliminar_cuenta_contable_use_case import (
            EliminarCuentaContableUseCase
        )
        from apps.presupuestal.infrastructure.models import CatalogoContable

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        try:
            cuenta = CatalogoContable.objects.get(pk=pk)
        except CatalogoContable.DoesNotExist:
            return Response(
                {'error': 'Cuenta contable no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            use_case = EliminarCuentaContableUseCase()
            use_case.execute(pk)

            return Response(
                {'mensaje': f'Cuenta {cuenta.codigo} eliminada correctamente'},
                status=status.HTTP_200_OK
            )

        except DjangoValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error eliminando cuenta contable: {e}")
            return Response(
                {'error': f'Error al eliminar cuenta: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['post'])
    def importar(self, request):
        """
        POST /superadmin/catalogos-contables/importar/
        Importar catálogo contable desde archivo CSV

        Body (multipart/form-data):
        - tipo_entidad: PUBLICA | EICE
        - modo: AGREGAR_NUEVOS | AGREGAR
        - archivo_csv: File (columnas: CÓDIGO, DENOMINACIÓN)
        - validar_solo: bool (opcional)
        """
        from apps.presupuestal.presentation.serializers.catalogo_contable_maestro_serializer import (
            ImportarCatalogosContablesSerializer,
            ResultadoImportacionContableSerializer
        )
        from apps.presupuestal.application.use_cases.catalogos_contables.importar_catalogos_contables_use_case import (
            ImportarCatalogosContablesUseCase
        )

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        serializer = ImportarCatalogosContablesSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            use_case = ImportarCatalogosContablesUseCase()
            resultado = use_case.execute(
                tipo_entidad=serializer.validated_data['tipo_entidad'],
                archivo_csv=serializer.validated_data['archivo_csv'],
                modo=serializer.validated_data['modo'],
                validar_solo=serializer.validated_data['validar_solo']
            )

            result_serializer = ResultadoImportacionContableSerializer(resultado)
            return Response(result_serializer.data, status=status.HTTP_200_OK)

        except DjangoValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error en importación catálogo contable: {e}")
            return Response(
                {'error': f'Error en importación: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['delete'], url_path='eliminar-catalogo')
    def eliminar_catalogo(self, request):
        """
        DELETE /superadmin/catalogos-contables/eliminar-catalogo/
        Eliminar catálogo contable completo (ADVERTENCIA: NO reversible)

        Body:
        - tipo_entidad: PUBLICA | EICE
        - confirmar: true
        """
        from apps.presupuestal.presentation.serializers.catalogo_contable_maestro_serializer import (
            EliminarCatalogoContableSerializer
        )
        from apps.presupuestal.application.use_cases.catalogos_contables.eliminar_catalogo_contable_completo_use_case import (
            EliminarCatalogoContableCompletoUseCase
        )

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        serializer = EliminarCatalogoContableSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            use_case = EliminarCatalogoContableCompletoUseCase()
            resultado = use_case.execute(serializer.validated_data['tipo_entidad'])

            return Response(resultado, status=status.HTTP_200_OK)

        except DjangoValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error eliminando catálogo contable: {e}")
            return Response(
                {'error': f'Error al eliminar catálogo: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """
        GET /superadmin/catalogos-contables/estadisticas/?tipo_entidad=PUBLICA
        Obtener estadísticas de un catálogo contable
        """
        from apps.presupuestal.presentation.serializers.catalogo_contable_maestro_serializer import (
            EstadisticasCatalogoContableSerializer
        )
        from apps.presupuestal.application.use_cases.catalogos_contables.obtener_estadisticas_contable_use_case import (
            ObtenerEstadisticasCatalogoContableUseCase
        )

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        tipo_entidad = request.query_params.get('tipo_entidad')
        if not tipo_entidad:
            return Response(
                {'error': 'El parámetro tipo_entidad es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            use_case = ObtenerEstadisticasCatalogoContableUseCase()
            estadisticas = use_case.execute(tipo_entidad)

            serializer = EstadisticasCatalogoContableSerializer(estadisticas)
            return Response(serializer.data)

        except DjangoValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas contables: {e}")
            return Response(
                {'error': f'Error al obtener estadísticas: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'], url_path='exportar')
    def exportar(self, request):
        """
        GET /superadmin/catalogos-contables/exportar/?tipo_entidad=PUBLICA
        Exportar catálogo contable a Excel
        """
        from apps.presupuestal.application.use_cases.catalogos_contables.exportar_catalogo_contable_use_case import (
            ExportarCatalogoContableUseCase
        )

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        tipo_entidad = request.query_params.get('tipo_entidad')
        if not tipo_entidad:
            return Response(
                {'error': 'El parámetro tipo_entidad es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            use_case = ExportarCatalogoContableUseCase()
            buffer, filename = use_case.execute(tipo_entidad)

            # Crear respuesta con archivo Excel
            response = HttpResponse(
                buffer.getvalue(),
                content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            
            return response

        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error exportando catálogo contable: {e}")
            return Response(
                {'error': f'Error al exportar catálogo: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CatalogoMaestroViewSet(viewsets.ViewSet):
    """
    ViewSet para gestión SuperAdmin de Catálogos Maestros Presupuestales (CCPET/EICE)

    IMPORTANTE: Solo accesible para usuarios SUPERADMIN

    Endpoints:
    - GET /catalogos-maestros/?tipo_catalogo=CCPET_INGRESOS_TERRITORIALES&page=1 - Listar rubros
    - GET /catalogos-maestros/{id}/ - Obtener detalle de rubro
    - POST /catalogos-maestros/ - Crear rubro individual
    - PUT /catalogos-maestros/{id}/ - Actualizar rubro
    - DELETE /catalogos-maestros/{id}/ - Eliminar rubro individual
    - GET /catalogos-maestros/estadisticas/?tipo_catalogo=... - Estadísticas
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    # Mapeo de tipos de catálogo a modelos
    MODELO_MAP = {
        'CCPET_INGRESOS_TERRITORIALES': 'CatalogoCCPETIngresos',
        'CCPET_GASTOS_TERRITORIALES': 'CatalogoCCPETGastos',
        'CCPET_INGRESOS_EICE': 'CatalogoEICEIngresos',
        'CCPET_GASTOS_EICE': 'CatalogoEICEGastos',
    }

    def _verificar_permiso_superadmin(self, request):
        """Verificar que el usuario sea SuperAdmin"""
        if not request.user.is_staff:
            return Response(
                {'error': 'Solo usuarios SuperAdmin pueden acceder a esta funcionalidad'},
                status=status.HTTP_403_FORBIDDEN
            )
        return None

    def _get_modelo_clase(self, tipo_catalogo):
        """Obtener la clase del modelo según el tipo de catálogo"""
        from apps.presupuestal.infrastructure.models.catalogos_presupuestales import (
            CatalogoCCPETIngresos,
            CatalogoCCPETGastos,
            CatalogoEICEIngresos,
            CatalogoEICEGastos,
        )

        modelos = {
            'CCPET_INGRESOS_TERRITORIALES': CatalogoCCPETIngresos,
            'CCPET_GASTOS_TERRITORIALES': CatalogoCCPETGastos,
            'CCPET_INGRESOS_EICE': CatalogoEICEIngresos,
            'CCPET_GASTOS_EICE': CatalogoEICEGastos,
        }

        if tipo_catalogo not in modelos:
            raise ValueError(f'Tipo de catálogo inválido: {tipo_catalogo}')

        return modelos[tipo_catalogo]

    def list(self, request):
        """
        GET /superadmin/catalogos-maestros/?tipo_catalogo=CCPET_INGRESOS_TERRITORIALES&page=1&page_size=50&search=...
        Listar rubros presupuestales con paginación y filtros
        """
        from apps.presupuestal.presentation.serializers.catalogo_maestro_serializer import (
            CatalogoMaestroSerializer
        )

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        tipo_catalogo = request.query_params.get('tipo_catalogo')
        if not tipo_catalogo:
            return Response(
                {'error': 'El parámetro tipo_catalogo es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            modelo = self._get_modelo_clase(tipo_catalogo)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        # Obtener rubros filtrados
        queryset = modelo.objects.all().order_by('codigo_completo')

        # Filtro por búsqueda
        search = request.query_params.get('search', '').strip()
        if search:
            from django.db.models import Q
            queryset = queryset.filter(
                Q(codigo_completo__icontains=search) | Q(nombre_cuenta__icontains=search)
            )

        # Filtro por nivel
        nivel = request.query_params.get('nivel')
        if nivel:
            queryset = queryset.filter(nivel=nivel)

        # Filtro por tipo (A=Auxiliar, C=Cuenta Final)
        tipo = request.query_params.get('tipo')
        if tipo:
            queryset = queryset.filter(tipo=tipo)

        # Paginación
        page = int(request.query_params.get('page', 1))
        page_size = int(request.query_params.get('page_size', 50))

        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(page)

        serializer = CatalogoMaestroSerializer(page_obj.object_list, many=True)

        return Response({
            'results': serializer.data,
            'count': paginator.count,
            'num_pages': paginator.num_pages,
            'current_page': page,
        })

    def retrieve(self, request, pk=None):
        """
        GET /superadmin/catalogos-maestros/{id}/?tipo_catalogo=CCPET_INGRESOS_TERRITORIALES
        Obtener detalle de un rubro presupuestal
        """
        from apps.presupuestal.presentation.serializers.catalogo_maestro_serializer import (
            CatalogoMaestroSerializer
        )

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        tipo_catalogo = request.query_params.get('tipo_catalogo')
        if not tipo_catalogo:
            return Response(
                {'error': 'El parámetro tipo_catalogo es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            modelo = self._get_modelo_clase(tipo_catalogo)
            rubro = modelo.objects.get(pk=pk)
            serializer = CatalogoMaestroSerializer(rubro)
            return Response(serializer.data)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except modelo.DoesNotExist:
            return Response(
                {'error': 'Rubro presupuestal no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    def create(self, request):
        """
        POST /superadmin/catalogos-maestros/
        Crear un rubro presupuestal individual
        """
        from apps.presupuestal.application.use_cases.catalogos_maestros.crear_rubro_maestro_use_case import (
            CrearRubroMaestroUseCase
        )
        from apps.presupuestal.presentation.serializers.catalogo_maestro_serializer import (
            CrearRubroMaestroSerializer,
            CatalogoMaestroSerializer
        )

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        serializer = CrearRubroMaestroSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            use_case = CrearRubroMaestroUseCase()
            rubro = use_case.execute(serializer.validated_data)

            result_serializer = CatalogoMaestroSerializer(rubro)
            return Response(result_serializer.data, status=status.HTTP_201_CREATED)

        except DjangoValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error creando rubro maestro: {e}")
            return Response(
                {'error': f'Error al crear rubro: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def update(self, request, pk=None):
        """
        PUT /superadmin/catalogos-maestros/{id}/?tipo_catalogo=CCPET_INGRESOS_TERRITORIALES
        Actualizar un rubro presupuestal
        """
        from apps.presupuestal.application.use_cases.catalogos_maestros.actualizar_rubro_maestro_use_case import (
            ActualizarRubroMaestroUseCase
        )
        from apps.presupuestal.presentation.serializers.catalogo_maestro_serializer import (
            ActualizarRubroMaestroSerializer,
            CatalogoMaestroSerializer
        )

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        tipo_catalogo = request.query_params.get('tipo_catalogo')
        if not tipo_catalogo:
            return Response(
                {'error': 'El parámetro tipo_catalogo es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            modelo = self._get_modelo_clase(tipo_catalogo)
            rubro = modelo.objects.get(pk=pk)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except modelo.DoesNotExist:
            return Response(
                {'error': 'Rubro presupuestal no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ActualizarRubroMaestroSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            use_case = ActualizarRubroMaestroUseCase()
            rubro_actualizado = use_case.execute(tipo_catalogo, pk, serializer.validated_data)

            result_serializer = CatalogoMaestroSerializer(rubro_actualizado)
            return Response(result_serializer.data)

        except DjangoValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error actualizando rubro maestro: {e}")
            return Response(
                {'error': f'Error al actualizar rubro: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def destroy(self, request, pk=None):
        """
        DELETE /superadmin/catalogos-maestros/{id}/?tipo_catalogo=CCPET_INGRESOS_TERRITORIALES
        Eliminar un rubro presupuestal individual
        """
        from apps.presupuestal.application.use_cases.catalogos_maestros.eliminar_rubro_maestro_use_case import (
            EliminarRubroMaestroUseCase
        )

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        tipo_catalogo = request.query_params.get('tipo_catalogo')
        if not tipo_catalogo:
            return Response(
                {'error': 'El parámetro tipo_catalogo es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            modelo = self._get_modelo_clase(tipo_catalogo)
            rubro = modelo.objects.get(pk=pk)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except modelo.DoesNotExist:
            return Response(
                {'error': 'Rubro presupuestal no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            use_case = EliminarRubroMaestroUseCase()
            use_case.execute(tipo_catalogo, pk)

            return Response(
                {'mensaje': f'Rubro {rubro.codigo_completo} eliminado correctamente'},
                status=status.HTTP_200_OK
            )

        except DjangoValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error eliminando rubro maestro: {e}")
            return Response(
                {'error': f'Error al eliminar rubro: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """
        GET /superadmin/catalogos-maestros/estadisticas/?tipo_catalogo=CCPET_INGRESOS_TERRITORIALES
        Obtener estadísticas de un catálogo maestro
        """
        from apps.presupuestal.presentation.serializers.catalogo_maestro_serializer import (
            EstadisticasCatalogoMaestroSerializer
        )
        from apps.presupuestal.application.use_cases.catalogos_maestros.obtener_estadisticas_catalogo_use_case import (
            ObtenerEstadisticasCatalogoUseCase
        )

        error_permiso = self._verificar_permiso_superadmin(request)
        if error_permiso:
            return error_permiso

        tipo_catalogo = request.query_params.get('tipo_catalogo')
        if not tipo_catalogo:
            return Response(
                {'error': 'El parámetro tipo_catalogo es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            use_case = ObtenerEstadisticasCatalogoUseCase()
            estadisticas = use_case.execute(tipo_catalogo)

            serializer = EstadisticasCatalogoMaestroSerializer(estadisticas)
            return Response(serializer.data)

        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas maestras: {e}")
            return Response(
                {'error': f'Error al obtener estadísticas: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

