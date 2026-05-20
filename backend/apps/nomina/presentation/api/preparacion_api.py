"""
API de Preparación de Nómina - Control de Pasos Previos
Implementa endpoints para gestión de preparación de nómina
"""
from apps.comun.utils.empresa_context import get_user_empresa
from apps.nomina.application.services.validacion_preparacion_service import (
    ResultadoValidacion,
    ValidacionPreparacionNominaService,
)
from apps.nomina.infrastructure.models.estado_preparacion import (
    EstadoPreparacionNomina,
    PasoPreparacion,
)
from apps.nomina.presentation.serializers.preparacion_serializers import (
    CompletarPasoSerializer,
    CrearEstadoPreparacionSerializer,
    EstadoPreparacionDetalladoSerializer,
    EstadoPreparacionSerializer,
)
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


class NominaPreparacionViewSet(viewsets.ViewSet):
    """
    API para gestión de preparación de nómina

    Controla los 3 pasos previos obligatorios antes de
    generar CDPs anuales y aprobar nómina mensual.
    """
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Obtiene queryset filtrado por empresa del usuario
        """
        empresa = get_user_empresa(self.request)
        if not empresa:
            return EstadoPreparacionNomina.objects.none()

        return EstadoPreparacionNomina.objects.filter(empresa=empresa)

    def get_serializer_class(self):
        """
        Selecciona serializer según acción
        """
        if self.action == 'list':
            return EstadoPreparacionDetalladoSerializer
        elif self.action == 'retrieve':
            return EstadoPreparacionDetalladoSerializer
        return EstadoPreparacionSerializer

    def get_serializer_context(self):
        """
        Agrega contexto con empresa_id
        """
        context = super().get_serializer_context()
        empresa = get_user_empresa(self.request)
        if empresa:
            context['empresa_id'] = empresa.id
        return context

    def list(self, request, *args, **kwargs):
        """
        Lista estados de preparación (filtrar por año)
        """
        queryset = self.get_queryset()

        # Filtro por año
        anio = request.query_params.get('anio')
        if anio:
            try:
                anio_int = int(anio)
                queryset = queryset.filter(anio=anio_int)
            except ValueError:
                return Response(
                    {'error': 'El parámetro anio debe ser un número entero'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        serializer = self.get_serializer_class()(queryset, many=True)
        return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        """
        Obtiene detalle de estado de preparación
        """
        instance = self.get_object()
        serializer = self.get_serializer_class()(instance)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def estado(self, request):
        """
        Consulta estado de preparación actual

        GET /api/nomina/preparacion/estado/?anio=2025

        Response:
        {
            "empresa_id": 1,
            "vigencia_id": 5,
            "anio": 2025,
            "porcentaje_completado": 66,
            "esta_preparada": false,
            "siguiente_paso": "PASO_3_RUBROS",
            "pasos": {
                "paso_1_beneficiarios": {"completado": true, "fecha": "2025-01-15"},
                "paso_2_parametros": {"completado": true, "fecha": "2025-01-16"},
                "paso_3_rubros": {"completado": false, "conceptos_vinculados": 5}
            },
            "puede_generar_cdps": false,
            "puede_aprobar_nomina": false
        }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Obtener año (vigencia activa por defecto, NUNCA año calendario)
        anio = request.query_params.get('anio')
        if not anio:
            from apps.comun.utils.empresa_context import get_vigencia_activa
            anio = get_vigencia_activa(request)
            if anio is None:
                from apps.comun.models import VigenciaFiscal
                vig = VigenciaFiscal.objects.filter(
                    empresa=empresa
                ).order_by('-anio').first()
                anio = vig.anio if vig else None
            if anio is None:
                return Response(
                    {'error': 'No hay vigencias fiscales configuradas para esta empresa'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        else:
            try:
                anio = int(anio)
            except ValueError:
                return Response(
                    {'error': 'El parámetro anio debe ser un número entero'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        # Buscar estado de preparación
        try:
            estado_preparacion = EstadoPreparacionNomina.objects.get(
                empresa=empresa,
                anio=anio
            )
        except EstadoPreparacionNomina.DoesNotExist:
            # Crear estado de preparación si no existe
            from apps.comun.models import VigenciaFiscal
            vigencia = VigenciaFiscal.objects.filter(
                empresa=empresa,
                anio=anio
            ).first()

            if not vigencia:
                return Response(
                    {'error': f'No existe vigencia fiscal para el año {anio}'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            estado_preparacion = EstadoPreparacionNomina.objects.create(
                empresa=empresa,
                vigencia=vigencia,
                anio=anio
            )

        serializer = EstadoPreparacionDetalladoSerializer(estado_preparacion)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def completar_paso(self, request):
        """
        Marca un paso como completado

        POST /api/nomina/preparacion/completar-paso/
        Body: {
            "paso": "PASO_1_BENEFICIARIOS",
            "observaciones": "Validación de empleados completada"
        }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = CompletarPasoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            estado_preparacion = EstadoPreparacionNomina.objects.get(
                empresa=empresa,
                anio=serializer.validated_data.get('anio')
            )
        except EstadoPreparacionNomina.DoesNotExist:
            return Response(
                {'error': 'No existe estado de preparación para el año especificado'},
                status=status.HTTP_404_NOT_FOUND
            )

        paso = serializer.validated_data.get('paso')
        observaciones = serializer.validated_data.get('observaciones', '')

        # Validar paso antes de completar
        service = ValidacionPreparacionNominaService(empresa.id)
        validacion = self._validar_paso(service, estado_preparacion, paso)

        if not validacion.valido:
            return Response(
                {'error': validacion.mensaje, 'detalles': validacion.detalles},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Completar paso
        estado_preparacion.completar_paso(paso, observaciones)

        return Response({
            'mensaje': f'Paso {paso} completado exitosamente',
            'porcentaje_completado': estado_preparacion.porcentaje_completado,
            'siguiente_paso': estado_preparacion.siguiente_paso,
            'puede_generar_cdps': estado_preparacion.puede_generar_cdps,
            'puede_aprobar_nomina': estado_preparacion.puede_aprobar_nomina,
        })

    @action(detail=False, methods=['post'])
    def crear_estado(self, request):
        """
        Crea estado de preparación para un año

        POST /api/nomina/preparacion/crear-estado/
        Body: {
            "anio": 2025
        }
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = CrearEstadoPreparacionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        from apps.comun.models import VigenciaFiscal
        vigencia = VigenciaFiscal.objects.filter(
            empresa=empresa,
            anio=serializer.validated_data.get('anio')
        ).first()

        if not vigencia:
            return Response(
                {'error': f'No existe vigencia fiscal para el año {serializer.validated_data.get("anio")}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Verificar si ya existe
        if EstadoPreparacionNomina.objects.filter(
            empresa=empresa,
            anio=serializer.validated_data.get('anio')
        ).exists():
            return Response(
                {'error': 'Ya existe estado de preparación para este año'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Crear estado de preparación
        estado_preparacion = EstadoPreparacionNomina.objects.create(
            empresa=empresa,
            vigencia=vigencia,
            anio=serializer.validated_data.get('anio')
        )

        response_serializer = EstadoPreparacionSerializer(estado_preparacion)
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['post'])
    def reiniciar(self, request):
        """
        Reinicia estado de preparación para un año

        POST /api/nomina/preparacion/reiniciar/?anio=2025
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        anio = request.query_params.get('anio')
        if not anio:
            from apps.comun.utils.empresa_context import get_vigencia_activa
            vigencia_anio = get_vigencia_activa(request)
            if vigencia_anio is None:
                return Response(
                    {'error': 'No se pudo determinar la vigencia activa. Envíe ?anio=XXXX'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            anio = vigencia_anio
        else:
            try:
                anio = int(anio)
            except ValueError:
                return Response(
                    {'error': 'El parámetro anio debe ser un número entero'},
                    status=status.HTTP_400_BAD_REQUEST
                )

        try:
            estado_preparacion = EstadoPreparacionNomina.objects.get(
                empresa=empresa,
                anio=anio
            )
            estado_preparacion.reiniciar()
            return Response({
                'mensaje': f'Estado de preparación reiniciado para el año {anio}',
                'reiniciado_por': request.user.username,
            })
        except EstadoPreparacionNomina.DoesNotExist:
            return Response(
                {'error': 'No existe estado de preparación para este año'},
                status=status.HTTP_404_NOT_FOUND
            )

    def _validar_paso(
        self,
        service: ValidacionPreparacionNominaService,
        estado_preparacion: EstadoPreparacionNomina,
        paso: str
    ) -> ResultadoValidacion:
        """
        Valida un paso de preparación

        Args:
            service: Servicio de validación
            estado_preparacion: Estado de preparación
            paso: Paso a validar

        Returns:
            ResultadoValidacion: Resultado de la validación
        """
        if paso == PasoPreparacion.PASO_1_BENEFICIARIOS:
            return service.validar_paso_1_beneficiarios(estado_preparacion.anio)
        elif paso == PasoPreparacion.PASO_2_PARAMETROS:
            return service.validar_paso_2_parametros(estado_preparacion.anio)
        elif paso == PasoPreparacion.PASO_3_RUBROS:
            return service.validar_paso_3_rubros(estado_preparacion.anio)
        else:
            return ResultadoValidacion(
                valido=False,
                mensaje=f'Paso no válido: {paso}',
                detalles={'paso': paso}
            )