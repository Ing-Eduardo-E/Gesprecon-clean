"""
ViewSets para API REST de Catálogos Presupuestales y Contables
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from django.db.models import Count, Q

from apps.presupuestal.presentation.serializers.catalogos_serializers import (
    CatalogoPresupuestalSerializer,
    CatalogoContableSerializer,
    CatalogoContraloriaSerializer,
    EstadisticasCatalogoSerializer,
)
from apps.presupuestal.infrastructure.models.catalogos_presupuestales import (
    CatalogoCCPETIngresos,
    CatalogoCCPETGastos,
    CatalogoEICEIngresos,
    CatalogoEICEGastos,
)
from apps.presupuestal.infrastructure.models.catalogos_contables import (
    CatalogoContable,
    CatalogoContraloria,
)


class CatalogoPagination(PageNumberPagination):
    """Paginación para catálogos"""
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 1000


class CatalogoPresupuestalViewSet(viewsets.ViewSet):
    """
    ViewSet para gestión de catálogos presupuestales (CCPET/EICE).
    
    Endpoints:
    - GET /catalogos-presupuestales/ - Listar catálogos
    - GET /catalogos-presupuestales/{id}/ - Detalle de un catálogo
    - GET /catalogos-presupuestales/estadisticas/ - Estadísticas
    """
    
    permission_classes = [IsAuthenticated]
    pagination_class = CatalogoPagination
    
    def _get_model_class(self, tipo_catalogo):
        """Determinar el modelo según el tipo de catálogo."""
        mapping = {
            'CCPET_INGRESOS': CatalogoCCPETIngresos,
            'CCPET_GASTOS': CatalogoCCPETGastos,
            'EICE_INGRESOS': CatalogoEICEIngresos,
            'EICE_GASTOS': CatalogoEICEGastos,
        }
        return mapping.get(tipo_catalogo)
    
    def list(self, request):
        """Listar catálogos presupuestales con filtros."""
        tipo_catalogo = request.query_params.get('tipo_catalogo')
        nivel = request.query_params.get('nivel')
        tipo = request.query_params.get('tipo')
        search = request.query_params.get('search')
        
        if not tipo_catalogo:
            return Response(
                {'error': 'Parámetro tipo_catalogo es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        model_class = self._get_model_class(tipo_catalogo)
        if not model_class:
            return Response(
                {'error': f'Tipo de catálogo inválido: {tipo_catalogo}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Construir queryset con filtros
        queryset = model_class.objects.all().order_by('codigo_completo')
        
        if nivel:
            queryset = queryset.filter(nivel=int(nivel))
        
        if tipo:
            queryset = queryset.filter(tipo=tipo)
        
        if search:
            queryset = queryset.filter(
                Q(codigo_completo__icontains=search) |
                Q(nombre_cuenta__icontains=search)
            )
        
        # Aplicar paginación solo si se especifica page_size
        page_size = request.query_params.get('page_size')
        
        if page_size:
            # Paginación activa
            paginator = self.pagination_class()
            page = paginator.paginate_queryset(queryset, request)
            
            if page is not None:
                serializer = CatalogoPresupuestalSerializer(page, many=True)
                return paginator.get_paginated_response(serializer.data)
        
        # Sin paginación - devolver todos los registros
        serializer = CatalogoPresupuestalSerializer(queryset, many=True)
        total_count = queryset.count()
        
        return Response({
            'count': total_count,
            'num_pages': 1,
            'current_page': 1,
            'results': serializer.data
        })
    
    def retrieve(self, request, pk=None):
        """Obtener detalle de un catálogo presupuestal."""
        tipo_catalogo = request.query_params.get('tipo_catalogo')
        
        if not tipo_catalogo:
            return Response(
                {'error': 'Parámetro tipo_catalogo es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        model_class = self._get_model_class(tipo_catalogo)
        if not model_class:
            return Response(
                {'error': f'Tipo de catálogo inválido: {tipo_catalogo}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            instance = model_class.objects.get(pk=pk)
            serializer = CatalogoPresupuestalSerializer(instance)
            return Response(serializer.data)
        except model_class.DoesNotExist:
            return Response(
                {'error': 'Catálogo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    def create(self, request):
        """Crear nuevo rubro en catálogo presupuestal."""
        tipo_catalogo = request.data.get('tipo_catalogo')
        
        if not tipo_catalogo:
            return Response(
                {'error': 'Parámetro tipo_catalogo es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        model_class = self._get_model_class(tipo_catalogo)
        if not model_class:
            return Response(
                {'error': f'Tipo de catálogo inválido: {tipo_catalogo}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = CatalogoPresupuestalSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'error': 'Datos inválidos', 'detalles': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verificar que el código no exista
        codigo = serializer.validated_data['codigo_completo']
        if model_class.objects.filter(codigo_completo=codigo).exists():
            return Response(
                {'error': f'Ya existe un rubro con el código {codigo}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Crear instancia
        instance = model_class.objects.create(**serializer.validated_data)
        response_serializer = CatalogoPresupuestalSerializer(instance)
        
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )
    
    def update(self, request, pk=None):
        """Actualizar rubro existente."""
        tipo_catalogo = request.query_params.get('tipo_catalogo') or request.data.get('tipo_catalogo')
        
        if not tipo_catalogo:
            return Response(
                {'error': 'Parámetro tipo_catalogo es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        model_class = self._get_model_class(tipo_catalogo)
        if not model_class:
            return Response(
                {'error': f'Tipo de catálogo inválido: {tipo_catalogo}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            instance = model_class.objects.get(pk=pk)
        except model_class.DoesNotExist:
            return Response(
                {'error': 'Catálogo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Solo permitir actualizar nombre_cuenta y tipo
        allowed_fields = ['nombre_cuenta', 'tipo']
        update_data = {k: v for k, v in request.data.items() if k in allowed_fields}
        
        if not update_data:
            return Response(
                {'error': 'No hay campos para actualizar'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validar cambio de tipo (no permitir A -> C si tiene hijos)
        if 'tipo' in update_data and instance.tipo == 'A' and update_data['tipo'] == 'C':
            # Verificar si tiene rubros hijos
            codigo_padre = instance.codigo_completo
            tiene_hijos = model_class.objects.filter(
                codigo_completo__startswith=codigo_padre + '.'
            ).exists()
            
            if tiene_hijos:
                return Response(
                    {'error': 'No se puede cambiar de Auxiliar a Cuenta Final porque tiene rubros hijos'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Actualizar campos
        for field, value in update_data.items():
            setattr(instance, field, value)
        
        instance.save()
        
        serializer = CatalogoPresupuestalSerializer(instance)
        return Response(serializer.data)
    
    def destroy(self, request, pk=None):
        """Eliminar rubro (soft delete)."""
        tipo_catalogo = request.query_params.get('tipo_catalogo')
        
        if not tipo_catalogo:
            return Response(
                {'error': 'Parámetro tipo_catalogo es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        model_class = self._get_model_class(tipo_catalogo)
        if not model_class:
            return Response(
                {'error': f'Tipo de catálogo inválido: {tipo_catalogo}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            instance = model_class.objects.get(pk=pk)
        except model_class.DoesNotExist:
            return Response(
                {'error': 'Catálogo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Verificar si tiene rubros hijos activos (soft delete check)
        if instance.tipo == 'A':
            codigo_padre = instance.codigo_completo
            tiene_hijos = model_class.objects.filter(
                codigo_completo__startswith=codigo_padre + '.'
            ).exists()
            
            if tiene_hijos:
                return Response(
                    {'error': 'No se puede eliminar porque tiene rubros hijos activos'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Eliminar (hard delete por ahora, puedes implementar soft delete si lo necesitas)
        instance.delete()
        
        return Response(
            {'mensaje': 'Rubro eliminado exitosamente'},
            status=status.HTTP_204_NO_CONTENT
        )
    
    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """Obtener estadísticas de un catálogo."""
        tipo_catalogo = request.query_params.get('tipo_catalogo')
        
        if not tipo_catalogo:
            return Response(
                {'error': 'Parámetro tipo_catalogo es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        model_class = self._get_model_class(tipo_catalogo)
        if not model_class:
            return Response(
                {'error': f'Tipo de catálogo inválido: {tipo_catalogo}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Calcular estadísticas
        total = model_class.objects.count()
        por_nivel = dict(
            model_class.objects.values('nivel')
            .annotate(count=Count('id'))
            .values_list('nivel', 'count')
        )
        por_tipo = dict(
            model_class.objects.values('tipo')
            .annotate(count=Count('id'))
            .values_list('tipo', 'count')
        )
        
        data = {
            'tipo_catalogo': tipo_catalogo,
            'total_rubros': total,
            'por_nivel': por_nivel,
            'cuentas_finales': por_tipo.get('C', 0),
            'cuentas_auxiliares': por_tipo.get('A', 0),
        }
        
        serializer = EstadisticasCatalogoSerializer(data)
        return Response(serializer.data)


class CatalogoContableViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para gestión de catálogos contables (Plan CGN).
    
    Endpoints:
    - GET /catalogos-contables/ - Listar cuentas contables
    - GET /catalogos-contables/{id}/ - Detalle de una cuenta
    - GET /catalogos-contables/autocompletado/ - Autocompletado por tipo presupuesto
    """
    
    queryset = CatalogoContable.objects.all().order_by('codigo')
    serializer_class = CatalogoContableSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CatalogoPagination
    
    def get_queryset(self):
        """Filtrar por tipo de entidad, clase, naturaleza y búsqueda."""
        queryset = super().get_queryset()
        
        tipo_entidad = self.request.query_params.get('tipo_entidad')
        clase = self.request.query_params.get('clase')
        naturaleza = self.request.query_params.get('naturaleza')
        search = self.request.query_params.get('search')
        
        if tipo_entidad:
            queryset = queryset.filter(tipo_entidad=tipo_entidad)
        
        if clase:
            queryset = queryset.filter(clase_contable=int(clase))
        
        if naturaleza:
            queryset = queryset.filter(naturaleza=naturaleza)
        
        if search:
            queryset = queryset.filter(
                Q(codigo__icontains=search) |
                Q(denominacion__icontains=search)
            )
        
        return queryset
    
    @action(detail=False, methods=['get'], url_path='autocompletado')
    def autocompletado(self, request):
        """
        Obtiene cuentas contables para autocompletado según el tipo de presupuesto y campo.
        
        Reglas de filtrado por clase de cuenta:
        - INGRESO + contabilidad_1 → Clase 13 (Cuentas por Cobrar - códigos que empiezan con "13")
        - INGRESO + contabilidad_2 → Clase 4 (Ingresos - códigos que empiezan con "4")
        - GASTO + contabilidad_1 → Clase 2 (Pasivos - códigos que empiezan con "2")
        - GASTO + contabilidad_2 → Clases 5 y 6 (Costos - códigos que empiezan con "5" o "6")
        
        Query params:
        - tipo_presupuesto: INGRESO o GASTO (requerido)
        - campo: contabilidad_1 o contabilidad_2 (requerido)
        - busqueda: Texto para filtrar por código o denominación (opcional)
        """
        tipo_presupuesto = request.query_params.get('tipo_presupuesto')
        campo = request.query_params.get('campo')
        busqueda = request.query_params.get('busqueda', '')
        
        # Validar parámetros
        if not tipo_presupuesto or not campo:
            return Response(
                {'error': 'Parámetros tipo_presupuesto y campo son requeridos'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if tipo_presupuesto not in ['INGRESO', 'GASTO']:
            return Response(
                {'error': 'tipo_presupuesto debe ser INGRESO o GASTO'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if campo not in ['contabilidad_1', 'contabilidad_2']:
            return Response(
                {'error': 'campo debe ser contabilidad_1 o contabilidad_2'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Obtener tipo de entidad del usuario logueado
            empresa = request.user.empresa
            tipo_entidad_str = 'PUBLICA' if empresa.tipo == 'PUBLICA' else 'EICE'
            
            # Construir filtro base
            query = CatalogoContable.objects.filter(tipo_entidad=tipo_entidad_str)
            
            # Aplicar filtros específicos según tipo de presupuesto y campo
            if tipo_presupuesto == 'INGRESO':
                if campo == 'contabilidad_1':
                    # Cuenta 13: Cuentas por Cobrar (código empieza con "13")
                    query = query.filter(codigo__startswith='13')
                else:  # contabilidad_2
                    # Cuenta 4: Ingresos (código empieza con "4")
                    query = query.filter(codigo__startswith='4')
            else:  # GASTO
                if campo == 'contabilidad_1':
                    # Cuenta 2: Pasivos (código empieza con "2")
                    query = query.filter(codigo__startswith='2')
                else:  # contabilidad_2
                    # Cuentas 5 y 6: Costos (código empieza con "5" o "6")
                    query = query.filter(Q(codigo__startswith='5') | Q(codigo__startswith='6'))
            
            # Aplicar búsqueda adicional si se proporciona
            if busqueda:
                query = query.filter(
                    Q(codigo__icontains=busqueda) | Q(denominacion__icontains=busqueda)
                )
            
            # Limitar resultados y ordenar
            cuentas = query.order_by('codigo')[:50]
            
            # Formatear respuesta
            resultado = [
                {
                    'codigo': cuenta.codigo,
                    'nombre': cuenta.denominacion,
                    'label': f'{cuenta.codigo} - {cuenta.denominacion}'
                }
                for cuenta in cuentas
            ]
            
            return Response(resultado)
            
        except Exception as e:
            return Response(
                {'error': f'Error al obtener cuentas: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CatalogoContraloriaViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para gestión de catálogos de contraloría.
    
    Endpoints:
    - GET /catalogos-contraloria/ - Listar prefijos
    - GET /catalogos-contraloria/{id}/ - Detalle de un prefijo
    - GET /catalogos-contraloria/autocompletado/ - Autocompletado por tipo presupuesto
    """
    
    queryset = CatalogoContraloria.objects.all().order_by('codigo')
    serializer_class = CatalogoContraloriaSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filtrar por tipo de presupuesto."""
        queryset = super().get_queryset()
        
        tipo_presupuesto = self.request.query_params.get('tipo_presupuesto')
        if tipo_presupuesto:
            queryset = queryset.filter(tipo_presupuesto=tipo_presupuesto)
        
        return queryset
    
    @action(detail=False, methods=['get'], url_path='autocompletado')
    def autocompletado(self, request):
        """
        Obtiene prefijos de contraloría para autocompletado según el tipo de presupuesto.
        
        Estos prefijos se usan para construir el código completo de contraloría:
        - INGRESO: código numérico (ej: 1011) + código del rubro → "1011.1.1.02.06.006.06"
        - GASTO: código alfanumérico (ej: A1) + código del rubro → "A1.2.1.1.01.03.068"
        """
        tipo_presupuesto = request.query_params.get('tipo_presupuesto')
        busqueda = request.query_params.get('busqueda', '')
        
        # Validar parámetros
        if not tipo_presupuesto:
            return Response(
                {'error': 'Parámetro tipo_presupuesto es requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if tipo_presupuesto not in ['INGRESO', 'GASTO']:
            return Response(
                {'error': 'tipo_presupuesto debe ser INGRESO o GASTO'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Filtrar prefijos de contraloría
            query = CatalogoContraloria.objects.filter(
                tipo_presupuesto=tipo_presupuesto
            )
            
            # Aplicar búsqueda si se proporciona
            if busqueda:
                query = query.filter(
                    Q(codigo__icontains=busqueda) | Q(nombre__icontains=busqueda)
                )
            
            # Limitar resultados y ordenar
            prefijos = query.order_by('codigo')[:50]
            
            # Formatear respuesta
            resultado = [
                {
                    'codigo': prefijo.codigo,
                    'nombre': prefijo.nombre,
                    'label': f'{prefijo.codigo} - {prefijo.nombre}'
                }
                for prefijo in prefijos
            ]
            
            return Response(resultado)
            
        except Exception as e:
            return Response(
                {'error': f'Error al obtener prefijos de contraloría: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
