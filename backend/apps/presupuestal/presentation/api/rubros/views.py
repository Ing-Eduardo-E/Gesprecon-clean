"""
ViewSet para API de Rubros Presupuestales
Capa de presentación - Endpoints HTTP RESTful
"""
import logging
from typing import Any, Dict, Type
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.serializers import Serializer
from apps.comun.permissions import HasPermiso
from django.core.exceptions import ValidationError as DjangoValidationError
from apps.comun.utils.money import m2
from rest_framework.exceptions import ValidationError

from ....infrastructure.models.rubro import RubroPresupuestal
from ....infrastructure.repositories.rubro_repository import RubroPresupuestalRepository
from ....application.use_cases.rubros import (
    CrearRubroUseCase,
    ListarRubrosUseCase,
    ActualizarRubroUseCase,
    EliminarRubroUseCase,
    AprobarPresupuestoUseCase,
    ImportarRubrosCSVUseCase,
)
from ...serializers.rubro_serializer import (
    RubroPresupuestalSerializer,
    RubroPresupuestalListSerializer,
    RubroPresupuestalCreateSerializer,
    ResumenPresupuestalSerializer,
    ImportarCSVSerializer,
    CuentaFinalSelectorSerializer,
)


class RubroPresupuestalViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de Rubros Presupuestales

    Endpoints:
    - GET /rubros/ - Listar rubros
    - POST /rubros/ - Crear rubro
    - GET /rubros/{id}/ - Obtener rubro específico
    - PUT /rubros/{id}/ - Actualizar rubro completo
    - PATCH /rubros/{id}/ - Actualizar rubro parcial
    - DELETE /rubros/{id}/ - Eliminar rubro
    - GET /rubros/cuentas_finales/ - Listar solo cuentas finales
    - GET /rubros/resumen/ - Obtener resumen presupuestal
    - POST /rubros/aprobar_presupuesto/ - Aprobar presupuesto
    """

    queryset = RubroPresupuestal.objects.all()
    permission_classes = [IsAuthenticated]
    pagination_class = None  # Deshabilitarpaginación - devolver todos los rubros

    def get_permissions(self):
        if self.action in ['list', 'retrieve', 'cuentas_finales', 'resumen']:
            return [IsAuthenticated(), HasPermiso('presupuesto.ver')]
        elif self.action in ['create', 'importar_csv']:
            return [IsAuthenticated(), HasPermiso('presupuesto.crear')]
        elif self.action in ['update', 'partial_update', 'aprobar_presupuesto']:
            return [IsAuthenticated(), HasPermiso('presupuesto.modificar')]
        elif self.action in ['destroy']:
            return [IsAuthenticated(), HasPermiso('presupuesto.aprobar')]
        return [IsAuthenticated()]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Inicializar repositorio y use cases
        self.repository = RubroPresupuestalRepository()
        self.crear_use_case = CrearRubroUseCase(self.repository)
        self.listar_use_case = ListarRubrosUseCase(self.repository)
        self.actualizar_use_case = ActualizarRubroUseCase(self.repository)
        self.eliminar_use_case = EliminarRubroUseCase(self.repository)
        self.aprobar_use_case = AprobarPresupuestoUseCase(self.repository)
        self.importar_csv_use_case = ImportarRubrosCSVUseCase()
        
        # Use case para obtener saldo disponible
        from ....application.use_cases.rubros.obtener_saldo_rubro_use_case import ObtenerSaldoRubroUseCase
        self.obtener_saldo_use_case = ObtenerSaldoRubroUseCase(self.repository)

    def get_serializer_class(self) -> Type[Serializer]:  # type: ignore
        """Selecciona el serializer según la acción"""
        if self.action == 'list':
            return RubroPresupuestalListSerializer
        elif self.action == 'create':
            return RubroPresupuestalCreateSerializer
        elif self.action == 'resumen':
            return ResumenPresupuestalSerializer
        return RubroPresupuestalSerializer

    def get_queryset(self):
        """
        Filtra rubros según empresa y vigencia del usuario
        Permite filtros adicionales por query params
        """
        queryset = super().get_queryset()

        # Filtrar por empresa del usuario
        if hasattr(self.request.user, 'empresa'):
            queryset = queryset.filter(empresa=self.request.user.empresa)

        # Filtros por query params
        vigencia = self.request.query_params.get('vigencia')
        if vigencia:
            queryset = queryset.filter(vigencia=vigencia)

        tipo_presupuesto = self.request.query_params.get('tipo_presupuesto')
        if tipo_presupuesto:
            queryset = queryset.filter(tipo_presupuesto=tipo_presupuesto)

        tipo = self.request.query_params.get('tipo')
        if tipo:
            queryset = queryset.filter(tipo=tipo)

        nivel = self.request.query_params.get('nivel')
        if nivel:
            queryset = queryset.filter(nivel=nivel)

        activo = self.request.query_params.get('activo')
        if activo is not None:
            queryset = queryset.filter(activo=activo.lower() == 'true')

        return queryset.order_by('codigo_completo')

    def create(self, request, *args, **kwargs):
        """Crear un nuevo rubro usando el use case"""
        try:
            # Preparar datos
            data = request.data.copy()
            data['created_by'] = request.user.email

            # Si no viene empresa, usar la del usuario
            if 'empresa' not in data and hasattr(request.user, 'empresa'):
                data['empresa_id'] = request.user.empresa.id

            # Ejecutar use case - retorna Entity del dominio
            rubro_entity = self.crear_use_case.execute(data)

            # Obtener el Model de Django desde la BD usando el ID de la entidad creada
            rubro_model = RubroPresupuestal.objects.get(id=rubro_entity.id)

            # Serializar el Model (que tiene las ForeignKeys correctas como 'empresa')
            serializer = RubroPresupuestalSerializer(rubro_model)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        except (DjangoValidationError, ValidationError) as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    def update(self, request, *args, **kwargs):
        """Actualizar rubro usando el use case"""
        try:
            rubro_id: int | None = kwargs.get('pk')
            if rubro_id is None:
                return Response(
                    {'error': 'ID de rubro no proporcionado'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            # El use case retorna una entidad del dominio
            rubro_entity = self.actualizar_use_case.execute(int(rubro_id), request.data)
            
            # Obtenemos el modelo de Django desde la BD para poder serializarlo correctamente
            rubro_model = RubroPresupuestal.objects.get(id=rubro_entity.id)
            serializer = RubroPresupuestalSerializer(rubro_model)
            return Response(serializer.data)

        except (DjangoValidationError, ValidationError) as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error actualizando rubro {kwargs.get('pk')}: {str(e)}", exc_info=True)
            return Response(
                {'error': f'Error al actualizar rubro: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def destroy(self, request, *args, **kwargs):
        """Eliminar rubro usando el use case"""
        rubro_id: int | None = None
        try:
            rubro_id = kwargs.get('pk')
            if rubro_id is None:
                return Response(
                    {'error': 'ID de rubro no proporcionado'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            self.eliminar_use_case.execute(int(rubro_id))

            return Response(
                {'message': 'Rubro eliminado exitosamente'},
                status=status.HTTP_204_NO_CONTENT
            )

        except (DjangoValidationError, ValidationError) as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            rubro_id_log = rubro_id if rubro_id is not None else 'desconocido'
            logging.getLogger(__name__).error(f"Error eliminando rubro {rubro_id_log}: {str(e)}", exc_info=True)
            return Response(
                {'error': f'Error al eliminar rubro: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'], url_path='cuentas-finales')
    def cuentas_finales(self, request):
        """
        Endpoint: GET /rubros/cuentas-finales/
        Lista solo las cuentas finales (tipo C) ejecutables.
        Formato compacto para selectores: { id, codigo_completo, nombre, disponible }
        """
        empresa_id = (
            request.user.empresa.id
            if hasattr(request.user, 'empresa')
            else request.query_params.get('empresa_id')
        )
        vigencia = request.query_params.get('vigencia')
        tipo_presupuesto = request.query_params.get('tipo_presupuesto', 'GASTO')

        if not all([empresa_id, vigencia]):
            return Response(
                {'error': 'Se requieren empresa_id y vigencia'},
                status=status.HTTP_400_BAD_REQUEST
            )

        rubros = self.listar_use_case.listar_cuentas_finales(
            empresa_id=int(empresa_id),
            vigencia=int(vigencia),
            tipo_presupuesto=tipo_presupuesto
        )

        serializer = CuentaFinalSelectorSerializer(rubros, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='saldo')
    def obtener_saldo(self, request, pk=None):
        """
        Endpoint: GET /rubros/{id}/saldo/?vigencia=2025
        Obtiene el saldo disponible de un rubro específico
        
        Query params:
        - vigencia: Año fiscal (requerido)
        
        Retorna:
        - rubro_id: ID del rubro
        - codigo_completo: Código del rubro
        - nombre_cuenta: Nombre del rubro
        - saldo_disponible: Saldo disponible actual
        - presupuesto_actual: Presupuesto vigente
        - ejecutado: Monto ejecutado
        - vigencia_fiscal: Año fiscal
        """
        vigencia = request.query_params.get('vigencia')
        
        if not vigencia:
            return Response(
                {'error': 'El parámetro vigencia es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            resultado = self.obtener_saldo_use_case.execute(
                rubro_id=int(pk),
                vigencia=int(vigencia)
            )
            return Response(resultado, status=status.HTTP_200_OK)
            
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logging.getLogger(__name__).error(
                f"Error obteniendo saldo del rubro {pk}: {str(e)}",
                exc_info=True
            )
            return Response(
                {'error': f'Error al obtener saldo: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'])
    def resumen(self, request):
        """
        Endpoint: GET /rubros/resumen/
        Obtiene resumen de valores presupuestales con totales calculados
        para AMBOS tipos de presupuesto (INGRESO y GASTO)
        """
        empresa_id = (
            request.user.empresa.id
            if hasattr(request.user, 'empresa')
            else request.query_params.get('empresa_id')
        )
        vigencia = request.query_params.get('vigencia')

        if not all([empresa_id, vigencia]):
            return Response(
                {'error': 'Se requieren empresa_id y vigencia'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Calcular resumen para AMBOS tipos de presupuesto
        empresa_id_int = int(empresa_id)
        vigencia_int = int(vigencia)

        resumen_ingresos = self.listar_use_case.calcular_resumen(
            empresa_id=empresa_id_int,
            vigencia=vigencia_int,
            tipo_presupuesto='INGRESO'
        )

        resumen_gastos = self.listar_use_case.calcular_resumen(
            empresa_id=empresa_id_int,
            vigencia=vigencia_int,
            tipo_presupuesto='GASTO'
        )

        # Obtener cantidad de rubros para cada tipo
        rubros_ingresos = self.repository.listar_cuentas_finales(
            empresa_id=empresa_id_int,
            vigencia=vigencia_int,
            tipo_presupuesto='INGRESO'
        )
        rubros_gastos = self.repository.listar_cuentas_finales(
            empresa_id=empresa_id_int,
            vigencia=vigencia_int,
            tipo_presupuesto='GASTO'
        )

        # Construir respuesta en formato esperado por el frontend
        response_data = {
            'por_tipo_presupuesto': {
                'ingresos': {
                    'presupuesto': m2(resumen_ingresos['presupuesto_inicial']),
                    'ejecutado': m2(resumen_ingresos['ejecutado']),
                    'disponible': m2(resumen_ingresos['disponible']),
                    'porcentaje_ejecucion': m2(resumen_ingresos['porcentaje_ejecucion']),
                    'rubros': len(rubros_ingresos)
                },
                'gastos': {
                    'presupuesto': m2(resumen_gastos['presupuesto_inicial']),
                    'ejecutado': m2(resumen_gastos['ejecutado']),
                    'disponible': m2(resumen_gastos['disponible']),
                    'porcentaje_ejecucion': m2(resumen_gastos['porcentaje_ejecucion']),
                    'rubros': len(rubros_gastos)
                }
            }
        }

        return Response(response_data)

    @action(detail=False, methods=['post'])
    def aprobar_presupuesto(self, request):
        """
        Endpoint: POST /rubros/aprobar_presupuesto/
        Aprueba el presupuesto de una empresa/vigencia
        Una vez aprobado, los rubros existentes no podrán modificarse
        """
        empresa_id = (
            request.user.empresa.id
            if hasattr(request.user, 'empresa')
            else request.data.get('empresa_id')
        )
        vigencia = request.data.get('vigencia')
        tipo_presupuesto = request.data.get('tipo_presupuesto', 'INGRESO')

        if not all([empresa_id, vigencia]):
            return Response(
                {'error': 'Se requieren empresa_id y vigencia'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            resultado = self.aprobar_use_case.execute(
                empresa_id=int(empresa_id),
                vigencia=int(vigencia),
                tipo_presupuesto=tipo_presupuesto
            )
            return Response(resultado, status=status.HTTP_200_OK)

        except (DjangoValidationError, ValidationError) as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'], url_path='buscar-catalogo')
    def buscar_catalogo(self, request):
        """
        Endpoint: GET /rubros/buscar-catalogo/
        Busca un código en el catálogo presupuestal correcto según tipo de empresa

        Query params:
        - codigo: Código presupuestal a buscar (requerido)
        - tipo_presupuesto: INGRESO o GASTO (requerido)

        Selecciona automáticamente la tabla correcta:
        - PUBLICA + INGRESO → catalogos_ccpet_ingresos
        - PUBLICA + GASTO → catalogos_ccpet_gastos
        - EICE + INGRESO → catalogos_eice_ingresos
        - EICE + GASTO → catalogos_eice_gastos
        """
        from ....infrastructure.models.catalogos_presupuestales import (
            CatalogoCCPETIngresos,
            CatalogoCCPETGastos,
            CatalogoEICEIngresos,
            CatalogoEICEGastos,
        )
        from apps.comun.models.empresa import TipoEmpresa

        # Validar parámetros
        codigo = request.query_params.get('codigo')
        tipo_presupuesto = request.query_params.get('tipo_presupuesto')

        if not codigo or not tipo_presupuesto:
            return Response(
                {
                    'success': False,
                    'error': 'Se requieren parámetros: codigo y tipo_presupuesto'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validar tipo_presupuesto
        if tipo_presupuesto not in ['INGRESO', 'GASTO']:
            return Response(
                {
                    'success': False,
                    'error': 'tipo_presupuesto debe ser INGRESO o GASTO'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Obtener empresa del usuario autenticado
        if not hasattr(request.user, 'empresa'):
            return Response(
                {
                    'success': False,
                    'error': 'Usuario no tiene empresa asignada'
                },
                status=status.HTTP_403_FORBIDDEN
            )

        empresa = request.user.empresa
        tipo_empresa = empresa.tipo

        # Determinar el modelo de catálogo correcto
        modelo_catalogo = None

        if tipo_empresa == TipoEmpresa.PUBLICA:
            if tipo_presupuesto == 'INGRESO':
                modelo_catalogo = CatalogoCCPETIngresos
            else:  # GASTO
                modelo_catalogo = CatalogoCCPETGastos
        elif tipo_empresa == TipoEmpresa.EICE:
            if tipo_presupuesto == 'INGRESO':
                modelo_catalogo = CatalogoEICEIngresos
            else:  # GASTO
                modelo_catalogo = CatalogoEICEGastos
        else:
            return Response(
                {
                    'success': False,
                    'error': f'Tipo de empresa no reconocido: {tipo_empresa}'
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Buscar el código en el catálogo
        try:
            catalogo = modelo_catalogo.objects.get(codigo_completo=codigo.strip())

            return Response(
                {
                    'success': True,
                    'encontrado': True,
                    'catalogo': {
                        'codigo_completo': catalogo.codigo_completo,
                        'nivel': catalogo.nivel,
                        'tipo': catalogo.tipo,
                        'nombre_cuenta': catalogo.nombre_cuenta,
                    },
                    'tabla_utilizada': modelo_catalogo._meta.db_table
                },
                status=status.HTTP_200_OK
            )

        except modelo_catalogo.DoesNotExist:
            return Response(
                {
                    'success': True,
                    'encontrado': False,
                    'mensaje': f'Código {codigo} no encontrado en catálogo',
                    'tabla_utilizada': modelo_catalogo._meta.db_table
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {
                    'success': False,
                    'error': f'Error al buscar en catálogo: {str(e)}'
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['post'], url_path='obtener-jerarquia')
    def obtener_jerarquia(self, request):
        """
        Endpoint: POST /rubros/obtener-jerarquia/
        Dado un código presupuestal, devuelve la jerarquía completa de padres con sus nombres
        desde el catálogo oficial.

        Body JSON:
        {
            "codigos": ["2.1.2.02.02.007.01", "2.1.2.02.02.008.01"],
            "tipo_presupuesto": "GASTO"
        }

        Retorna:
        {
            "success": true,
            "jerarquia": {
                "2": "Gastos",
                "2.1": "Funcionamiento",
                "2.1.2": "Adquisición de bienes y servicios",
                ...
            }
        }
        """
        from ....infrastructure.models.catalogos_presupuestales import (
            CatalogoCCPETIngresos,
            CatalogoCCPETGastos,
            CatalogoEICEIngresos,
            CatalogoEICEGastos,
        )
        from apps.comun.models.empresa import TipoEmpresa

        # Validar parámetros
        codigos = request.data.get('codigos', [])
        tipo_presupuesto = request.data.get('tipo_presupuesto', 'GASTO')

        if not codigos:
            return Response(
                {'success': False, 'error': 'Se requiere el parámetro codigos'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if tipo_presupuesto not in ['INGRESO', 'GASTO']:
            return Response(
                {'success': False, 'error': 'tipo_presupuesto debe ser INGRESO o GASTO'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Obtener empresa del usuario
        if not hasattr(request.user, 'empresa'):
            return Response(
                {'success': False, 'error': 'Usuario no tiene empresa asignada'},
                status=status.HTTP_403_FORBIDDEN
            )

        empresa = request.user.empresa
        tipo_empresa = empresa.tipo

        # Determinar el modelo de catálogo correcto
        if tipo_empresa == TipoEmpresa.PUBLICA:
            modelo_catalogo = CatalogoCCPETGastos if tipo_presupuesto == 'GASTO' else CatalogoCCPETIngresos
        elif tipo_empresa == TipoEmpresa.EICE:
            modelo_catalogo = CatalogoEICEGastos if tipo_presupuesto == 'GASTO' else CatalogoEICEIngresos
        else:
            return Response(
                {'success': False, 'error': f'Tipo de empresa no reconocido: {tipo_empresa}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Obtener todos los códigos únicos (incluyendo padres)
        codigos_unicos = set()
        for codigo in codigos:
            if not codigo:
                continue
            partes = codigo.split('.')
            for i in range(1, len(partes) + 1):
                codigo_parcial = '.'.join(partes[:i])
                codigos_unicos.add(codigo_parcial)

        # Buscar todos los códigos en el catálogo
        jerarquia = {}
        catalogos = modelo_catalogo.objects.filter(codigo_completo__in=list(codigos_unicos))
        for cat in catalogos:
            jerarquia[cat.codigo_completo] = cat.nombre_cuenta

        return Response(
            {
                'success': True,
                'jerarquia': jerarquia,
                'codigos_encontrados': len(jerarquia),
                'codigos_solicitados': len(codigos_unicos)
            },
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['post'], url_path='importar-csv')
    def importar_csv(self, request):
        """
        Endpoint: POST /rubros/importar-csv/
        Importa rubros presupuestales desde archivo CSV

        Multipart form-data con:
        - archivo: Archivo CSV (campo file)
        - vigencia: Año fiscal (int)
        - tipo_presupuesto: INGRESO o GASTO
        - modo: solo_nuevos | actualizar | reemplazar
        - limpiar_existentes: true/false (opcional)

        CSV esperado:
        codigo,nombre,tipo,fuente_financiacion,recurso,situacion_fondos,aplica_iva
        1,INGRESOS,G,,,,
        1.1,Ingresos Corrientes,G,,,,
        ...
        """
        # Validar datos con serializer
        serializer = ImportarCSVSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {
                    'success': False,
                    'error': 'Datos inválidos',
                    'errores': serializer.errors
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Obtener empresa del usuario
        validated_data: Dict[str, Any] = serializer.validated_data  # type: ignore
        empresa_id = (
            request.user.empresa.id
            if hasattr(request.user, 'empresa')
            else validated_data.get('empresa_id')
        )

        if not empresa_id:
            return Response(
                {'success': False, 'error': 'No se pudo determinar la empresa'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Obtener archivo CSV
        archivo = request.FILES.get('archivo')
        if not archivo:
            return Response(
                {'success': False, 'error': 'No se proporcionó archivo CSV'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Leer y decodificar contenido CSV
            try:
                contenido_csv = archivo.read().decode('utf-8')
            except UnicodeDecodeError:
                # Intentar con latin-1 si UTF-8 falla
                archivo.seek(0)
                contenido_csv = archivo.read().decode('latin-1')

            # Obtener objeto Empresa desde el ID
            from apps.comun.models.empresa import Empresa
            try:
                empresa = Empresa.objects.get(id=empresa_id)
            except Empresa.DoesNotExist:
                return Response(
                    {'success': False, 'error': f'Empresa con ID {empresa_id} no encontrada'},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Determinar usuario que realiza la importación
            # IMPORTANTE: Usar email como en proyecto inicial (username puede ser None)
            if request.user.is_authenticated and hasattr(request.user, 'email') and request.user.email:
                created_by_user = request.user.email
            elif request.user.is_authenticated and hasattr(request.user, 'username') and request.user.username:
                created_by_user = request.user.username
            elif hasattr(request.user, 'empresa') and hasattr(request.user.empresa, 'nombre'):
                created_by_user = f"Usuario-{request.user.empresa.nombre}"
            else:
                created_by_user = 'Sistema'

            # Ejecutar use case de importación
            resultado = self.importar_csv_use_case.execute(
                archivo_contenido=contenido_csv,
                empresa=empresa,
                vigencia=validated_data['vigencia'],
                tipo_presupuesto=validated_data['tipo_presupuesto'],
                modo=validated_data.get('modo', 'solo_nuevos'),
                limpiar_existentes=validated_data.get('limpiar_existentes', False),
                created_by=created_by_user
            )

            # Retornar estadísticas detalladas
            return Response(
                {
                    'success': True,
                    'mensaje': f"CSV importado exitosamente. {resultado['estadisticas']['rubros_creados']} rubros creados, {resultado['estadisticas']['padres_creados']} padres generados automáticamente.",
                    'data': {
                        'filas_procesadas': resultado['estadisticas']['filas_procesadas'],
                        'rubros_creados': resultado['estadisticas']['rubros_creados'],
                        'rubros_actualizados': resultado['estadisticas'].get('rubros_actualizados', 0),
                        'rubros_omitidos': resultado['estadisticas'].get('rubros_omitidos', 0),
                        'padres_creados': resultado['estadisticas'].get('padres_creados', 0),
                        'errores': resultado['estadisticas'].get('errores', []),
                        'advertencias': resultado.get('advertencias', [])
                    }
                },
                status=status.HTTP_201_CREATED
            )

        except DjangoValidationError as e:
            return Response(
                {'success': False, 'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'success': False, 'error': f'Error al importar CSV: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'], url_path='plantilla-csv')
    def plantilla_csv(self, request):
        """
        Endpoint: GET /rubros/plantilla-csv/?tipo_presupuesto=INGRESO
        Descarga plantilla CSV para importación de rubros presupuestales
        
        Query params:
        - tipo_presupuesto: INGRESO o GASTO (requerido)
        
        Formato CSV:
        codigo,nombre,valor,contabilidad_1,contabilidad_2,contraloria,centro_costos,descripcion
        """
        import csv
        from django.http import HttpResponse
        
        tipo_presupuesto = request.query_params.get('tipo_presupuesto')
        
        if not tipo_presupuesto:
            return Response(
                {'error': 'El parámetro tipo_presupuesto es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if tipo_presupuesto not in ['INGRESO', 'GASTO']:
            return Response(
                {'error': 'tipo_presupuesto debe ser INGRESO o GASTO'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Crear respuesta CSV con UTF-8 BOM para Excel
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="plantilla_rubros_{tipo_presupuesto.lower()}.csv"'
        
        # Escribir BOM para que Excel reconozca UTF-8
        response.write('\ufeff')
        
        writer = csv.writer(response)
        
        # Headers (columnas del CSV)
        writer.writerow([
            'codigo',
            'nombre',
            'valor',
            'contabilidad_1',
            'contabilidad_2',
            'contraloria',
            'centro_costos',
            'descripcion'
        ])
        
        # Fila de instrucciones
        if tipo_presupuesto == 'INGRESO':
            writer.writerow([
                '# INSTRUCCIONES',
                'Formato: Clase.Grupo.Cuenta.Subcuenta',
                'Valor presupuestal',
                'Cuenta Activo (13xxxx)',
                'Cuenta Ingreso (41xxxx)',
                'Prefijo CGR: Ej: I1 (I=Ingresos + dígito clase)',
                'Dejar vacío',
                'Descripción opcional del rubro'
            ])
            writer.writerow([
                '# EJEMPLOS',
                '',
                '',
                'Cuentas 13 (Deudores)',
                'Cuentas 4 (Ingresos)',
                'I1=Tributarios, I2=No Trib, I3=Transferencias',
                '',
                ''
            ])
        else:  # GASTO
            writer.writerow([
                '# INSTRUCCIONES',
                'Formato: Clase.Grupo.Cuenta.Subcuenta',
                'Valor presupuestal',
                'Cuenta Gasto (51xxxx o 52xxxx)',
                'Cuenta Pasivo (23xxxx o 24xxxx)',
                'Prefijo CGR: Ej: A1 (A=Gastos + dígito clase)',
                'Código centro costos (opcional)',
                'Descripción opcional del rubro'
            ])
            writer.writerow([
                '# EJEMPLOS',
                '',
                '',
                'Cuentas 5-6 (Gastos)',
                'Cuentas 2 (Pasivos)',
                'A1=Funcionamiento, A2=Inversión',
                'ADM, OPE, etc.',
                ''
            ])
        
        # Filas de ejemplo según tipo de presupuesto
        if tipo_presupuesto == 'INGRESO':
            writer.writerow([
                '1.1.01.001',
                'Impuesto Predial Urbano',
                '50000000',
                '130101',
                '410101',
                'I1',
                '',
                'Ingresos por impuesto predial del perímetro urbano'
            ])
            writer.writerow([
                '1.1.01.002',
                'Impuesto Predial Rural',
                '30000000',
                '130102',
                '410102',
                'I1',
                '',
                'Ingresos por impuesto predial del perímetro rural'
            ])
            writer.writerow([
                '1.2.01.001',
                'Transferencias Nacionales',
                '100000000',
                '130201',
                '410201',
                'I3',
                '',
                'Transferencias del Sistema General de Participaciones'
            ])
        else:  # GASTO
            writer.writerow([
                '2.1.1.01.01.001.01',
                'Sueldos Básicos',
                '80000000',
                '251101',
                '510101',
                'A1',
                '',
                'Gastos de personal - sueldos básicos'
            ])
            writer.writerow([
                '2.1.2.01.02.003.03',
                'Honorarios Profesionales',
                '20000000',
                '252103',
                '510203',
                'A1',
                '',
                'Contratación de servicios profesionales'
            ])
            writer.writerow([
                '2.2.2.03.02.001.03',
                'Servicios Públicos',
                '15000000',
                '262103',
                '520103',
                'A2',
                '',
                'Energía, agua, telecomunicaciones'
            ])
        
        return response

    @action(detail=False, methods=['get'], url_path='exportar-excel')
    def exportar_excel(self, request):
        """
        Endpoint: GET /rubros/exportar-excel/?tipo_presupuesto=INGRESO&vigencia=2025
        Exporta rubros existentes a Excel con el formato de la plantilla de importación
        
        Query params:
        - tipo_presupuesto: INGRESO o GASTO (requerido)
        - vigencia: Año fiscal (requerido)
        
        Formato CSV igual al de la plantilla, con los rubros creados
        """
        import csv
        from django.http import HttpResponse
        
        tipo_presupuesto = request.query_params.get('tipo_presupuesto')
        vigencia = request.query_params.get('vigencia')
        
        if not tipo_presupuesto:
            return Response(
                {'error': 'El parámetro tipo_presupuesto es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not vigencia:
            return Response(
                {'error': 'El parámetro vigencia es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if tipo_presupuesto not in ['INGRESO', 'GASTO']:
            return Response(
                {'error': 'tipo_presupuesto debe ser INGRESO o GASTO'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Obtener empresa del usuario
        if not hasattr(request.user, 'empresa'):
            return Response(
                {'error': 'Usuario no tiene empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Obtener rubros de tipo C (cuentas finales) para la vigencia y tipo especificados
        rubros = RubroPresupuestal.objects.filter(
            empresa=request.user.empresa,
            vigencia=vigencia,
            tipo_presupuesto=tipo_presupuesto,
            tipo='C'  # Solo cuentas finales
        ).order_by('codigo_completo')
        
        # Crear respuesta CSV con UTF-8 BOM para Excel
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        filename = f'rubros_{tipo_presupuesto.lower()}_vigencia_{vigencia}.csv'
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        
        # Escribir BOM para que Excel reconozca UTF-8
        response.write('\ufeff')
        
        writer = csv.writer(response)
        
        # Headers (columnas del CSV - mismo formato que la plantilla)
        writer.writerow([
            'codigo',
            'nombre',
            'valor',
            'contabilidad_1',
            'contabilidad_2',
            'contraloria',
            'centro_costos',
            'descripcion'
        ])
        
        # Exportar todos los rubros tipo C
        for rubro in rubros:
            writer.writerow([
                rubro.codigo_completo or '',
                rubro.nombre_cuenta or '',
                str(rubro.presupuesto_inicial) if rubro.presupuesto_inicial else '0',
                rubro.contabilidad_1 or '',
                rubro.contabilidad_2 or '',
                rubro.contraloria or '',
                rubro.centro_costos or '',
                rubro.definicion or ''  # descripcion se llama definicion en el modelo
            ])
        
        return response

    @action(detail=False, methods=['post'], url_path='recalcular-saldos')
    def recalcular_saldos(self, request):
        """
        Endpoint: POST /rubros/recalcular-saldos/
        Recalcula los campos presupuesto_actual y disponible basándose en modificaciones ejecutadas
        
        Body JSON (opcional):
        {
            "empresa_id": 1,  // Opcional, usa la del usuario si no se especifica
            "vigencia": 2025,  // Opcional, procesa todas si no se especifica
            "rubro_id": 80,    // Opcional, procesa solo este rubro
            "tipo_presupuesto": "GASTO"  // Opcional, filtra por tipo
        }
        
        Returns:
        {
            "success": true,
            "mensaje": "Recálculo completado",
            "data": {
                "rubros_procesados": 51,
                "rubros_corregidos": 1,
                "total_diferencia_actual": 559992.00,
                "total_diferencia_disponible": 559992.00,
                "rubros_detalle": [...]
            }
        }
        """
        from decimal import Decimal
        from django.db import transaction
        from ....infrastructure.models.detalle_modificacion_model import DetalleModificacionPresupuestal
        
        # Obtener parámetros
        empresa_id = request.data.get('empresa_id')
        if not empresa_id and hasattr(request.user, 'empresa'):
            empresa_id = request.user.empresa.id
        
        vigencia = request.data.get('vigencia')
        rubro_id = request.data.get('rubro_id')
        tipo_presupuesto = request.data.get('tipo_presupuesto')
        
        if not empresa_id:
            return Response(
                {'success': False, 'error': 'No se pudo determinar la empresa'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Construir queryset
            queryset = RubroPresupuestal.objects.filter(empresa_id=empresa_id)
            
            if rubro_id:
                queryset = queryset.filter(id=rubro_id)
            if vigencia:
                queryset = queryset.filter(vigencia=vigencia)
            if tipo_presupuesto:
                queryset = queryset.filter(tipo_presupuesto=tipo_presupuesto)
            
            total_rubros = queryset.count()
            rubros_corregidos = 0
            total_diferencia_actual = Decimal('0')
            total_diferencia_disponible = Decimal('0')
            rubros_detalle = []
            
            with transaction.atomic():
                for rubro in queryset:
                    # Calcular presupuesto modificado basado en detalles EJECUTADOS
                    detalles = DetalleModificacionPresupuestal.objects.filter(
                        rubro=rubro,
                        solicitud__estado='EJECUTADO'
                    )
                    
                    aumentos = Decimal('0')
                    disminuciones = Decimal('0')
                    creditos = Decimal('0')
                    contracreditos = Decimal('0')
                    
                    for detalle in detalles:
                        if detalle.tipo_movimiento == 'AUMENTO':
                            aumentos += detalle.monto
                        elif detalle.tipo_movimiento == 'DISMINUCION':
                            disminuciones += detalle.monto
                        elif detalle.tipo_movimiento == 'CREDITO':
                            creditos += detalle.monto
                        elif detalle.tipo_movimiento == 'CONTRACREDITO':
                            contracreditos += detalle.monto
                    
                    # Calcular presupuesto modificado correcto
                    presupuesto_modificado = (
                        rubro.presupuesto_inicial +
                        aumentos -
                        disminuciones +
                        creditos -
                        contracreditos
                    )
                    
                    disponible_correcto = presupuesto_modificado - rubro.ejecutado
                    
                    # Calcular diferencias
                    diff_actual = rubro.presupuesto_actual - presupuesto_modificado
                    diff_disponible = rubro.disponible - disponible_correcto
                    
                    # Si hay diferencias, corregir
                    if abs(diff_actual) > Decimal('0.01') or abs(diff_disponible) > Decimal('0.01'):
                        rubros_detalle.append({
                            'rubro_id': rubro.id,
                            'codigo': rubro.codigo_completo,
                            'nombre': rubro.nombre_cuenta,
                            'presupuesto_actual_anterior': m2(rubro.presupuesto_actual),
                            'presupuesto_actual_nuevo': m2(presupuesto_modificado),
                            'disponible_anterior': m2(rubro.disponible),
                            'disponible_nuevo': m2(disponible_correcto),
                            'diferencia_actual': m2(diff_actual),
                            'diferencia_disponible': m2(diff_disponible)
                        })
                        
                        rubro.presupuesto_actual = presupuesto_modificado
                        rubro.disponible = disponible_correcto
                        rubro.save(update_fields=['presupuesto_actual', 'disponible', 'updated_at'])
                        
                        rubros_corregidos += 1
                        total_diferencia_actual += diff_actual
                        total_diferencia_disponible += diff_disponible
            
            # Construir mensaje de resultado
            if rubros_corregidos > 0:
                mensaje = f"Recálculo completado. {rubros_corregidos} rubro(s) corregido(s) de {total_rubros} procesados."
            else:
                mensaje = f"Todos los rubros están correctos. {total_rubros} rubros verificados."
            
            return Response(
                {
                    'success': True,
                    'mensaje': mensaje,
                    'data': {
                        'rubros_procesados': total_rubros,
                        'rubros_corregidos': rubros_corregidos,
                        'rubros_sin_cambios': total_rubros - rubros_corregidos,
                        'total_diferencia_actual': m2(total_diferencia_actual),
                        'total_diferencia_disponible': m2(total_diferencia_disponible),
                        'rubros_detalle': rubros_detalle
                    }
                },
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            logging.getLogger(__name__).error(f"Error recalculando saldos: {str(e)}", exc_info=True)
            return Response(
                {'success': False, 'error': f'Error al recalcular saldos: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['post'], url_path='homologar-lote')
    def homologar_lote(self, request):
        """
        Endpoint: POST /rubros/homologar-lote/
        Actualiza en lote las homologaciones contables de los rubros.
        """
        mapeos = request.data.get('mapeos', [])
        if not mapeos:
            return Response(
                {'success': False, 'error': 'No se proporcionaron mapeos'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        actualizados = 0
        errores = []
        
        from django.db import transaction
        try:
            with transaction.atomic():
                for mapeo in mapeos:
                    rubro_id = mapeo.get('rubro_id')
                    if not rubro_id:
                        continue
                    
                    try:
                        rubro = RubroPresupuestal.objects.get(id=rubro_id)
                        # Validar que pertenezca a la empresa del usuario
                        if hasattr(request.user, 'empresa') and rubro.empresa != request.user.empresa:
                            errores.append(f"Rubro {rubro_id} no pertenece a su empresa")
                            continue
                            
                        # Actualizar campos contables si se proporcionan
                        campos_actualizados = []
                        if 'contabilidad_1' in mapeo:
                            rubro.contabilidad_1 = mapeo['contabilidad_1']
                            campos_actualizados.append('contabilidad_1')
                        if 'contabilidad_2' in mapeo:
                            rubro.contabilidad_2 = mapeo['contabilidad_2']
                            campos_actualizados.append('contabilidad_2')
                        if 'contraloria' in mapeo:
                            rubro.contraloria = mapeo['contraloria']
                            campos_actualizados.append('contraloria')
                            
                        if campos_actualizados:
                            rubro.save(update_fields=campos_actualizados + ['updated_at'])
                            actualizados += 1
                        
                    except RubroPresupuestal.DoesNotExist:
                        errores.append(f"Rubro {rubro_id} no encontrado")
                        
            return Response({
                'success': True,
                'message': f"Se actualizaron {actualizados} rubros correctamente",
                'detalles': {
                    'actualizados': actualizados,
                    'errores': errores
                }
            })
            
        except Exception as e:
            logging.getLogger(__name__).error(f"Error en homologación lote: {str(e)}", exc_info=True)
            return Response(
                {'success': False, 'error': f'Error al procesar lote: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'], url_path='exportar-presupuesto-excel')
    def exportar_presupuesto_excel(self, request):
        """
        GET /rubros/exportar-presupuesto-excel/?vigencia=2025
        Exporta INGRESO + GASTO en un Excel de dos hojas con jerarquía completa.
        Las cuentas padre (tipo='A') muestran la suma de sus hojas descendientes.
        """
        import io
        from decimal import Decimal
        from django.http import HttpResponse
        import openpyxl
        from openpyxl.styles import (
            PatternFill, Font, Alignment, Border, Side, numbers
        )
        from openpyxl.utils import get_column_letter

        vigencia = request.query_params.get('vigencia')
        if not vigencia:
            return Response({'error': 'El parámetro vigencia es requerido'}, status=status.HTTP_400_BAD_REQUEST)

        if not hasattr(request.user, 'empresa') or not request.user.empresa:
            return Response({'error': 'Usuario no tiene empresa asignada'}, status=status.HTTP_400_BAD_REQUEST)

        empresa = request.user.empresa

        def _sumas_padres(rubros):
            """Dict codigo_completo → suma de hojas (tipo C) descendientes."""
            hojas = {r.codigo_completo: (r.presupuesto_inicial or Decimal('0'))
                     for r in rubros if r.tipo == 'C'}
            result = {}
            for r in rubros:
                if r.tipo == 'A':
                    prefix = r.codigo_completo + '.'
                    result[r.codigo_completo] = sum(
                        v for code, v in hojas.items() if code.startswith(prefix)
                    )
            return result

        def _poblar_hoja(ws, rubros, titulo_col2):
            # ── Estilos ────────────────────────────────────────────────────
            COLOR_HDR   = '1B3A5C'
            COLOR_PAD   = 'DCE8F5'
            COLOR_TOTAL = '1B3A5C'
            COLOR_ALT   = 'F2F6FC'

            fill_hdr   = PatternFill('solid', fgColor=COLOR_HDR)
            fill_pad   = PatternFill('solid', fgColor=COLOR_PAD)
            fill_total = PatternFill('solid', fgColor=COLOR_TOTAL)
            fill_alt   = PatternFill('solid', fgColor=COLOR_ALT)

            font_hdr   = Font(bold=True, color='FFFFFF', size=9)
            font_pad   = Font(bold=True, size=9)
            font_leaf  = Font(size=9)
            font_total = Font(bold=True, color='FFFFFF', size=9)

            thin  = Side(style='thin', color='CCCCCC')
            borde = Border(left=thin, right=thin, top=thin, bottom=thin)

            fmt_cop = '#,##0'

            aln_left  = Alignment(horizontal='left',  vertical='center', wrap_text=True)
            aln_right = Alignment(horizontal='right', vertical='center')
            aln_ctr   = Alignment(horizontal='center', vertical='center')

            # ── Encabezado de entidad ─────────────────────────────────────
            ws.merge_cells('A1:C1')
            ws['A1'] = empresa.razon_social_o_nombre.upper()
            ws['A1'].font = Font(bold=True, size=11)
            ws['A1'].alignment = aln_ctr

            ws.merge_cells('A2:C2')
            ws['A2'] = f'NIT: {empresa.nit}  |  Vigencia Fiscal: {vigencia}'
            ws['A2'].font = Font(size=9, color='444444')
            ws['A2'].alignment = aln_ctr

            ws.row_dimensions[1].height = 18
            ws.row_dimensions[2].height = 14

            # ── Fila de cabecera de tabla ─────────────────────────────────
            ws.row_dimensions[3].height = 16
            for col, texto in enumerate(['ARTÍCULO', titulo_col2, 'APROPIACIÓN INICIAL'], 1):
                c = ws.cell(row=3, column=col, value=texto)
                c.fill = fill_hdr
                c.font = font_hdr
                c.alignment = aln_ctr if col != 2 else Alignment(horizontal='center', vertical='center')
                c.border = borde

            # ── Calcular sumas de padres ──────────────────────────────────
            sumas = _sumas_padres(rubros)
            total_general = sum(
                (r.presupuesto_inicial or Decimal('0'))
                for r in rubros if r.tipo == 'C'
            )

            # ── Filas de rubros ──────────────────────────────────────────
            fila = 4
            for idx, r in enumerate(rubros):
                es_padre = (r.tipo == 'A')
                valor = sumas.get(r.codigo_completo, Decimal('0')) if es_padre else (r.presupuesto_inicial or Decimal('0'))

                indent = '  ' * (r.nivel - 1) if r.nivel else ''
                nombre = (indent + (r.nombre_cuenta or '').upper()) if es_padre else (indent + (r.nombre_cuenta or ''))

                fill  = fill_pad if es_padre else (fill_alt if idx % 2 == 0 else PatternFill())
                fnt   = font_pad if es_padre else font_leaf

                c_cod  = ws.cell(row=fila, column=1, value=r.codigo_completo or '')
                c_nom  = ws.cell(row=fila, column=2, value=nombre)
                c_val  = ws.cell(row=fila, column=3, value=m2(valor) if (es_padre and valor) or not es_padre else None)

                for c in (c_cod, c_nom, c_val):
                    c.fill  = fill
                    c.font  = fnt
                    c.border = borde

                c_cod.alignment = aln_left
                c_nom.alignment = aln_left
                c_val.alignment = aln_right
                if c_val.value is not None:
                    c_val.number_format = fmt_cop

                ws.row_dimensions[fila].height = 14
                fila += 1

            # ── Fila total ────────────────────────────────────────────────
            for col, val in enumerate([None, 'TOTAL PRESUPUESTO', float(total_general)], 1):
                c = ws.cell(row=fila, column=col, value=val)
                c.fill   = fill_total
                c.font   = font_total
                c.border = borde
                c.alignment = aln_right if col == 3 else aln_left
                if col == 3:
                    c.number_format = fmt_cop
            ws.row_dimensions[fila].height = 15

            # ── Anchos de columna ─────────────────────────────────────────
            ws.column_dimensions['A'].width = 26
            ws.column_dimensions['B'].width = 54
            ws.column_dimensions['C'].width = 20

        # ── Construir libro ───────────────────────────────────────────────
        wb = openpyxl.Workbook()
        wb.remove(wb.active)

        for tipo, titulo_hoja, titulo_col in [
            ('INGRESO', 'Presupuesto Ingresos', 'DETALLE'),
            ('GASTO',   'Presupuesto Gastos',   'DESCRIPCIÓN'),
        ]:
            rubros = list(
                RubroPresupuestal.objects.filter(
                    empresa=empresa,
                    vigencia=vigencia,
                    tipo_presupuesto=tipo,
                ).order_by('codigo_completo')
            )
            ws = wb.create_sheet(title=titulo_hoja)
            _poblar_hoja(ws, rubros, titulo_col)

        # ── Respuesta ─────────────────────────────────────────────────────
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)

        filename = f'presupuesto_{vigencia}_{empresa.nombre[:20].replace(" ", "_")}.xlsx'
        response = HttpResponse(
            buf.read(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    @action(detail=False, methods=['get'], url_path='generar-resolucion')
    def generar_resolucion(self, request):
        """
        GET /rubros/generar-resolucion/
        Genera la Resolución (Decreto/Acuerdo) de Liquidación del Presupuesto en PDF.

        Query params:
          vigencia             — Año fiscal (requerido)
          numero_resolucion    — Número del acto, ej: "001" (requerido)
          fecha                — Fecha ISO YYYY-MM-DD (requerido)
          acuerdo_referencia   — Texto referencia al Acuerdo del Concejo
          firmante_nombre      — Nombre del firmante
          firmante_cargo       — Cargo del firmante (opcional)
        """
        from datetime import date as _date
        from django.http import HttpResponse
        from apps.presupuestal.application.use_cases.rubros.generar_resolucion_use_case import (
            GenerarResolucionPresupuestalUseCase,
        )

        vigencia = request.query_params.get('vigencia')
        numero_resolucion = request.query_params.get('numero_resolucion', '001')
        fecha_str = request.query_params.get('fecha')
        acuerdo_referencia = request.query_params.get('acuerdo_referencia', '')
        firmante_nombre = request.query_params.get('firmante_nombre', '')
        firmante_cargo = request.query_params.get('firmante_cargo') or None

        if not vigencia:
            return Response({'error': 'El parámetro vigencia es requerido'}, status=status.HTTP_400_BAD_REQUEST)
        if not fecha_str:
            return Response({'error': 'El parámetro fecha es requerido'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            vigencia_int = int(vigencia)
        except ValueError:
            return Response({'error': 'vigencia debe ser un número entero'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            fecha = _date.fromisoformat(fecha_str)
        except ValueError:
            return Response({'error': 'fecha debe estar en formato YYYY-MM-DD'}, status=status.HTTP_400_BAD_REQUEST)

        if not hasattr(request.user, 'empresa') or not request.user.empresa:
            return Response({'error': 'Usuario no tiene empresa asignada'}, status=status.HTTP_400_BAD_REQUEST)

        use_case = GenerarResolucionPresupuestalUseCase(empresa=request.user.empresa)
        buf, filename = use_case.ejecutar(
            vigencia=vigencia_int,
            numero_resolucion=numero_resolucion,
            fecha=fecha,
            acuerdo_referencia=acuerdo_referencia,
            firmante_nombre=firmante_nombre,
            firmante_cargo=firmante_cargo,
        )

        response = HttpResponse(buf.read(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    @action(detail=True, methods=['patch'], url_path='bpin',
            permission_classes=[IsAuthenticated, HasPermiso('presupuesto.aprobar')])
    def bpin(self, request, pk=None):
        """PATCH /api/presupuestal/rubros/{id}/bpin/ — actualiza campos BPIN del rubro"""
        rubro = self.get_object()
        if not rubro.es_inversion:
            return Response(
                {'error': 'Solo se puede asignar BPIN a rubros de inversión (código 2.2.* o 23.*).'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        campos_permitidos = ['codigo_bpin', 'producto_meta', 'unidad_medida', 'meta_fisica']
        datos = {k: v for k, v in request.data.items() if k in campos_permitidos}
        for campo, valor in datos.items():
            setattr(rubro, campo, valor if valor != '' else None)
        rubro.save(update_fields=list(datos.keys()))
        return Response({
            'id': rubro.pk,
            'codigo_completo': rubro.codigo_completo,
            'nombre_cuenta': rubro.nombre_cuenta,
            'codigo_bpin': rubro.codigo_bpin,
            'producto_meta': rubro.producto_meta,
            'unidad_medida': rubro.unidad_medida,
            'meta_fisica': str(rubro.meta_fisica) if rubro.meta_fisica else None,
        }, status=status.HTTP_200_OK)
