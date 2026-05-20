"""
VIEWSETS: Módulo de Nómina
API REST completa para gestión de nómina colombiana.
"""
from datetime import date

from apps.beneficiarios.models import Beneficiario

# Utils
from apps.comun.utils.empresa_context import HasEmpresa, get_user_empresa
from apps.comun.utils.money import m2

# Use Cases
from apps.nomina.application.services.nomina_service import NominaService
from apps.nomina.infrastructure.models.catalogos import (
    ARL,
    EPS,
    BancoNomina,
    CajaCompensacion,
    FondoCesantias,
    FondoPension,
)
from apps.nomina.infrastructure.models.configuracion import ConfiguracionNomina

# Models
from apps.nomina.infrastructure.models.empleados import (
    Empleado,
    HistoricoCargo,
    HistoricoSalario,
)
from apps.nomina.infrastructure.models.nomina import (
    NominaEmpleado,
    PeriodoNomina,
)
from apps.nomina.infrastructure.models.novedades import (
    DeduccionFija,
    Embargo,
    Novedad,
    Prestamo,
)
from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
from apps.nomina.infrastructure.models.prestaciones import (
    ControlVacaciones,
    LiquidacionPrestaciones,
    SolicitudVacaciones,
)
from apps.nomina.infrastructure.models.retroactivos import (
    ReajustePrestaciones,
    SimulacionRetroactivo,
)

# Serializers
from apps.nomina.presentation.serializers import (
    AprobarNominaSerializer,
    AprobarNovedadSerializer,
    AprobarPrestamoSerializer,
    AprobarSimulacionSerializer,
    AprobarVacacionesSerializer,
    ARLSerializer,
    BancoNominaSerializer,
    BeneficiarioDisponibleSerializer,
    CajaCompensacionSerializer,
    CambioCargoSerializer,
    CambioSalarioSerializer,
    CerrarPeriodoSerializer,
    ConfiguracionNominaSerializer,
    ConfiguracionNominaUpdateSerializer,
    ControlVacacionesSerializer,
    # Dashboard
    DeduccionFijaCreateSerializer,
    DeduccionFijaSerializer,
    EmbargoCreateSerializer,
    EmbargoSerializer,
    EmpleadoCreateSerializer,
    EmpleadoDetailSerializer,
    # Empleados
    EmpleadoListSerializer,
    EmpleadoUpdateSerializer,
    EmpleadoVincularSerializer,
    # Catálogos
    EPSSerializer,
    FondoCesantiasSerializer,
    FondoPensionSerializer,
    LiquidacionPrestacionesCreateSerializer,
    LiquidacionPrestacionesDetailSerializer,
    # Prestaciones
    LiquidacionPrestacionesListSerializer,
    NominaEmpleadoDetailSerializer,
    NominaEmpleadoListSerializer,
    NovedadCreateSerializer,
    NovedadDetailSerializer,
    # Novedades
    NovedadListSerializer,
    ParametrosAnualesCreateSerializer,
    # Configuración
    ParametrosAnualesSerializer,
    PeriodoNominaCreateSerializer,
    PeriodoNominaDetailSerializer,
    # Nómina
    PeriodoNominaListSerializer,
    PrestamoCreateSerializer,
    PrestamoSerializer,
    RechazarNovedadSerializer,
    RechazarVacacionesSerializer,
    RetiroEmpleadoSerializer,
    RetroactivoPrestacionesSerializer,
    SimulacionRetroactivoCreateSerializer,
    SimulacionRetroactivoDetailSerializer,
    # Retroactivos
    SimulacionRetroactivoListSerializer,
    SolicitudVacacionesCreateSerializer,
    SolicitudVacacionesDetailSerializer,
    SolicitudVacacionesListSerializer,
)

# ========================================
# SERVICIOS DE INTEGRACIÓN PRESUPUESTAL
# ========================================
from apps.presupuestal.infrastructure.models import RegistroPresupuestal
from django.db import transaction
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response

# ===================================================================
# VIEWSET: Empleados
# ===================================================================

class EmpleadoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión completa de empleados.
    
    Endpoints:
    - GET /empleados/ - Lista empleados
    - POST /empleados/ - Crear empleado
    - GET /empleados/{id}/ - Detalle empleado
    - PUT /empleados/{id}/ - Actualizar empleado
    - DELETE /empleados/{id}/ - Eliminar empleado
    - POST /empleados/{id}/cambiar_salario/ - Cambiar salario
    - POST /empleados/{id}/cambiar_cargo/ - Cambiar cargo
    - POST /empleados/{id}/retirar/ - Retirar empleado
    - POST /empleados/{id}/reactivar/ - Reactivar empleado
    - GET /empleados/{id}/historico_salarios/ - Histórico de salarios
    - GET /empleados/{id}/historico_cargos/ - Histórico de cargos
    """
    permission_classes = [IsAuthenticated, HasEmpresa]
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        queryset = Empleado.objects.filter(empresa_id=empresa.id)
        
        # Filtros opcionales
        estado = self.request.query_params.get('estado')
        dependencia = self.request.query_params.get('dependencia')
        cargo = self.request.query_params.get('cargo')
        periodo_desde = self.request.query_params.get('periodo_desde')
        periodo_hasta = self.request.query_params.get('periodo_hasta')

        if periodo_desde:
            # Empleados que trabajaron durante el período indicado:
            # ingresaron antes de que terminara el período Y
            # (no tienen retiro O se retiraron después de que empezó el período)
            from datetime import date as _date

            from django.db.models import Q as _Q
            _desde = _date.fromisoformat(periodo_desde)
            _hasta = _date.fromisoformat(periodo_hasta) if periodo_hasta else _date.today()
            queryset = queryset.filter(fecha_ingreso__lte=_hasta).filter(
                _Q(fecha_retiro__isnull=True) | _Q(fecha_retiro__gte=_desde)
            )
        else:
            if estado:
                queryset = queryset.filter(estado=estado)
        if dependencia:
            queryset = queryset.filter(dependencia__icontains=dependencia)
        if cargo:
            queryset = queryset.filter(cargo__icontains=cargo)
        
        return queryset.select_related(
            'beneficiario',
            'eps',
            'fondo_pension',
            'fondo_cesantias',
            'caja_compensacion',
            'banco',
        ).order_by('codigo')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return EmpleadoListSerializer
        elif self.action == 'create':
            return EmpleadoCreateSerializer
        elif self.action in ('update', 'partial_update'):
            return EmpleadoUpdateSerializer
        return EmpleadoDetailSerializer

    def update(self, request, *args, **kwargs):
        """Actualiza el empleado y sus datos personales en el Beneficiario.
        Usa EmpleadoUpdateSerializer para validar/guardar y EmpleadoDetailSerializer
        para devolver la respuesta completa con el beneficiario anidado.
        """
        from apps.nomina.domain.services.eventos_nomina import (
            diff_observables_empleado,
            emitir_empleado_actualizado,
            snapshot_observables_empleado,
        )
        from apps.nomina.domain.services.validaciones_legales import (
            revalidacion_requerida,
            validar_empleado_legal_basico,
        )
        from django.core.exceptions import ValidationError as DjangoValidationError
        from rest_framework.exceptions import ValidationError as DRFValidationError

        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        snapshot_antes = snapshot_observables_empleado(instance)
        serializer = EmpleadoUpdateSerializer(
            instance, data=request.data, partial=partial
        )
        serializer.is_valid(raise_exception=True)
        updated = serializer.save()
        # F4.2: revalidación legal cuando cambian campos relevantes
        cambios_iniciales = diff_observables_empleado(
            snapshot_antes, snapshot_observables_empleado(updated)
        )
        if revalidacion_requerida(cambios_iniciales.keys()):
            try:
                validar_empleado_legal_basico(updated)
            except DjangoValidationError as exc:
                raise DRFValidationError(
                    {'validacion_legal': list(exc.messages)}
                ) from exc
        # Refrescar desde DB para que el beneficiario anidado refleje los cambios
        updated.refresh_from_db()
        if hasattr(updated, 'beneficiario'):
            updated.beneficiario.refresh_from_db()
        # F4.1: emisión stub de evento (no efecto real hasta F4.9).
        cambios = diff_observables_empleado(
            snapshot_antes, snapshot_observables_empleado(updated)
        )
        emitir_empleado_actualizado(updated, cambios)
        response_serializer = EmpleadoDetailSerializer(
            updated, context=self.get_serializer_context()
        )
        return Response(response_serializer.data)

    def perform_create(self, serializer):
        """Crea el empleado y emite stub del evento ``nomina.empleado.creado.v1``.

        F4.1: la emisión real al outbox se activa en F4.9. Aquí solo se loguea
        a nivel DEBUG para confirmar el cableado.
        F4.2: valida reglas legales básicas (CST, Ley 100, PILA) sobre el
        Empleado recién creado. Si una regla se viola, se elevará
        ValidationError dentro de la transacción del request.
        """
        from apps.nomina.domain.services.eventos_nomina import emitir_empleado_creado
        from apps.nomina.domain.services.validaciones_legales import (
            validar_empleado_legal_basico,
        )
        from django.core.exceptions import ValidationError as DjangoValidationError
        from rest_framework.exceptions import ValidationError as DRFValidationError
        empleado = serializer.save()
        try:
            validar_empleado_legal_basico(empleado)
        except DjangoValidationError as exc:
            empleado.delete()
            raise DRFValidationError({'validacion_legal': list(exc.messages)}) from exc
        emitir_empleado_creado(empleado)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        empresa = get_user_empresa(self.request)
        context['empresa_id'] = empresa.id if empresa else None
        return context
    
    @action(detail=True, methods=['post'])
    def cambiar_salario(self, request, pk=None):
        """Registra un cambio de salario para el empleado"""
        empleado = self.get_object()
        serializer = CambioSalarioSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        service = NominaService(empresa_id=get_user_empresa(request).id)
        resultado = service.registrar_cambio_salario(
            empleado_id=empleado.id,
            nuevo_salario=serializer.validated_data['nuevo_salario'],
            fecha_efectiva=serializer.validated_data['fecha_efectiva'],
            motivo=serializer.validated_data['motivo'],
        )
        
        return Response(resultado, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=['post'])
    def cambiar_cargo(self, request, pk=None):
        """Registra un cambio de cargo para el empleado"""
        empleado = self.get_object()
        serializer = CambioCargoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        service = NominaService(empresa_id=get_user_empresa(request).id)
        data = serializer.validated_data
        resultado = service.registrar_cambio_cargo(
            empleado_id=empleado.id,
            nuevo_cargo=data['nuevo_cargo'],
            fecha_efectiva=data['fecha_efectiva'],
            motivo=data.get('motivo', ''),
        )
        
        return Response(resultado, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=['post'])
    def retirar(self, request, pk=None):
        """Retira al empleado"""
        empleado = self.get_object()
        serializer = RetiroEmpleadoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        service = NominaService(empresa_id=get_user_empresa(request).id)
        resultado = service.retirar_empleado(
            empleado_id=empleado.id,
            **serializer.validated_data,
            usuario=request.user.username,
        )
        
        return Response(resultado, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=['post'])
    def reactivar(self, request, pk=None):
        """Reactiva un empleado retirado"""
        empleado = self.get_object()
        
        service = NominaService(empresa_id=get_user_empresa(request).id)
        resultado = service.reactivar_empleado(
            empleado_id=empleado.id,
            usuario=request.user.username,
        )
        
        return Response(resultado, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'])
    def disponibles(self, request):
        """
        Lista los Beneficiarios tipo=EMPLEADO o APRENDIZ de la empresa que aún
        no tienen un registro en nómina (pueden ser vinculados).
        GET /nomina/empleados/disponibles/
        Soporta ?search=<texto> para filtrar por nombre/documento.
        """
        empresa = get_user_empresa(request)

        # IDs de beneficiarios ya vinculados a nómina
        ya_vinculados = Empleado.objects.filter(
            empresa_id=empresa.id
        ).values_list('beneficiario_id', flat=True)

        qs = Beneficiario.objects.filter(
            empresa_id=empresa.id,
            tipo_beneficiario__in=['EMPLEADO', 'APRENDIZ'],
        ).exclude(id__in=ya_vinculados).order_by('primer_apellido', 'primer_nombre')

        search = request.query_params.get('search', '').strip()
        if search:
            from django.db.models import Q
            qs = qs.filter(
                Q(primer_nombre__icontains=search)
                | Q(primer_apellido__icontains=search)
                | Q(segundo_apellido__icontains=search)
                | Q(numero_identificacion__icontains=search)
            )

        serializer = BeneficiarioDisponibleSerializer(qs, many=True)
        return Response({'results': serializer.data, 'count': qs.count()})

    @action(detail=False, methods=['post'])
    def vincular(self, request):
        """
        Vincula un Beneficiario existente (tipo=EMPLEADO) a nómina:
        crea el registro Empleado con los datos laborales enviados.
        POST /nomina/empleados/vincular/
        """
        empresa = get_user_empresa(request)
        serializer = EmpleadoVincularSerializer(
            data=request.data,
            context={'empresa_id': empresa.id, 'request': request},
        )
        serializer.is_valid(raise_exception=True)
        empleado = serializer.save()
        return Response(
            EmpleadoDetailSerializer(empleado).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['get'])
    def historico_salarios(self, request, pk=None):
        """Obtiene el histórico de salarios del empleado"""
        empleado = self.get_object()
        historico = HistoricoSalario.objects.filter(
            empleado=empleado
        ).order_by('-fecha_cambio')
        
        from apps.nomina.presentation.serializers import HistoricoSalarioSerializer
        serializer = HistoricoSalarioSerializer(historico, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def historico_cargos(self, request, pk=None):
        """Obtiene el histórico de cargos del empleado"""
        empleado = self.get_object()
        historico = HistoricoCargo.objects.filter(
            empleado=empleado
        ).order_by('-fecha_cambio')
        
        from apps.nomina.presentation.serializers import HistoricoCargoSerializer
        serializer = HistoricoCargoSerializer(historico, many=True)
        return Response(serializer.data)


# ===================================================================
# VIEWSET: Períodos de Nómina
# ===================================================================

class PeriodoNominaViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de períodos de nómina.
    
    Endpoints:
    - GET /periodos/ - Lista períodos
    - POST /periodos/ - Crear período
    - GET /periodos/{id}/ - Detalle período
    - POST /periodos/{id}/calcular/ - Calcular nómina del período
    - POST /periodos/{id}/aprobar/ - Aprobar nómina
    - POST /periodos/{id}/cerrar/ - Cerrar período
    - POST /periodos/{id}/reabrir/ - Reabrir período
    - GET /periodos/{id}/resumen/ - Resumen del período
    - GET /periodos/{id}/nominas/ - Nóminas del período
    """
    permission_classes = [IsAuthenticated, HasEmpresa]
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        if not empresa:
            return PeriodoNomina.objects.none()
        queryset = PeriodoNomina.objects.filter(empresa_id=empresa.id)
        
        # Filtros opcionales
        anio = self.request.query_params.get('anio')
        mes = self.request.query_params.get('mes')
        estado = self.request.query_params.get('estado')
        tipo = self.request.query_params.get('tipo')
        
        if anio:
            queryset = queryset.filter(anio=anio)
        if mes:
            queryset = queryset.filter(mes=mes)
        if estado:
            queryset = queryset.filter(estado=estado)
        if tipo:
            queryset = queryset.filter(tipo_periodo=tipo)

        con_advertencias = self.request.query_params.get('con_advertencias')
        if con_advertencias and con_advertencias.lower() == 'true':
            queryset = queryset.exclude(advertencias_cierre=[])

        # N+1 fix: precargar FKs accedidas en serializer (rp_global/op_nomina/pp_nomina)
        queryset = queryset.select_related(
            'empresa', 'rp_global', 'op_nomina', 'pp_nomina',
        )

        return queryset.order_by('-anio', '-mes')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return PeriodoNominaListSerializer
        elif self.action == 'create':
            return PeriodoNominaCreateSerializer
        return PeriodoNominaDetailSerializer
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        empresa = get_user_empresa(self.request)
        context['empresa_id'] = empresa.id if empresa else None
        return context
    
    def perform_create(self, serializer):
        empresa = get_user_empresa(self.request)
        if not empresa:
            from rest_framework.exceptions import ValidationError
            raise ValidationError('El usuario no tiene una empresa asignada.')
        data = serializer.validated_data

        # Generar código único del período
        sufijos = {
            'mensual': 'M', 'primera_quincena': 'Q1', 'segunda_quincena': 'Q2',
            'prima_servicios': 'PS', 'prima_navidad': 'PN', 'cesantias': 'CES',
            'intereses_cesantias': 'IC', 'liquidacion': 'LIQ', 'vacaciones': 'VAC',
        }
        sufijo = sufijos.get(data['tipo_periodo'], data['tipo_periodo'].upper()[:4])
        codigo = f"{data['anio']}-{data['mes']:02d}-{sufijo}"

        serializer.save(empresa_id=empresa.id, codigo=codigo)
    
    @action(detail=True, methods=['post'])
    def calcular(self, request, pk=None):
        """Calcula la nómina del período.

        Acepta en el body:
          - recalcular (bool): si es True, recalcula un periodo ya calculado.

        La fecha de expedición para los documentos presupuestales (CDP/RP)
        se toma de ``periodo.fecha_expedicion_documentos``, que se establece
        al crear el período.  Si no fue especificada, se usa la fecha de
        inicio del período como fallback.
        """
        periodo = self.get_object()
        recalcular = request.data.get('recalcular', False)

        service = NominaService(
            empresa_id=get_user_empresa(request).id,
            usuario_id=getattr(request.user, 'id', None),
        )
        try:
            if recalcular:
                resultado = service.recalcular_periodo(periodo_id=periodo.id)
            else:
                resultado = service.calcular_nomina(
                    periodo_id=periodo.id,
                )
        except Exception as e:
            import logging
            import traceback as _tb
            logging.getLogger(__name__).error('Error calculando nómina:\n' + _tb.format_exc())
            return Response({'error': str(e), 'detalle': _tb.format_exc()}, status=status.HTTP_400_BAD_REQUEST)

        # Convertir dataclass/objeto a dict serializable por DRF
        from dataclasses import asdict, is_dataclass
        if is_dataclass(resultado):
            data = asdict(resultado)
        elif hasattr(resultado, '__dict__'):
            data = resultado.__dict__
        else:
            data = resultado
        # Convertir Decimal a float para evitar error de serialización JSON
        import json
        data = json.loads(json.dumps(data, default=lambda o: float(o) if hasattr(o, '__float__') else str(o)))
        return Response(data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def aprobar(self, request, pk=None):
        """
        Aprueba la nómina del período.

        Genera automáticamente OP y PP presupuestales a partir de los RPs
        creados al calcular la nómina. Si no hay RPs, se aprueba sin documentos.

        Parámetros:
        - fecha_expedicion_op_pp: Fecha de expedición para OP y PP (opcional)
        - observaciones: Observaciones de la aprobación (opcional)
        """
        periodo = self.get_object()

        # Validar y obtener fecha de expedición para OP y PP
        serializer = AprobarNominaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        fecha_expedicion_op_pp = serializer.validated_data.get('fecha_expedicion_op_pp')
        planilla_pago_diferido = serializer.validated_data.get('planilla_pago_diferido', False)
        fecha_pago_planilla = serializer.validated_data.get('fecha_pago_planilla')

        # Validar que la fecha esté dentro de la vigencia del periodo
        if fecha_expedicion_op_pp:
            if fecha_expedicion_op_pp.year != periodo.anio:
                from rest_framework.exceptions import ValidationError
                raise ValidationError(
                    f'La fecha de expedición debe pertenecer a la vigencia {periodo.anio}. '
                    f'Se ingresó una fecha del año {fecha_expedicion_op_pp.year}.'
                )
            if fecha_expedicion_op_pp < periodo.fecha_inicio or fecha_expedicion_op_pp > periodo.fecha_fin:
                from rest_framework.exceptions import ValidationError
                raise ValidationError(
                    f'La fecha de expedición debe estar entre '
                    f'{periodo.fecha_inicio} y {periodo.fecha_fin}.'
                )

            # Validar que la fecha sea día hábil (no festivo, no fin de semana)
            from apps.configuracion.views import FestivoViewSet
            festivo_viewset = FestivoViewSet()
            festivo_viewset.request = request
            festivo_viewset.format_kwarg = None

            info_fecha = festivo_viewset._obtener_info_fecha(fecha_expedicion_op_pp)
            if not info_fecha.get('es_dia_habil', False):
                from rest_framework.exceptions import ValidationError
                _MESES = {
                    1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril',
                    5: 'mayo', 6: 'junio', 7: 'julio', 8: 'agosto',
                    9: 'septiembre', 10: 'octubre', 11: 'noviembre', 12: 'diciembre',
                }
                nombre_mes = _MESES.get(fecha_expedicion_op_pp.month, '')
                error_msg = (
                    f'La fecha de expedición debe ser un día hábil. '
                    f'{fecha_expedicion_op_pp.day} de {nombre_mes} es '
                )
                if info_fecha.get('es_fin_de_semana', False):
                    error_msg += f'{info_fecha["dia_semana"]} (fin de semana).'
                elif info_fecha.get('es_festivo', False):
                    nombre_festivo = info_fecha.get('nombre_festivo', '')
                    error_msg += f'festivo: {nombre_festivo}.' if nombre_festivo else 'festivo.'
                else:
                    error_msg += 'no hábil.'

                # Sugerir siguiente día hábil
                siguiente_habil = festivo_viewset._siguiente_dia_habil(fecha_expedicion_op_pp)
                error_msg += f' Fecha sugerida: {siguiente_habil.strftime("%Y-%m-%d")}'

                raise ValidationError(error_msg)

        # Aprobar el período (cambia estado, NO genera documentos presupuestales)
        service = NominaService(
            empresa_id=get_user_empresa(request).id,
            usuario_id=getattr(request.user, 'id', None),
        )
        try:
            resultado_aprobacion = service.aprobar_periodo(periodo_id=periodo.id)
        except Exception as e:
            import logging
            import traceback as _tb
            logging.getLogger(__name__).error('Error aprobando nómina:\n' + _tb.format_exc())
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        # Convertir resultado a dict serializable
        import json
        from dataclasses import asdict, is_dataclass
        if is_dataclass(resultado_aprobacion):
            resultado = asdict(resultado_aprobacion)
        elif hasattr(resultado_aprobacion, '__dict__'):
            resultado = resultado_aprobacion.__dict__
        elif isinstance(resultado_aprobacion, dict):
            resultado = resultado_aprobacion
        else:
            resultado = {'estado': 'aprobado'}
        resultado = json.loads(json.dumps(resultado, default=lambda o: float(o) if hasattr(o, '__float__') else str(o)))

        # Generar documentos presupuestales y contables (OP + PP + CE + PILA)
        advertencias_presupuestal = []
        try:
            from apps.nomina.application.services.integracion_presupuestal_service import (
                IntegracionPresupuestalNominaService,
            )
            periodo.refresh_from_db()

            # Verificar que haya RPs y no haya OPs previas
            rps_activos = RegistroPresupuestal.objects.filter(
                periodo_nomina=periodo,
            ).exclude(estado='ANULADO').exists()

            if rps_activos and not periodo.op_nomina_id:
                servicio_presupuestal = IntegracionPresupuestalNominaService()
                resultado_post = servicio_presupuestal.orquestar_post_aprobacion(
                    periodo, request.user,
                    fecha_expedicion=fecha_expedicion_op_pp,
                    planilla_pago_diferido=planilla_pago_diferido,
                )
                advertencias_presupuestal = resultado_post.get('advertencias', [])

                # Persisitir opción de planilla diferida y fecha prevista en el período
                campos_actualizar = []
                if planilla_pago_diferido != periodo.planilla_pago_diferido:
                    periodo.planilla_pago_diferido = planilla_pago_diferido
                    campos_actualizar.append('planilla_pago_diferido')
                if fecha_pago_planilla and periodo.fecha_pago_planilla != fecha_pago_planilla:
                    periodo.fecha_pago_planilla = fecha_pago_planilla
                    campos_actualizar.append('fecha_pago_planilla')
                if campos_actualizar:
                    periodo.save(update_fields=campos_actualizar)

                resultado_op_pp = resultado_post.get('resultado_op_pp')
                if resultado_op_pp:
                    if resultado_op_pp.ops:
                        resultado['ops_presupuestales'] = [
                            op.numero_op for op in resultado_op_pp.ops
                        ]
                    if resultado_op_pp.pps:
                        resultado['pps_presupuestales'] = [
                            pp.numero_pp for pp in resultado_op_pp.pps
                        ]

                if resultado_post.get('comprobante_egreso'):
                    resultado['comprobante_egreso'] = resultado_post['comprobante_egreso'].numero
                if resultado_post.get('comprobante_pila'):
                    resultado['comprobante_pila'] = resultado_post['comprobante_pila'].id
                # Informar al frontend si la planilla queda pendiente de pago
                resultado['planilla_pago_diferido'] = planilla_pago_diferido
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(
                'No se pudieron generar documentos presupuestales/contables: %s', e
            )
            advertencias_presupuestal.append(f'No se generaron documentos: {str(e)}')

        if advertencias_presupuestal:
            resultado['advertencias_presupuestal'] = advertencias_presupuestal

        return Response(resultado, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], url_path='pagar-planilla')
    def pagar_planilla(self, request, pk=None):
        """
        Registra el pago efectivo de la planilla PILA cuando el pago fue diferido.

        Solo es válido cuando el período tiene planilla_pago_diferido=True
        y el ComprobantePagoPILA está en estado LIQUIDADO.

        Body:
            fecha_pago (date, required): Fecha en que se realizó el pago ante el operador PILA.
            numero_planilla (str, optional): Número de referencia de la planilla transmitida.
            observaciones (str, optional): Observaciones del pago.
        """
        from apps.contabilidad.infrastructure.models import ComprobantePagoPILA, EstadoPILA
        from apps.nomina.infrastructure.models.rp_planilla_pila import RPPlanillaPILA
        from apps.nomina.presentation.serializers import PagarPlanillaPILASerializer

        periodo = self.get_object()

        if not periodo.planilla_pago_diferido:
            return Response(
                {'error': 'Este período no tiene planilla PILA en modo diferido.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = PagarPlanillaPILASerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        fecha_pago = serializer.validated_data['fecha_pago']
        numero_planilla = serializer.validated_data.get('numero_planilla', '')

        # Buscar el comprobante PILA pendiente
        comprobante_pila = ComprobantePagoPILA.objects.filter(
            periodo_nomina=periodo,
            empresa=periodo.empresa,
        ).exclude(estado=EstadoPILA.ANULADO).first()

        if not comprobante_pila:
            return Response(
                {'error': 'No se encontró comprobante PILA para este período.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if comprobante_pila.estado == EstadoPILA.PAGADO:
            return Response(
                {'error': 'La planilla PILA ya fue registrada como pagada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Vincular el PP de PILA si aún no está vinculado
        if not comprobante_pila.pago_presupuestal_id:
            from apps.presupuestal.infrastructure.models import (
                RegistroPresupuestal,
                TipoContratoRP,
            )
            rp_pila = RegistroPresupuestal.objects.filter(
                periodo_nomina=periodo,
                empresa=periodo.empresa,
                tipo_contrato=TipoContratoRP.SEGURIDAD_SOCIAL,
            ).exclude(estado='ANULADO').first()
            pp_pila = None
            if rp_pila:
                op_pila = rp_pila.obligaciones.exclude(estado='ANULADO').first()
                if op_pila:
                    pp_pila = op_pila.pagos.exclude(estado='ANULADO').first()
            if pp_pila:
                comprobante_pila.pago_presupuestal = pp_pila

        # Actualizar comprobante PILA
        comprobante_pila.fecha_pago = fecha_pago
        comprobante_pila.estado = EstadoPILA.PAGADO
        if numero_planilla:
            comprobante_pila.numero_planilla = numero_planilla
        comprobante_pila.save(update_fields=['fecha_pago', 'estado', 'numero_planilla', 'pago_presupuestal'])

        # Actualizar RPPlanillaPILA del período
        rp_update_kwargs: dict = {'fecha_pago': fecha_pago, 'estado': 'PAGADO'}
        if numero_planilla:
            rp_update_kwargs['numero_planilla_pila'] = numero_planilla
        RPPlanillaPILA.objects.filter(
            periodo_nomina=periodo,
            empresa=periodo.empresa,
        ).exclude(estado='ANULADO').update(**rp_update_kwargs)

        # Actualizar el período
        periodo.fecha_pago_planilla = fecha_pago
        periodo.save(update_fields=['fecha_pago_planilla'])

        return Response(
            {
                'mensaje': 'Planilla PILA registrada como pagada correctamente.',
                'comprobante_pila': comprobante_pila.id,
                'fecha_pago': str(fecha_pago),
                'numero_planilla': numero_planilla,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=['post'])
    def cerrar(self, request, pk=None):
        """Cierra el período de nómina"""
        serializer = CerrarPeriodoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        observaciones = serializer.validated_data.get('observaciones', '')

        periodo = self.get_object()

        service = NominaService(
            empresa_id=get_user_empresa(request).id,
            usuario_id=getattr(request.user, 'id', None),
        )
        try:
            resultado = service.cerrar_periodo(periodo_id=periodo.id, observaciones=observaciones)
        except Exception as e:
            import logging
            import traceback as _tb
            logging.getLogger(__name__).error('Error cerrando período:\n' + _tb.format_exc())
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        if hasattr(resultado, 'pk'):
            resultado = self.get_serializer(resultado).data
        return Response(resultado, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def reabrir(self, request, pk=None):
        """Reabre un período aprobado/cerrado anulando documentos presupuestales."""
        periodo = self.get_object()

        try:
            from apps.nomina.application.use_cases import ReabrirPeriodoUseCase
            resultado = ReabrirPeriodoUseCase(
                periodo_id=periodo.id,
                usuario_id=getattr(request.user, 'id', None),
            ).ejecutar()
        except Exception as e:
            import logging
            import traceback as _tb
            logging.getLogger(__name__).error('Error reabriendo período:\n' + _tb.format_exc())
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(resultado)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'])
    def resumen(self, request, pk=None):
        """Obtiene el resumen del período"""
        periodo = self.get_object()
        nominas = NominaEmpleado.objects.filter(periodo=periodo)

        resumen = {
            'periodo_id': periodo.id,
            'codigo': periodo.codigo,
            'estado': periodo.estado,
            'total_empleados': nominas.count(),
            'total_devengados': m2(sum(n.total_devengados or 0 for n in nominas)),
            'total_deducciones': m2(sum(n.total_deducciones or 0 for n in nominas)),
            'neto_pagar': m2(sum(n.neto_pagar or 0 for n in nominas)),
        }
        return Response(resumen, status=status.HTTP_200_OK)
    
    @action(detail=True, methods=['get'])
    def nominas(self, request, pk=None):
        """Lista las nóminas de empleados del período"""
        periodo = self.get_object()
        nominas = NominaEmpleado.objects.filter(periodo=periodo)
        
        # Filtros opcionales
        estado = request.query_params.get('estado')
        if estado:
            nominas = nominas.filter(estado=estado)
        
        serializer = NominaEmpleadoListSerializer(nominas, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='documentos-presupuestales')
    def documentos_presupuestales(self, request, pk=None):
        """
        [OBSOLETO] Antes informaba de los CDPs/RPs generados en cálculo.
        Ahora el proceso usa un RP Global y se efectúa al Aprobar, no al Calcular.
        """
        periodo = self.get_object()
        
        resultado = {
            'periodo_id': periodo.id,
            'periodo_codigo': periodo.codigo,
            'periodo_estado': periodo.estado,
            'documentos_existentes': None,
            'requiere_modal': False,
            'motivo_requiere_fecha': None,
        }
        return Response(resultado, status=status.HTTP_200_OK)

    # ──────────────────────────────────────────────────────────────────────────
    # CONFIRMAR PAGO DE NÓMINA (manual — tesorero)
    # POST /nomina/periodos/{id}/confirmar-pago/
    # ──────────────────────────────────────────────────────────────────────────
    @action(detail=True, methods=['post'], url_path='confirmar-pago')
    def confirmar_pago(self, request, pk=None):
        """
        El tesorero confirma que la transferencia/cheques fueron ejecutados.

        Confirma todos los PP en estado ELABORADO del período (ELABORADO → PAGADO).
        Genera los Comprobantes de Egreso INMUTABLES con snapshot completo.

        Body JSON (opcional):
          - fecha_pago (str YYYY-MM-DD): fecha efectiva del pago. Default: hoy.
          - medio_pago (str): medio de pago. Default: TRANSFERENCIA.
          - numero_comprobante (str): referencia bancaria / número de cheque global.
          - observaciones (str): notas del tesorero.
        """
        from apps.presupuestal.infrastructure.models import EstadoPP, PagoPresupuestal
        from django.utils.timezone import now

        periodo = self.get_object()
        empresa = get_user_empresa(request)

        if periodo.estado not in ('aprobado', 'cerrado'):
            return Response(
                {'error': 'Solo se pueden confirmar pagos de períodos aprobados o cerrados.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Parámetros opcionales del body
        fecha_pago_raw = request.data.get('fecha_pago')
        medio_pago_raw = request.data.get('medio_pago', 'TRANSFERENCIA')
        numero_comprobante = request.data.get('numero_comprobante', '')
        observaciones = request.data.get('observaciones', '')

        # Validar medio_pago contra los valores permitidos
        from apps.presupuestal.infrastructure.models.pagos.pago_model import MedioPago
        medios_validos = [m.value for m in MedioPago]
        if medio_pago_raw not in medios_validos:
            return Response(
                {'error': f'Medio de pago inválido: {medio_pago_raw}. Opciones: {medios_validos}'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        medio_pago = medio_pago_raw

        if fecha_pago_raw:
            try:
                from datetime import date as _date
                fecha_pago = _date.fromisoformat(fecha_pago_raw)
            except ValueError:
                return Response(
                    {'error': f'Formato de fecha inválido: {fecha_pago_raw}. Use YYYY-MM-DD.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            fecha_pago = now().date()

        import logging as _logging
        _logger = _logging.getLogger(__name__)

        # La ruta de join PP → OP → RP → PeriodoNomina
        pps_elaborados = PagoPresupuestal.objects.filter(
            empresa=empresa,
            op__rp__periodo_nomina=periodo,
            estado=EstadoPP.ELABORADO,
        )

        if not pps_elaborados.exists():
            # Verificar si ya todos están pagados
            pps_pagados = PagoPresupuestal.objects.filter(
                empresa=empresa,
                op__rp__periodo_nomina=periodo,
                estado=EstadoPP.PAGADO,
            )
            if pps_pagados.exists():
                return Response(
                    {
                        'confirmados': [],
                        'errores': [],
                        'fecha_pago': str(now().date()),
                        'mensaje': 'Todos los pagos presupuestales ya fueron confirmados.',
                    },
                    status=status.HTTP_200_OK,
                )

            # Verificar si existen RPs para dar un mensaje más específico
            from apps.presupuestal.infrastructure.models import RegistroPresupuestal
            tiene_rps = RegistroPresupuestal.objects.filter(
                periodo_nomina=periodo,
            ).exclude(estado='ANULADO').exists()

            if not tiene_rps:
                return Response(
                    {
                        'error': (
                            'No se encontraron documentos presupuestales (CDP/RP) para este período. '
                            'Esto puede deberse a saldo insuficiente en los rubros presupuestales. '
                            'Verifique los saldos en Presupuestal → Rubros y recalcule la nómina.'
                        ),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            return Response(
                {
                    'error': (
                        'No hay pagos presupuestales (PP) en estado ELABORADO para este período. '
                        'Reabra el periodo y vuelva a aprobar para regenerar los documentos OP y PP.'
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        errores = []
        confirmados = []

        with transaction.atomic():
            for pp in pps_elaborados:
                # Actualizar campos opcionales antes de confirmar
                if numero_comprobante:
                    pp.numero_comprobante_pago = numero_comprobante
                if observaciones:
                    pp.observaciones = observaciones
                pp.medio_pago = medio_pago
                pp.fecha_expedicion = fecha_pago
                pp.save(update_fields=['numero_comprobante_pago', 'observaciones', 'medio_pago', 'fecha_expedicion'])
                try:
                    pp.confirmar_pago(request.user)
                    confirmados.append(pp.numero_pp)
                except Exception as exc:
                    errores.append(f'PP {pp.numero_pp}: {exc}')
                    _logger.warning('Error confirmando PP %s: %s', pp.numero_pp, exc)

            # ── GENERAR COMPROBANTES DE EGRESO INMUTABLES ──
            # Solo si todos los PPs se confirmaron sin errores
            if confirmados and not errores:
                try:
                    self._generar_comprobantes_inmutables(
                        periodo=periodo,
                        empresa=empresa,
                        fecha_pago=fecha_pago,
                        usuario=request.user,
                    )
                except Exception as exc:
                    _logger.error(
                        'Error generando comprobantes inmutables para %s: %s',
                        periodo.codigo, exc, exc_info=True,
                    )
                    errores.append(f'Error generando comprobantes de egreso: {exc}')

        # Si todos los PPs se confirmaron sin errores, marcar el período como PAGADO
        if confirmados and not errores and periodo.estado == 'aprobado':
            from apps.nomina.application.use_cases.periodos_use_cases import MarcarPagadoUseCase
            try:
                MarcarPagadoUseCase(
                    periodo_id=periodo.pk,
                    fecha_pago=fecha_pago,
                    usuario_id=request.user.pk,
                ).ejecutar()
                periodo.refresh_from_db(fields=['estado'])
            except Exception as exc:
                _logger.warning('No se pudo marcar período %s como pagado: %s', periodo.codigo, exc)

        return Response({
            'confirmados': confirmados,
            'errores': errores,
            'fecha_pago': str(fecha_pago),
            'estado_periodo': periodo.estado,
            'mensaje': (
                f'{len(confirmados)} pago(s) confirmado(s) correctamente.'
                + (f' {len(errores)} error(es).' if errores else '')
            ),
        }, status=status.HTTP_200_OK)

    def _generar_comprobantes_inmutables(self, periodo, empresa, fecha_pago, usuario):
        """
        Genera los comprobantes de egreso INMUTABLES al confirmar pago.

        Crea N+1 registros ComprobanteEgresoNomina:
        - N individuales (uno por empleado, rubros TP1)
        - 1 planilla PILA (rubros TP2 + deducciones SS)

        Cada registro contiene:
        - datos_comprobante: JSON snapshot completo (inmutable)
        - firmantes_registrados: quién firmó, registrado para siempre
        - creado_por: quién generó el comprobante
        - fecha: la fecha de pago confirmada en el modal
        """
        import logging

        from apps.contabilidad.infrastructure.models import (
            ComprobanteEgresoNomina,
            EstadoEgresoNomina,
            FirmanteComprobanteEgreso,
            TipoComprobanteEgreso,
        )
        from django.db.models import Max
        logger = logging.getLogger(__name__)

        # Si ya existen comprobantes inmutables, no regenerar
        existentes = ComprobanteEgresoNomina.objects.filter(
            periodo_nomina=periodo,
            generado=True,
        )
        if existentes.exists():
            logger.info(
                'Comprobantes inmutables ya existen para %s (%d registros)',
                periodo.codigo, existentes.count(),
            )
            return

        # Eliminar CEs provisionales (no inmutables) del fase de aprobación
        ComprobanteEgresoNomina.objects.filter(
            periodo_nomina=periodo,
            generado=False,
        ).delete()

        # Datos de la entidad (se congela en el snapshot)
        entidad = {
            'razon_social': empresa.razon_social or empresa.nombre,
            'nit': empresa.nit,
            'direccion': empresa.direccion or '',
            'telefono': empresa.telefono or '',
            'codigo_postal': getattr(empresa, 'codigo_postal', None),
            'logotipo_url': getattr(empresa, 'logotipo_url', None),
        }

        # Firmantes actuales (se congelan para siempre)
        firmantes = self._obtener_firmantes(empresa)

        # Generar datos de comprobantes usando la fecha del pago confirmado
        fecha_str = fecha_pago.strftime('%Y-%m-%d')
        comprobantes_data = self._comprobantes_nomina(
            periodo, empresa, entidad, firmantes,
            fecha_override=fecha_str,
        )

        # Obtener siguiente número de CE
        ultimo_numero = ComprobanteEgresoNomina.objects.filter(
            empresa=empresa,
        ).aggregate(Max('numero'))['numero__max'] or 0

        # Crear registros inmutables
        for idx, data in enumerate(comprobantes_data):
            numero = ultimo_numero + idx + 1
            tipo_ce = data.get('tipo_comprobante', 'empleado')

            if tipo_ce == 'planilla':
                tipo = TipoComprobanteEgreso.PLANILLA
                empleado_id = None
            else:
                tipo = TipoComprobanteEgreso.INDIVIDUAL
                empleado_id = data.get('empleado_id')

            # Fijar el número definitivo en el snapshot
            data['numero_comprobante'] = str(numero)
            data['numero_egreso_presupuestal'] = str(numero)
            data['fecha'] = fecha_str
            data['inmutable'] = True

            # Registrar quién generó el comprobante dentro del snapshot
            data['generado_por'] = {
                'nombre': usuario.get_full_name() or usuario.email,
                'email': usuario.email,
                'fecha_generacion': fecha_str,
            }

            ce = ComprobanteEgresoNomina.objects.create(
                empresa=empresa,
                periodo_nomina=periodo,
                tipo_comprobante=tipo,
                empleado_id=empleado_id if tipo == TipoComprobanteEgreso.INDIVIDUAL else None,
                numero=numero,
                fecha=fecha_pago,
                concepto=data.get('tercero', {}).get('nombre', f'Nómina {periodo.codigo}'),
                estado=EstadoEgresoNomina.PAGADO,
                total_devengados=data.get('total_credito', 0),
                total_deducciones=sum(d.get('valor', 0) for d in data.get('descuentos', [])),
                total_neto=data.get('neto_pagar', 0),
                datos_comprobante=data,
                generado=True,
                creado_por=usuario,
            )

            # Registrar firmantes para la eternidad
            for orden, firmante in enumerate(firmantes):
                FirmanteComprobanteEgreso.objects.create(
                    comprobante=ce,
                    nombre=firmante['nombre'],
                    cargo=firmante['cargo'],
                    orden=orden,
                )

            logger.info(
                'CE inmutable #%d (%s) generado para %s — neto=%s',
                numero, tipo, periodo.codigo, data.get('neto_pagar', 0),
            )

    # ──────────────────────────────────────────────────────────────────────────
    # ARCHIVO DE DISPERSIÓN BANCARIA
    # GET /nomina/periodos/{id}/dispersion-bancaria/
    # ──────────────────────────────────────────────────────────────────────────
    @action(detail=True, methods=['get'], url_path='dispersion-bancaria')
    def dispersion_bancaria(self, request, pk=None):
        """
        Genera el archivo de dispersión bancaria del período.

        Retorna un JSON con el detalle por empleado (nombre, documento,
        banco, tipo de cuenta, número de cuenta, neto a pagar).

        Query params:
          - formato=csv  →  descarga el archivo CSV directamente.
          - formato=json →  respuesta JSON (default).
        """
        import csv
        import io

        periodo = self.get_object()

        nominas = (
            NominaEmpleado.objects
            .filter(periodo=periodo)
            .select_related(
                'empleado',
                'empleado__beneficiario',
                'empleado__banco',
            )
            .order_by('empleado__beneficiario__primer_apellido')
        )

        filas = []
        for nomina in nominas:
            emp = nomina.empleado
            beneficiario = emp.beneficiario if emp.beneficiario_id else None
            banco = emp.banco if emp.banco_id else None

            filas.append({
                'cedula': beneficiario.numero_identificacion if beneficiario else '',
                'nombre': beneficiario.nombre_completo if beneficiario else str(emp),
                'banco': banco.nombre if banco else '',
                'tipo_cuenta': emp.tipo_cuenta or '',
                'numero_cuenta': emp.numero_cuenta or '',
                'neto_pagar': m2(nomina.neto_pagar or 0),
            })

        total_neto = sum(f['neto_pagar'] for f in filas)

        formato = request.query_params.get('formato', 'json').lower()

        if formato == 'csv':
            output = io.StringIO()
            writer = csv.DictWriter(
                output,
                fieldnames=['cedula', 'nombre', 'banco', 'tipo_cuenta', 'numero_cuenta', 'neto_pagar'],
            )
            writer.writeheader()
            writer.writerows(filas)
            # Fila de totales
            writer.writerow({
                'cedula': '', 'nombre': 'TOTAL', 'banco': '', 'tipo_cuenta': '',
                'numero_cuenta': '', 'neto_pagar': total_neto,
            })
            output.seek(0)
            from django.http import HttpResponse
            response = HttpResponse(output.getvalue(), content_type='text/csv; charset=utf-8')
            filename = f'dispersion_{periodo.codigo}.csv'
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response

        return Response({
            'periodo_id': periodo.id,
            'periodo_codigo': periodo.codigo,
            'total_empleados': len(filas),
            'total_neto': total_neto,
            'empleados': filas,
        })

    # ──────────────────────────────────────────────────────────────────────────
    # COMPROBANTE DE EGRESO (datos para impresión)
    # GET /nomina/periodos/{id}/comprobante-egreso/
    # ──────────────────────────────────────────────────────────────────────────
    @action(detail=True, methods=['get'], url_path='comprobante-egreso')
    def comprobante_egreso(self, request, pk=None):
        """
        Retorna los datos de los Comprobantes de Egreso del período.

        - Si el período ya fue PAGADO y los comprobantes fueron generados
          como inmutables, retorna los snapshots almacenados en BD (inmutables).
        - Si el período está APROBADO (aún no pagado), genera una vista
          previa (no inmutable) para revisión.

        Solo disponible para períodos con estado >= aprobado.

        Query params:
          - modo: 'nomina' (default) | 'consolidado'
        """
        from apps.contabilidad.infrastructure.models import ComprobanteEgresoNomina

        periodo = self.get_object()
        empresa = get_user_empresa(request)

        if periodo.estado in ('borrador', 'calculado'):
            return Response(
                {'error': 'El comprobante de egreso solo está disponible para períodos aprobados, pagados o cerrados.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        modo = request.query_params.get('modo', 'nomina')

        # ── CASO 1: Comprobantes inmutables ya generados (post-pago) ──
        comprobantes_bd = ComprobanteEgresoNomina.objects.filter(
            periodo_nomina=periodo,
            empresa=empresa,
            generado=True,
        ).order_by('numero')

        if comprobantes_bd.exists():
            comprobantes = [ce.datos_comprobante for ce in comprobantes_bd]

            # Enriquecer snapshots antiguos con datos presupuestales/contables
            # (campos agregados después de la generación original del snapshot)
            cadena = self._obtener_cadena_presupuestal(periodo)
            afectacion = self._obtener_afectacion_presupuestal(periodo)
            movimientos = self._obtener_movimientos_contables(periodo, empresa)

            _MES = {
                1: 'ENERO', 2: 'FEBRERO', 3: 'MARZO', 4: 'ABRIL',
                5: 'MAYO', 6: 'JUNIO', 7: 'JULIO', 8: 'AGOSTO',
                9: 'SEPTIEMBRE', 10: 'OCTUBRE', 11: 'NOVIEMBRE', 12: 'DICIEMBRE',
            }
            mes_nombre = _MES.get(periodo.mes, str(periodo.mes))
            concepto_default = (
                f'PAGO SERVICIOS PERSONALES MES DE {mes_nombre} DE {periodo.anio} '
                f'- {periodo.get_tipo_periodo_display().upper()}'
            )

            for comp in comprobantes:
                if not comp.get('concepto'):
                    comp['concepto'] = concepto_default
                if cadena and not comp.get('cadena_presupuestal'):
                    comp['cadena_presupuestal'] = cadena
                if afectacion and not comp.get('afectacion_presupuestal'):
                    comp['afectacion_presupuestal'] = afectacion
                if movimientos and not comp.get('movimientos_contables'):
                    comp['movimientos_contables'] = movimientos

            return Response({
                'periodo_id': periodo.id,
                'periodo_codigo': periodo.codigo,
                'periodo_estado': periodo.estado,
                'modo': modo,
                'inmutable': True,
                'comprobantes': comprobantes,
            })

        # ── CASO 2: Vista previa (período aprobado, aún no pagado) ──
        entidad = {
            'razon_social': empresa.razon_social or empresa.nombre,
            'nit': empresa.nit,
            'direccion': empresa.direccion or '',
            'telefono': empresa.telefono or '',
            'codigo_postal': getattr(empresa, 'codigo_postal', None),
            'logotipo_url': getattr(empresa, 'logotipo_url', None),
        }
        firmantes = self._obtener_firmantes(empresa)

        if modo == 'consolidado':
            comprobantes = [self._comprobante_consolidado(periodo, empresa, entidad, firmantes)]
        else:
            comprobantes = self._comprobantes_nomina(periodo, empresa, entidad, firmantes)

        return Response({
            'periodo_id': periodo.id,
            'periodo_codigo': periodo.codigo,
            'periodo_estado': periodo.estado,
            'modo': modo,
            'inmutable': False,
            'comprobantes': comprobantes,
        })

    def _obtener_firmantes(self, empresa, tipo_documento=None):
        """Obtiene los firmantes del comprobante desde responsables configurados.

        Delega en `apps.configuracion.firmantes_service.obtener_firmantes`,
        que implementa el switch de lectura ResponsableDocumento ↔ ResponsableSistema
        (Etapa E3 — ver ANALISIS_RESPONSABLES_SISTEMA.md).
        """
        from apps.configuracion.firmantes_service import obtener_firmantes
        return obtener_firmantes(empresa, tipo_documento=tipo_documento, max_firmantes=3)

    def _obtener_info_pago(self, pp):
        """Extrae información del medio de pago desde el PagoPresupuestal."""
        if not pp:
            return None

        MEDIO_DISPLAY = {
            'TRANSFERENCIA': 'Transferencia Bancaria',
            'CHEQUE': 'Cheque',
            'CONSIGNACION': 'Consignación Bancaria',
            'EFECTIVO': 'Efectivo',
            'NOTA_CREDITO': 'Nota Crédito',
        }

        info = {
            'medio_pago': pp.medio_pago or 'TRANSFERENCIA',
            'medio_pago_display': MEDIO_DISPLAY.get(pp.medio_pago, pp.medio_pago or 'Transferencia Bancaria'),
        }

        if pp.banco:
            info['banco'] = pp.banco
        if pp.tipo_cuenta:
            info['tipo_cuenta'] = pp.tipo_cuenta
        if pp.numero_cuenta:
            info['numero_cuenta'] = pp.numero_cuenta
        if pp.titular_cuenta:
            info['titular_cuenta'] = pp.titular_cuenta
        if pp.numero_cheque:
            info['numero_cheque'] = pp.numero_cheque
        if pp.numero_comprobante_pago:
            info['numero_referencia'] = pp.numero_comprobante_pago

        return info

    def _obtener_cadena_presupuestal(self, periodo):
        """
        Obtiene la cadena de documentos presupuestales CDP→RP→OP→PP del período.
        Retorna un dict con la trazabilidad completa de documentos.
        """
        from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal
        from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal
        from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal

        cadena = {}

        # CDP
        cdp = periodo.cdp_nomina
        if cdp:
            cadena['cdp'] = {
                'numero': cdp.numero_cdp or str(cdp.id),
                'fecha': cdp.fecha_expedicion.strftime('%Y-%m-%d') if hasattr(cdp.fecha_expedicion, 'strftime') and cdp.fecha_expedicion else '',
            }

        # RPs vinculados al período
        rps = RegistroPresupuestal.objects.filter(
            periodo_nomina=periodo,
        ).exclude(estado='ANULADO').order_by('tipo_contrato')
        if rps.exists():
            rp = rps.first()
            cadena['rp'] = {
                'numero': rp.numero_rp or str(rp.id),
                'fecha': rp.fecha_expedicion.strftime('%Y-%m-%d') if hasattr(rp.fecha_expedicion, 'strftime') and rp.fecha_expedicion else '',
            }

        # OPs vinculadas
        ops = ObligacionPresupuestal.objects.filter(
            rp__periodo_nomina=periodo,
        ).exclude(estado='ANULADA').order_by('numero_op')
        if ops.exists():
            op = ops.first()
            cadena['op'] = {
                'numero': op.numero_op or str(op.id),
                'fecha': op.fecha_expedicion.strftime('%Y-%m-%d') if hasattr(op.fecha_expedicion, 'strftime') and op.fecha_expedicion else '',
            }

        # PPs vinculados
        pps = PagoPresupuestal.objects.filter(
            op__rp__periodo_nomina=periodo,
        ).exclude(estado='ANULADO').order_by('numero_pp')
        if pps.exists():
            pp = pps.first()
            cadena['pp'] = {
                'numero': pp.numero_pp or str(pp.id),
                'fecha': pp.fecha_expedicion.strftime('%Y-%m-%d') if hasattr(pp.fecha_expedicion, 'strftime') and pp.fecha_expedicion else '',
            }

        return cadena if cadena else None

    def _obtener_afectacion_presupuestal(self, periodo, tipo_contrato=None):
        """
        Genera la tabla de afectación presupuestal al estilo SICAP:
        CDP | RP/Obligación | Rubro | Descripción | Valor

        Args:
            tipo_contrato: 'NOMINA' → rubros TP1 (servicios personales),
                           'SEGURIDAD_SOCIAL' → rubros TP2 (aportes patronales/parafiscales),
                           None → todos los RPs del período (comportamiento original).
        """
        from apps.presupuestal.infrastructure.models.cdp.cdp_detalle_model import CDPDetalle
        from apps.presupuestal.infrastructure.models.rp.rp_detalle_model import RPDetalleCDP
        from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal

        rps = RegistroPresupuestal.objects.filter(
            periodo_nomina=periodo,
        ).exclude(estado='ANULADO')

        if tipo_contrato:
            rps = rps.filter(tipo_contrato=tipo_contrato)

        afectacion = []
        for rp in rps:
            rp_numero = rp.numero_rp or str(rp.id)
            # Obtener los detalles CDP vinculados a este RP
            detalles_rp_cdp = RPDetalleCDP.objects.filter(rp=rp).select_related(
                'cdp_detalle__rubro_presupuestal', 'cdp_detalle__cdp', 'cdp'
            )
            for detalle in detalles_rp_cdp:
                rubro = detalle.cdp_detalle.rubro_presupuestal if detalle.cdp_detalle else None
                if rubro:
                    # CDP: preferir FK directa; fallback a cdp_detalle.cdp
                    cdp_obj = detalle.cdp or (detalle.cdp_detalle.cdp if detalle.cdp_detalle else None)
                    afectacion.append({
                        'cdp_numero': cdp_obj.numero_cdp if cdp_obj else '',
                        'rp_numero': rp_numero,
                        'rubro_codigo': rubro.codigo_completo or str(rubro.id),
                        'rubro_nombre': rubro.nombre_cuenta or rubro.nombre or '',
                        'valor': m2(detalle.valor_comprometido or 0),
                    })

        # Fallback: si no hay detalles RP-CDP, usar CDPDetalle del primer RP filtrado
        if not afectacion and rps.exists():
            rp_first = rps.first()
            rp_num = rp_first.numero_rp if rp_first else ''
            # Obtener el CDP desde los detalles del RP (correcto para TP1 y TP2)
            first_rp_cdp = RPDetalleCDP.objects.filter(rp=rp_first).select_related('cdp').first()
            cdp_fallback = first_rp_cdp.cdp if first_rp_cdp else None
            # Solo usar cdp_nomina del período si no hay otro CDP y no filtramos por tipo
            if not cdp_fallback and tipo_contrato is None:
                cdp_fallback = periodo.cdp_nomina
            if cdp_fallback:
                cdp_numero = cdp_fallback.numero_cdp
                detalles_cdp = CDPDetalle.objects.filter(cdp=cdp_fallback).select_related('rubro_presupuestal')
                for d in detalles_cdp:
                    afectacion.append({
                        'cdp_numero': cdp_numero,
                        'rp_numero': rp_num,
                        'rubro_codigo': d.rubro_presupuestal.codigo_completo or str(d.rubro_presupuestal.id),
                        'rubro_nombre': d.rubro_presupuestal.nombre_cuenta or d.rubro_presupuestal.nombre or '',
                        'valor': m2(d.valor or 0),
                    })

        return afectacion if afectacion else None

    def _obtener_movimientos_contables(self, periodo, empresa):
        """
        Obtiene los movimientos contables (asientos) vinculados al período.
        Retorna la lista de {cuenta, nombre_cuenta, debito, credito} para
        la sección MOVIMIENTO CONTABLE del comprobante (como SICAP).
        """
        from apps.contabilidad.infrastructure.models.comprobante_model import (
            AsientoContable,
            ComprobanteContable,
        )

        # Buscar comprobantes contables vinculados a este período de nómina
        comprobantes = ComprobanteContable.objects.filter(
            empresa=empresa,
            referencia_modulo='nomina',
            referencia_id=periodo.id,
        ).exclude(estado='ANULADO')

        if not comprobantes.exists():
            # Intentar vía ComprobanteEgresoNomina → comprobante_contable
            from apps.contabilidad.infrastructure.models import ComprobanteEgresoNomina
            ces = ComprobanteEgresoNomina.objects.filter(
                periodo_nomina=periodo, empresa=empresa,
                comprobante_contable__isnull=False,
            ).select_related('comprobante_contable')
            comprobante_ids = [ce.comprobante_contable_id for ce in ces if ce.comprobante_contable_id]
            if comprobante_ids:
                comprobantes = ComprobanteContable.objects.filter(id__in=comprobante_ids)

        if not comprobantes.exists():
            return None

        # Consolidar asientos de todos los comprobantes vinculados
        movimientos = []
        for comp in comprobantes:
            asientos = AsientoContable.objects.filter(
                comprobante=comp
            ).select_related('cuenta').order_by('cuenta__codigo')
            for asiento in asientos:
                movimientos.append({
                    'cuenta': asiento.cuenta.codigo if asiento.cuenta else '',
                    'nombre_cuenta': asiento.cuenta.denominacion if asiento.cuenta else '',
                    'debito': m2(asiento.debito or 0),
                    'credito': m2(asiento.credito or 0),
                })

        return movimientos if movimientos else None

    def _comprobante_consolidado(self, periodo, empresa, entidad, firmantes):
        """Genera un comprobante consolidado con todos los rubros del período."""
        from apps.contabilidad.infrastructure.models import ComprobanteEgresoNomina
        from apps.presupuestal.infrastructure.models.op.op_detalle_rubro_model import OPDetalleRubro
        from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal
        from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal

        # Número y fecha del comprobante
        numero = ''
        _f = periodo.fecha_pago_real or periodo.fecha_fin
        fecha = _f.strftime('%Y-%m-%d') if hasattr(_f, 'strftime') else str(_f)

        # Intentar obtener del CE de nómina
        ce = ComprobanteEgresoNomina.objects.filter(
            periodo_nomina=periodo, empresa=empresa,
        ).first()
        if ce:
            numero = str(ce.numero)
            fecha = ce.fecha.strftime('%Y-%m-%d') if hasattr(ce.fecha, 'strftime') else str(ce.fecha)

        # Si no hay CE, usar el PP
        pp = periodo.pp_nomina
        if not numero and pp:
            numero = pp.numero_pp
            _fp = pp.fecha_expedicion or pp.fecha_elaboracion
            fecha = _fp.strftime('%Y-%m-%d') if hasattr(_fp, 'strftime') else str(_fp)

        # TODAS las OPs vinculadas al periodo via RPs
        ops = ObligacionPresupuestal.objects.filter(
            rp__periodo_nomina=periodo,
        ).exclude(estado='ANULADA').select_related('rp')

        # Items: rubros de TODAS las OPs
        items = []
        total_credito = 0
        for op in ops:
            detalles = OPDetalleRubro.objects.filter(op=op).select_related('rubro_presupuestal')
            for d in detalles:
                rubro = d.rubro_presupuestal
                valor = float(d.valor)
                items.append({
                    'codigo': rubro.codigo_completo or str(rubro.id),
                    'nombre': rubro.nombre_cuenta or rubro.nombre or '',
                    'doc_afectado': 'Obligación Pptal',
                    'numero_doc': op.numero_op,
                    'credito': valor,
                    'contracredito': 0,
                })
                total_credito += valor

        # Descuentos: deducciones del período agrupadas
        descuentos, total_descuentos = self._obtener_descuentos_periodo(periodo)

        # Neto a pagar: sumar todos los PPs vinculados al periodo
        pps = PagoPresupuestal.objects.filter(
            op__rp__periodo_nomina=periodo,
        ).exclude(estado='ANULADO')
        neto = float(periodo.total_neto_pagar or 0)
        if pps.exists():
            neto = float(sum(pp_item.valor_pago for pp_item in pps))

        # Info de pago desde el primer PP disponible
        pp_principal = pps.first() if pps.exists() else pp

        # Tercero consolidado
        _MES = {
            1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
            5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
            9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre',
        }
        mes_nombre = _MES.get(periodo.mes, str(periodo.mes))
        tercero = {
            'nombre': f'NÓMINA {mes_nombre.upper()} {periodo.anio}',
            'identificacion': empresa.nit,
            'direccion': empresa.direccion or '',
        }

        # Info de pago desde el PP principal
        info_pago = self._obtener_info_pago(pp_principal)

        # Concepto textual del pago
        concepto = (
            f'PAGO SERVICIOS PERSONALES MES DE {mes_nombre.upper()} DE {periodo.anio} '
            f'- {periodo.get_tipo_periodo_display().upper()}'
        )

        # Cadena presupuestal CDP→RP→OP→PP
        cadena_presupuestal = self._obtener_cadena_presupuestal(periodo)

        # Afectación presupuestal (tabla estilo SICAP)
        afectacion_presupuestal = self._obtener_afectacion_presupuestal(periodo)

        # Movimientos contables
        movimientos_contables = self._obtener_movimientos_contables(periodo, empresa)

        resultado = {
            'entidad': entidad,
            'numero_comprobante': numero,
            'fecha': fecha,
            'tercero': tercero,
            'numero_egreso_presupuestal': numero,
            'concepto': concepto,
            'items': items,
            'total_credito': total_credito,
            'total_contracredito': 0,
            'tipo_descuentos': 'DESCUENTOS' if descuentos else 'NINGUNO',
            'descuentos': descuentos,
            'neto_pagar': neto,
            'firmantes': firmantes,
            'info_pago': info_pago,
        }

        if cadena_presupuestal:
            resultado['cadena_presupuestal'] = cadena_presupuestal
        if afectacion_presupuestal:
            resultado['afectacion_presupuestal'] = afectacion_presupuestal
        if movimientos_contables:
            resultado['movimientos_contables'] = movimientos_contables

        return resultado

    def _comprobantes_nomina(self, periodo, empresa, entidad, firmantes, fecha_override=None):
        """
        Genera los comprobantes de egreso para un período de nómina:
        - N comprobantes individuales (1 por empleado) con rubros TP1 (Servicios Personales)
        - 1 comprobante de planilla de seguridad social con rubros TP2 + deducciones empleados

        Args:
            fecha_override: str YYYY-MM-DD — si se pasa, usa esta fecha en vez de la del periodo.
                            Se usa al generar comprobantes inmutables con la fecha del pago confirmado.
        """
        from apps.contabilidad.infrastructure.models import ComprobanteEgresoNomina
        from apps.nomina.infrastructure.models import NominaEmpleado
        from apps.presupuestal.infrastructure.models.op.op_detalle_rubro_model import OPDetalleRubro
        from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal
        from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal

        nominas = NominaEmpleado.objects.filter(
            periodo=periodo
        ).select_related('empleado', 'empleado__beneficiario')

        # CE número base (del CE provisional creado en la fase de aprobación)
        ce = ComprobanteEgresoNomina.objects.filter(
            periodo_nomina=periodo, empresa=empresa, generado=False,
        ).first()
        numero_base = ce.numero if ce else 0

        # Fecha del comprobante: prioridad al override (fecha de confirmación de pago)
        if fecha_override:
            fecha_ce = fecha_override
        else:
            _f = periodo.fecha_pago_real or periodo.fecha_fin
            fecha_ce = _f.strftime('%Y-%m-%d') if hasattr(_f, 'strftime') else str(_f)

        # ── Obtener rubros TP1 y TP2 desde las OPs vinculadas ──
        ops_tp1 = ObligacionPresupuestal.objects.filter(
            rp__periodo_nomina=periodo,
            rp__tipo_contrato='NOMINA',
        ).exclude(estado='ANULADA')

        ops_tp2 = ObligacionPresupuestal.objects.filter(
            rp__periodo_nomina=periodo,
            rp__tipo_contrato='SEGURIDAD_SOCIAL',
        ).exclude(estado='ANULADA')

        # Rubros TP1 (para los comprobantes individuales de empleados)
        rubros_tp1 = []
        for op in ops_tp1:
            detalles = OPDetalleRubro.objects.filter(op=op).select_related('rubro_presupuestal')
            for d in detalles:
                rubros_tp1.append({
                    'codigo': d.rubro_presupuestal.codigo_completo or str(d.rubro_presupuestal.id),
                    'nombre': d.rubro_presupuestal.nombre_cuenta or d.rubro_presupuestal.nombre or '',
                    'numero_op': op.numero_op,
                    'valor_total': m2(d.valor),
                })

        # Info de pago desde PPs de TP1 (pagos a empleados)
        pps_tp1 = PagoPresupuestal.objects.filter(
            op__rp__periodo_nomina=periodo,
            op__rp__tipo_contrato='NOMINA',
        ).exclude(estado='ANULADO')
        info_pago_tp1 = self._obtener_info_pago(pps_tp1.first())

        # Cadena presupuestal y afectación (separada por tipo de contrato)
        cadena_presupuestal = self._obtener_cadena_presupuestal(periodo)
        afectacion_tp1 = self._obtener_afectacion_presupuestal(periodo, 'NOMINA')
        afectacion_tp2 = self._obtener_afectacion_presupuestal(periodo, 'SEGURIDAD_SOCIAL')
        movimientos_contables = self._obtener_movimientos_contables(periodo, empresa)

        _MES_CONCEPTO = {
            1: 'ENERO', 2: 'FEBRERO', 3: 'MARZO', 4: 'ABRIL',
            5: 'MAYO', 6: 'JUNIO', 7: 'JULIO', 8: 'AGOSTO',
            9: 'SEPTIEMBRE', 10: 'OCTUBRE', 11: 'NOVIEMBRE', 12: 'DICIEMBRE',
        }
        mes_nombre = _MES_CONCEPTO.get(periodo.mes, str(periodo.mes))

        # ── COMPROBANTES INDIVIDUALES POR EMPLEADO (TP1) ──
        comprobantes = []
        total_nomina_periodo = float(sum(n.total_devengados or 0 for n in nominas))

        for idx, nom in enumerate(nominas):
            emp = nom.empleado
            benef = emp.beneficiario

            # Datos del tercero (empleado)
            nombre_completo = benef.nombre_completo if hasattr(benef, 'nombre_completo') else \
                f'{benef.primer_nombre} {benef.primer_apellido}'.strip()
            tercero = {
                'nombre': nombre_completo,
                'identificacion': f'{benef.get_tipo_identificacion_display()} {benef.numero_identificacion}',
                'direccion': benef.direccion or '',
            }

            # Datos bancarios del empleado como info_pago individual
            info_pago_emp = None
            if benef.metodo_pago == 'TRANSFERENCIA' and benef.numero_cuenta:
                info_pago_emp = {
                    'medio_pago': 'TRANSFERENCIA',
                    'medio_pago_display': 'Transferencia Bancaria',
                    'banco': str(benef.banco) if benef.banco else '',
                    'tipo_cuenta': benef.tipo_cuenta or 'AHORROS',
                    'numero_cuenta': benef.numero_cuenta,
                    'titular_cuenta': nombre_completo,
                }
            elif info_pago_tp1:
                info_pago_emp = info_pago_tp1

            # Items TP1: prorratear rubros proporcionalmente al devengado del empleado
            proportion = float(nom.total_devengados or 0) / total_nomina_periodo if total_nomina_periodo > 0 else 0
            items = []
            total_credito = 0
            for rubro in rubros_tp1:
                valor_empleado = round(rubro['valor_total'] * proportion)
                if valor_empleado > 0:
                    items.append({
                        'codigo': rubro['codigo'],
                        'nombre': rubro['nombre'],
                        'doc_afectado': 'Obligación Pptal',
                        'numero_doc': rubro['numero_op'],
                        'credito': valor_empleado,
                        'contracredito': 0,
                    })
                    total_credito += valor_empleado

            # Descuentos del empleado
            descuentos, total_desc = self._extraer_descuentos_empleado(nom)

            neto = float(nom.neto_pagar or 0)

            concepto = (
                f'PAGO SERVICIOS PERSONALES MES DE {mes_nombre} DE {periodo.anio} '
                f'- {periodo.get_tipo_periodo_display().upper()}'
            )

            comp = {
                'tipo_comprobante': 'empleado',
                'empleado_id': emp.id,
                'empleado_codigo': emp.codigo,
                'empleado_cargo': emp.cargo,
                'entidad': entidad,
                'numero_comprobante': str(numero_base + idx + 1) if numero_base else f'NOM-{idx+1:04d}',
                'fecha': fecha_ce,
                'tercero': tercero,
                'numero_egreso_presupuestal': str(numero_base + idx + 1) if numero_base else '',
                'concepto': concepto,
                'items': items,
                'total_credito': total_credito,
                'total_contracredito': 0,
                'tipo_descuentos': 'DESCUENTOS' if descuentos else 'NINGUNO',
                'descuentos': descuentos,
                'neto_pagar': neto,
                'firmantes': firmantes,
                'info_pago': info_pago_emp,
            }

            if cadena_presupuestal:
                comp['cadena_presupuestal'] = cadena_presupuestal
            if afectacion_tp1:
                comp['afectacion_presupuestal'] = afectacion_tp1
            if movimientos_contables:
                comp['movimientos_contables'] = movimientos_contables

            comprobantes.append(comp)

        # ── COMPROBANTE DE PLANILLA DE SEGURIDAD SOCIAL (TP2) ──
        comprobante_planilla = self._comprobante_planilla_seguridad_social(
            periodo, empresa, entidad, firmantes, nominas, ops_tp2, numero_base, fecha_ce,
            afectacion_presupuestal=afectacion_tp2,
        )
        comprobantes.append(comprobante_planilla)

        return comprobantes

    def _comprobante_planilla_seguridad_social(
        self, periodo, empresa, entidad, firmantes, nominas, ops_tp2, numero_base, fecha_ce,
        afectacion_presupuestal=None,
    ):
        """
        Genera el comprobante de egreso para el pago de la planilla PILA.
        Incluye:
        - Rubros TP2: aportes patronales (salud, pensión, ARL) + parafiscales (SENA, ICBF, Caja)
        - Deducciones de empleados: salud 4%, pensión 4%, FSP que se descuentan de la nómina
          y se consignan junto con los aportes patronales en la planilla.
        """
        from apps.presupuestal.infrastructure.models.op.op_detalle_rubro_model import OPDetalleRubro
        from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal

        _MES = {
            1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
            5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
            9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre',
        }
        mes_nombre = _MES.get(periodo.mes, str(periodo.mes))

        # Tercero: Operador de Planilla PILA
        tercero = {
            'nombre': f'PLANILLA PILA — {mes_nombre.upper()} {periodo.anio}',
            'identificacion': empresa.nit,
            'direccion': empresa.direccion or '',
        }

        # ── ITEMS: rubros presupuestales TP2 (aportes patronales + parafiscales) ──
        items = []
        total_credito = 0
        for op in ops_tp2:
            detalles = OPDetalleRubro.objects.filter(op=op).select_related('rubro_presupuestal')
            for d in detalles:
                rubro = d.rubro_presupuestal
                valor = float(d.valor)
                items.append({
                    'codigo': rubro.codigo_completo or str(rubro.id),
                    'nombre': rubro.nombre_cuenta or rubro.nombre or '',
                    'doc_afectado': 'Obligación Pptal',
                    'numero_doc': op.numero_op,
                    'credito': valor,
                    'contracredito': 0,
                })
                total_credito += valor

        # ── DEDUCCIONES DE EMPLEADOS que se suman a la planilla ──
        # Salud empleado (4%), Pensión empleado (4%), FSP se descuentan del sueldo
        # pero se consignan a las entidades de seg. social junto con el aporte patronal
        campos_deducciones_ss = [
            ('deduccion_salud', 'Descuento Salud Empleados (4%)'),
            ('deduccion_pension', 'Descuento Pensión Empleados (4%)'),
            ('deduccion_fsp_solidaridad', 'Descuento Fondo Solidaridad Empleados'),
            ('deduccion_fsp_subsistencia', 'Descuento Fondo Subsistencia Empleados'),
        ]
        descuentos_ss = []
        total_descuentos_ss = 0
        for campo, concepto in campos_deducciones_ss:
            total_campo = float(sum(getattr(nom, campo, 0) or 0 for nom in nominas))
            if total_campo > 0:
                descuentos_ss.append({
                    'concepto': concepto,
                    'valor': round(total_campo),
                })
                total_descuentos_ss += total_campo

        # El neto de la planilla = aportes patronales + parafiscales + deducciones empleados
        neto_planilla = total_credito + total_descuentos_ss

        # Info de pago desde PPs de TP2 (pagos de seguridad social)
        pps_tp2 = PagoPresupuestal.objects.filter(
            op__rp__periodo_nomina=periodo,
            op__rp__tipo_contrato='SEGURIDAD_SOCIAL',
        ).exclude(estado='ANULADO')
        info_pago = self._obtener_info_pago(pps_tp2.first())

        num_planilla = len(nominas) + 1
        concepto_planilla = (
            f'PAGO PLANILLA PILA (APORTES SEGURIDAD SOCIAL Y PARAFISCALES) '
            f'MES DE {mes_nombre.upper()} DE {periodo.anio}'
        )
        result = {
            'tipo_comprobante': 'planilla',
            'entidad': entidad,
            'numero_comprobante': str(numero_base + num_planilla) if numero_base else f'PILA-{periodo.mes:02d}',
            'fecha': fecha_ce,
            'tercero': tercero,
            'numero_egreso_presupuestal': str(numero_base + num_planilla) if numero_base else '',
            'concepto': concepto_planilla,
            'items': items,
            'total_credito': total_credito,
            'total_contracredito': 0,
            'tipo_descuentos': 'APORTES_EMPLEADOS' if descuentos_ss else 'NINGUNO',
            'descuentos': descuentos_ss,
            'neto_pagar': round(neto_planilla),
            'firmantes': firmantes,
            'info_pago': info_pago,
        }
        if afectacion_presupuestal:
            result['afectacion_presupuestal'] = afectacion_presupuestal
        return result

    def _extraer_descuentos_empleado(self, nom):
        """Extrae los descuentos de un NominaEmpleado como lista."""
        campos_deducciones = [
            ('deduccion_salud', 'Aporte Salud (4%)', 4.0),
            ('deduccion_pension', 'Aporte Pensión (4%)', 4.0),
            ('deduccion_fsp_solidaridad', 'Fondo Solidaridad', None),
            ('deduccion_fsp_subsistencia', 'Fondo Subsistencia', None),
            ('retencion_fuente', 'Retención en la Fuente', None),
            ('aporte_voluntario_pension', 'Aporte Vol. Pensión', None),
            ('aporte_afc', 'Aporte AFC', None),
            ('libranzas', 'Libranzas', None),
            ('prestamos', 'Préstamos', None),
            ('anticipos', 'Anticipos', None),
            ('embargos', 'Embargos', None),
            ('sindicato', 'Sindicato', None),
            ('cooperativa', 'Cooperativa', None),
            ('fondo_empleados', 'Fondo de Empleados', None),
            ('otros_descuentos', 'Otros Descuentos', None),
        ]
        descuentos = []
        total = 0
        base = float(nom.salario_base or 0)
        for campo, nombre, pct in campos_deducciones:
            valor = float(getattr(nom, campo, 0) or 0)
            if valor > 0:
                descuentos.append({
                    'concepto': nombre,
                    'base': base,
                    'porcentaje': pct,
                    'valor': valor,
                })
                total += valor
        return descuentos, total

    def _obtener_descuentos_periodo(self, periodo):
        """Obtiene descuentos/deducciones agregados del período."""
        from collections import defaultdict

        from apps.nomina.infrastructure.models import NominaEmpleado

        aggregate = defaultdict(float)
        nominas = NominaEmpleado.objects.filter(periodo=periodo)
        for nom in nominas:
            descs, _ = self._extraer_descuentos_empleado(nom)
            for d in descs:
                aggregate[d['concepto']] += d['valor']

        descuentos = []
        total = 0
        for concepto, valor in sorted(aggregate.items()):
            descuentos.append({
                'concepto': concepto,
                'valor': round(valor),
            })
            total += valor

        return descuentos, total


# ===================================================================
# VIEWSET: Nóminas de Empleados
# ===================================================================

class NominaEmpleadoViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para consultar nóminas de empleados (solo lectura).
    
    Endpoints:
    - GET /nominas-empleados/ - Lista nóminas
    - GET /nominas-empleados/{id}/ - Detalle nómina
    - GET /nominas-empleados/{id}/desprendible/ - Generar desprendible PDF
    """
    permission_classes = [IsAuthenticated, HasEmpresa]
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        queryset = NominaEmpleado.objects.filter(periodo__empresa_id=empresa.id)
        
        # Filtros opcionales
        periodo_id = self.request.query_params.get('periodo')
        empleado_id = self.request.query_params.get('empleado')
        
        if periodo_id:
            queryset = queryset.filter(periodo_id=periodo_id)
        if empleado_id:
            queryset = queryset.filter(empleado_id=empleado_id)
        
        return queryset.select_related('empleado', 'periodo')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return NominaEmpleadoListSerializer
        return NominaEmpleadoDetailSerializer
    
    @action(detail=True, methods=['get'])
    def desprendible(self, request, pk=None):
        """Genera el desprendible de pago en PDF"""
        nomina = self.get_object()
        service = NominaService(empresa_id=get_user_empresa(request).id)
        
        pdf_data = service.generar_desprendible(nomina_id=nomina.id)
        
        from django.http import HttpResponse
        response = HttpResponse(pdf_data, content_type='application/pdf')
        filename = f'desprendible_{nomina.empleado.numero_identificacion}_{nomina.periodo.codigo}.pdf'
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


# ===================================================================
# VIEWSET: Novedades
# ===================================================================

class NovedadViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de novedades de nómina.
    
    Endpoints:
    - GET /novedades/ - Lista novedades
    - POST /novedades/ - Crear novedad
    - GET /novedades/{id}/ - Detalle novedad
    - POST /novedades/{id}/aprobar/ - Aprobar novedad
    - POST /novedades/{id}/rechazar/ - Rechazar novedad
    """
    permission_classes = [IsAuthenticated, HasEmpresa]
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        queryset = Novedad.objects.filter(empleado__empresa_id=empresa.id)
        
        # Filtros
        periodo_id = self.request.query_params.get('periodo')
        empleado_id = self.request.query_params.get('empleado')
        tipo = self.request.query_params.get('tipo')
        estado = self.request.query_params.get('estado')
        genera_recobro = self.request.query_params.get('genera_recobro')
        recobro_cobrado = self.request.query_params.get('recobro_cobrado')

        if periodo_id:
            queryset = queryset.filter(periodo_id=periodo_id)
        if empleado_id:
            queryset = queryset.filter(empleado_id=empleado_id)
        if tipo:
            queryset = queryset.filter(tipo=tipo)
        if estado:
            queryset = queryset.filter(estado=estado)
        if genera_recobro is not None:
            queryset = queryset.filter(genera_recobro=genera_recobro.lower() == 'true')
        if recobro_cobrado is not None:
            queryset = queryset.filter(recobro_cobrado=recobro_cobrado.lower() == 'true')

        return queryset.select_related('empleado', 'periodo').order_by('-created_at')
    
    def perform_create(self, serializer):
        empresa = get_user_empresa(self.request)
        serializer.save(empresa=empresa)
    
    def get_serializer_class(self):
        if self.action == 'list':
            return NovedadListSerializer
        elif self.action == 'create':
            return NovedadCreateSerializer
        return NovedadDetailSerializer
    
    @action(detail=True, methods=['post'])
    def aprobar(self, request, pk=None):
        """Aprueba la novedad: pasa de pendiente → activa."""
        novedad = self.get_object()
        serializer = AprobarNovedadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        novedad.estado = 'activa'
        novedad.save(update_fields=['estado'])

        return Response({'mensaje': 'Novedad aprobada correctamente'})

    @action(detail=True, methods=['post'])
    def rechazar(self, request, pk=None):
        """Rechaza la novedad: pasa a cancelada (no entrará al cálculo)."""
        novedad = self.get_object()
        serializer = RechazarNovedadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        novedad.estado = 'cancelada'
        novedad.observaciones = serializer.validated_data['motivo']
        novedad.save(update_fields=['estado', 'observaciones'])

        return Response({'mensaje': 'Novedad rechazada'})


# ===================================================================
# VIEWSET: Deducciones Fijas
# ===================================================================

class DeduccionFijaViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de deducciones fijas"""
    permission_classes = [IsAuthenticated, HasEmpresa]
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        return DeduccionFija.objects.filter(empleado__empresa_id=empresa.id)
    
    def get_serializer_class(self):
        if self.action == 'create':
            return DeduccionFijaCreateSerializer
        return DeduccionFijaSerializer


# ===================================================================
# VIEWSET: Préstamos
# ===================================================================

class PrestamoViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de préstamos"""
    permission_classes = [IsAuthenticated, HasEmpresa]
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        return Prestamo.objects.filter(empleado__empresa_id=empresa.id)
    
    def get_serializer_class(self):
        if self.action == 'create':
            return PrestamoCreateSerializer
        return PrestamoSerializer
    
    @action(detail=True, methods=['post'])
    def aprobar(self, request, pk=None):
        """Aprueba el préstamo"""
        prestamo = self.get_object()
        serializer = AprobarPrestamoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        prestamo.monto_aprobado = serializer.validated_data['monto_aprobado']
        prestamo.fecha_aprobacion = date.today()
        prestamo.aprobado_por = request.user.username
        prestamo.estado = 'aprobado'
        prestamo.saldo_capital = prestamo.monto_aprobado
        prestamo.save()
        
        return Response({'mensaje': 'Préstamo aprobado'})


# ===================================================================
# VIEWSET: Embargos
# ===================================================================

class EmbargoViewSet(viewsets.ModelViewSet):
    """ViewSet para gestión de embargos"""
    permission_classes = [IsAuthenticated, HasEmpresa]
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        return Embargo.objects.filter(empleado__empresa_id=empresa.id)
    
    def get_serializer_class(self):
        if self.action == 'create':
            return EmbargoCreateSerializer
        return EmbargoSerializer


# ===================================================================
# VIEWSET: Vacaciones
# ===================================================================

class SolicitudVacacionesViewSet(viewsets.ModelViewSet):
    """ViewSet para solicitudes de vacaciones"""
    permission_classes = [IsAuthenticated, HasEmpresa]
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        return SolicitudVacaciones.objects.filter(empresa_id=empresa.id)
    
    def get_serializer_class(self):
        if self.action == 'list':
            return SolicitudVacacionesListSerializer
        elif self.action == 'create':
            return SolicitudVacacionesCreateSerializer
        return SolicitudVacacionesDetailSerializer
    
    @action(detail=True, methods=['post'])
    def aprobar(self, request, pk=None):
        """Aprueba la solicitud de vacaciones"""
        solicitud = self.get_object()
        serializer = AprobarVacacionesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        solicitud.estado = 'aprobada'
        solicitud.aprobado_por = request.user.username
        solicitud.fecha_aprobacion = date.today()
        solicitud.save()
        
        return Response({'mensaje': 'Vacaciones aprobadas'})
    
    @action(detail=True, methods=['post'])
    def rechazar(self, request, pk=None):
        """Rechaza la solicitud de vacaciones"""
        solicitud = self.get_object()
        serializer = RechazarVacacionesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        solicitud.estado = 'rechazada'
        solicitud.rechazado_por = request.user.username
        solicitud.fecha_rechazo = date.today()
        solicitud.motivo_rechazo = serializer.validated_data['motivo']
        solicitud.save()
        
        return Response({'mensaje': 'Vacaciones rechazadas'})


class ControlVacacionesViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet para consultar control de vacaciones"""
    permission_classes = [IsAuthenticated, HasEmpresa]
    serializer_class = ControlVacacionesSerializer
    
    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        return ControlVacaciones.objects.filter(empleado__empresa_id=empresa.id)


# ===================================================================
# VIEWSET: Liquidación de Prestaciones
# ===================================================================

class LiquidacionPrestacionesViewSet(viewsets.ModelViewSet):
    """ViewSet para liquidaciones de prestaciones sociales"""
    permission_classes = [IsAuthenticated, HasEmpresa]

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        qs = LiquidacionPrestaciones.objects.filter(empresa_id=empresa.id)
        empleado_id = self.request.query_params.get('empleado_id')
        tipo = self.request.query_params.get('tipo')
        estado = self.request.query_params.get('estado')
        if empleado_id:
            qs = qs.filter(empleado_id=empleado_id)
        if tipo:
            qs = qs.filter(tipo=tipo)
        if estado:
            qs = qs.filter(estado=estado)
        return qs.order_by('-fecha_liquidacion')

    def get_serializer_class(self):
        if self.action == 'list':
            return LiquidacionPrestacionesListSerializer
        elif self.action in ('create', 'calcular'):
            return LiquidacionPrestacionesCreateSerializer
        return LiquidacionPrestacionesDetailSerializer

    def create(self, request, *args, **kwargs):
        """Crea y persiste una liquidación de prestaciones"""
        from apps.nomina.application.use_cases.prestaciones_use_cases import (
            LiquidarPrestacionesIndividualesUseCase,
        )
        serializer = LiquidacionPrestacionesCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        use_case = LiquidarPrestacionesIndividualesUseCase(
            empresa_id=get_user_empresa(request).id,
            **serializer.validated_data,
        )
        liquidacion = use_case.ejecutar()
        return Response(
            LiquidacionPrestacionesDetailSerializer(liquidacion).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=['post'])
    def calcular(self, request):
        """Simula liquidación de prestaciones sin persistir"""
        from apps.nomina.application.use_cases.prestaciones_use_cases import (
            LiquidarPrestacionesIndividualesUseCase,
        )
        serializer = LiquidacionPrestacionesCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        use_case = LiquidarPrestacionesIndividualesUseCase(
            empresa_id=get_user_empresa(request).id,
            **serializer.validated_data,
        )
        resultado = use_case.simular()
        return Response(resultado, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def recalcular(self, request, pk=None):
        """
        Recalcula los valores de una liquidación en estado BORRADOR o APROBADA.

        Usa los mismos parámetros que la liquidación original (reconstruidos desde
        los campos almacenados). Actualiza los campos monetarios en el registro
        existente sin cambiar su estado ni su historial presupuestal.

        Solo se permite antes del paso a EN_PAGO.
        """
        from decimal import Decimal

        from apps.nomina.application.use_cases.prestaciones_use_cases import (
            LiquidarPrestacionesIndividualesUseCase,
        )

        liquidacion = self.get_object()
        estados_permitidos = [
            LiquidacionPrestaciones.EstadoLiquidacion.BORRADOR,
            LiquidacionPrestaciones.EstadoLiquidacion.APROBADA,
        ]
        if liquidacion.estado not in estados_permitidos:
            return Response(
                {'detail': (
                    f'Solo se puede recalcular una liquidación en estado Borrador o Aprobada '
                    f'(actual: {liquidacion.get_estado_display()}).'
                )},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Reconstruir parámetros de inclusión a partir de los valores almacenados.
        # Si el campo fue calculado (> 0), se incluye; si quedó en 0 se excluye.
        tipo = liquidacion.tipo
        fecha_fin = liquidacion.fecha_fin

        use_case = LiquidarPrestacionesIndividualesUseCase(
            empresa_id=liquidacion.empresa_id,
            empleado_id=liquidacion.empleado_id,
            tipo_liquidacion=tipo,
            fecha_corte=fecha_fin if tipo != 'definitiva' else None,
            fecha_retiro=fecha_fin if tipo == 'definitiva' else None,
            motivo_retiro=liquidacion.motivo_retiro,
            incluir_prima_vacaciones=liquidacion.prima_vacaciones > 0,
            incluir_bonificacion_servicios=liquidacion.bonificacion_servicios > 0,
            incluir_bonificacion_recreacion=liquidacion.bonificacion_recreacion > 0,
            incluir_vacaciones=liquidacion.vacaciones > 0,
            indemnizar_vacaciones=False,
            incluir_prima_servicios=liquidacion.prima_servicios > 0,
            incluir_prima_navidad=liquidacion.prima_navidad > 0,
            incluir_cesantias=liquidacion.cesantias > 0,
            incluir_intereses_cesantias=liquidacion.intereses_cesantias > 0,
            observaciones=liquidacion.observaciones,
        )

        try:
            montos = use_case.simular()
        except Exception as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        # Actualizar campos monetarios en el registro existente
        liquidacion.prima_vacaciones = Decimal(str(montos['prima_vacaciones']))
        liquidacion.bonificacion_servicios = Decimal(str(montos['bonificacion_servicios']))
        liquidacion.bonificacion_recreacion = Decimal(str(montos['bonificacion_recreacion']))
        liquidacion.vacaciones = Decimal(str(montos['vacaciones']))
        liquidacion.prima_servicios = Decimal(str(montos['prima_servicios']))
        liquidacion.prima_navidad = Decimal(str(montos['prima_navidad']))
        liquidacion.cesantias = Decimal(str(montos['cesantias']))
        liquidacion.intereses_cesantias = Decimal(str(montos['intereses_cesantias']))
        liquidacion.total_bruto = Decimal(str(montos['total_bruto']))
        liquidacion.total_neto = Decimal(str(montos['total_neto']))
        liquidacion.desglose_calculo = montos.get('desglose', {})
        liquidacion.save(update_fields=[
            'prima_vacaciones', 'bonificacion_servicios', 'bonificacion_recreacion',
            'vacaciones', 'prima_servicios', 'prima_navidad', 'cesantias',
            'intereses_cesantias', 'total_bruto', 'total_neto', 'desglose_calculo',
            'updated_at',
        ])

        return Response(
            LiquidacionPrestacionesDetailSerializer(liquidacion).data,
            status=status.HTTP_200_OK,
        )

    # ── Acciones de flujo (aprobar / pagar / anular) ──────────────

    @action(detail=True, methods=['post'])
    def aprobar(self, request, pk=None):
        """Cambia una liquidación de BORRADOR → APROBADA"""
        liquidacion = self.get_object()
        if liquidacion.estado != LiquidacionPrestaciones.EstadoLiquidacion.BORRADOR:
            return Response(
                {'detail': f'Solo se puede aprobar una liquidación en estado Borrador (actual: {liquidacion.get_estado_display()}).'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        liquidacion.estado = LiquidacionPrestaciones.EstadoLiquidacion.APROBADA
        liquidacion.save(update_fields=['estado', 'updated_at'])
        return Response(
            LiquidacionPrestacionesDetailSerializer(liquidacion).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=['post'])
    def pagar(self, request, pk=None):
        """
        Genera documentos presupuestales (CDP → RP → OP) y cambia la liquidación
        de APROBADA → EN_PAGO.

        Los PPs se crean más tarde cuando tesorería confirma cada pago individual
        (endpoint confirmar-pago), garantizando numeración cronológicamente correcta.
        """
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalService,
        )

        liquidacion = self.get_object()
        if liquidacion.estado != LiquidacionPrestaciones.EstadoLiquidacion.APROBADA:
            return Response(
                {'detail': f'Solo se puede pagar una liquidación en estado Aprobada (actual: {liquidacion.get_estado_display()}).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Generar CDP + RP + OP (sin PPs — se crean al confirmar pago)
        servicio = IntegracionPresupuestalService()
        try:
            docs = servicio.generar_presupuesto_liquidacion_individual(
                liquidacion=liquidacion,
                usuario=request.user,
            )
        except (ValueError, Exception) as exc:
            return Response(
                {'detail': f'Error al generar documentos presupuestales: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # EN_PAGO: documentos generados, pendiente confirmación de tesorería
        liquidacion.estado = LiquidacionPrestaciones.EstadoLiquidacion.EN_PAGO
        liquidacion.save(update_fields=['estado', 'updated_at'])

        data = LiquidacionPrestacionesDetailSerializer(liquidacion).data
        data['documentos_presupuestales'] = {
            'cdp': str(docs.get('cdp', '')),
            'rp': str(docs.get('rp', '')),
            'op': str(docs.get('op', '')),
            'advertencias': docs.get('advertencias', []),
        }
        return Response(data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'], url_path='estado-pagos')
    def estado_pagos(self, request, pk=None):
        """
        Consulta el estado de pago de cada prestación en una liquidación EN_PAGO.

        Retorna una lista de conceptos (OPDetalleRubro) con su estado:
        - PENDIENTE: aún no tiene PP confirmado
        - PAGADO: ya fue confirmado por tesorería (incluye datos del PP)

        El tesorero puede confirmar cada concepto en fechas distintas.
        """
        from apps.nomina.infrastructure.models.configuracion_rubros import (
            ConfiguracionRubroNomina,
            GrupoGasto,
        )
        from apps.presupuestal.infrastructure.models import (
            EstadoPP,
            ObligacionPresupuestal,
            PPDetalleRubro,
        )

        liquidacion = self.get_object()

        op = ObligacionPresupuestal.objects.filter(
            documento_tipo='NOMINA',
            documento_numero=f'LIQ-{liquidacion.pk}',
            empresa=liquidacion.empresa,
        ).first()

        if not op:
            return Response({
                'liquidacion_id': liquidacion.pk,
                'estado_liquidacion': liquidacion.estado,
                'total_prestaciones': '0',
                'total_pagado': '0',
                'total_pendiente': '0',
                'conceptos': [],
            })

        # Construir mapa detalle_op_id → PP (excluir anulados)
        pp_por_detalle: dict = {}
        for pp_det in PPDetalleRubro.objects.filter(
            pp__op=op,
            pp__empresa=liquidacion.empresa,
        ).exclude(pp__estado=EstadoPP.ANULADO).select_related('pp'):
            pp_por_detalle[pp_det.op_detalle_rubro_id] = pp_det.pp

        # Construir mapa rubro_id → grupo label via configuración
        configs = ConfiguracionRubroNomina.objects.filter(
            empresa=liquidacion.empresa,
            rubro__in=op.detalles_rubro.values_list('rubro_presupuestal_id', flat=True),
        ).select_related('rubro')
        concepto_por_rubro: dict = {
            c.rubro_id: GrupoGasto(c.grupo).label for c in configs
        }

        detalles_op = op.detalles_rubro.select_related('rubro_presupuestal').all()

        conceptos = []
        total = sum(d.valor for d in detalles_op)
        total_pagado_val = 0

        for det_op in detalles_op:
            pp = pp_por_detalle.get(det_op.pk)
            rubro_label = concepto_por_rubro.get(
                det_op.rubro_presupuestal_id,
                det_op.rubro_presupuestal.nombre_cuenta,
            )
            concepto_label = f'{rubro_label} — {liquidacion.empleado}'

            if pp:
                total_pagado_val += int(det_op.valor)

            conceptos.append({
                'detalle_op_id': det_op.pk,
                'concepto': concepto_label,
                'valor': str(det_op.valor),
                'estado': pp.estado if pp else 'PENDIENTE',
                'pp_id': pp.pk if pp else None,
                'numero_pp': pp.numero_pp if pp else None,
                'fecha_pago': str(pp.fecha_expedicion) if pp and pp.fecha_expedicion else None,
                'numero_comprobante': pp.numero_comprobante_pago if pp else None,
            })

        return Response({
            'liquidacion_id': liquidacion.pk,
            'estado_liquidacion': liquidacion.estado,
            'total_prestaciones': str(total),
            'total_pagado': str(total_pagado_val),
            'total_pendiente': str(int(total) - total_pagado_val),
            'conceptos': conceptos,
        })

    @action(detail=True, methods=['post'], url_path='confirmar-pago')
    def confirmar_pago(self, request, pk=None):
        """
        Tesorero confirma el pago de uno o más prestaciones de una liquidación EN_PAGO.

        En este momento se crea el PP con su número consecutivo real y la fecha
        efectiva del pago, garantizando la integridad de la numeración cronológica.

        Body JSON:
          - detalle_op_ids (list[int]): IDs de OPDetalleRubro a pagar.
          - fecha_pago (str YYYY-MM-DD, opcional): Fecha efectiva. Default: hoy.
          - medio_pago (str, opcional): Medio de pago. Default: TRANSFERENCIA.
          - numero_comprobante (str, opcional): Referencia bancaria.
          - observaciones (str, opcional): Notas del tesorero.

        Cuando todos los conceptos quedan confirmados, la liquidación pasa a PAGADA.
        """
        from apps.nomina.application.services.integracion_presupuestal_service import (
            IntegracionPresupuestalNominaService,
        )
        from apps.nomina.infrastructure.models.configuracion_rubros import (
            ConfiguracionRubroNomina,
            GrupoGasto,
        )
        from apps.presupuestal.infrastructure.models import (
            EstadoPP,
            ObligacionPresupuestal,
            OPDetalleRubro,
            PagoPresupuestal,
            PPDetalleRubro,
        )
        from apps.presupuestal.infrastructure.models.pagos.pago_model import MedioPago

        liquidacion = self.get_object()
        if liquidacion.estado != LiquidacionPrestaciones.EstadoLiquidacion.EN_PAGO:
            return Response(
                {'detail': f'Solo se pueden confirmar pagos de liquidaciones en estado En Pago (actual: {liquidacion.get_estado_display()}).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        detalle_op_ids = request.data.get('detalle_op_ids', [])
        if not detalle_op_ids:
            return Response(
                {'detail': 'Debe indicar los IDs de los conceptos a pagar (detalle_op_ids).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validar parámetros
        fecha_pago_raw = request.data.get('fecha_pago')
        medio_pago_raw = request.data.get('medio_pago', 'TRANSFERENCIA')
        numero_comprobante = request.data.get('numero_comprobante', '')
        observaciones = request.data.get('observaciones', '')

        medios_validos = [m.value for m in MedioPago]
        if medio_pago_raw not in medios_validos:
            return Response(
                {'detail': f'Medio de pago inválido: {medio_pago_raw}. Opciones: {medios_validos}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if fecha_pago_raw:
            try:
                fecha_pago = date.fromisoformat(fecha_pago_raw)
            except ValueError:
                return Response(
                    {'detail': f'Formato de fecha inválido: {fecha_pago_raw}. Use YYYY-MM-DD.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            fecha_pago = date.today()

        # Localizar la OP de esta liquidación
        op = ObligacionPresupuestal.objects.filter(
            documento_tipo='NOMINA',
            documento_numero=f'LIQ-{liquidacion.pk}',
            empresa=liquidacion.empresa,
        ).first()
        if not op:
            return Response(
                {'detail': 'No se encontró OP para esta liquidación. Verifique que se generaron los documentos presupuestales.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        empresa = liquidacion.empresa
        vigencia = op.vigencia_fiscal

        # Mapa rubro_id → concepto label
        configs = ConfiguracionRubroNomina.objects.filter(
            empresa=empresa,
            rubro__in=op.detalles_rubro.values_list('rubro_presupuestal_id', flat=True),
        )
        concepto_por_rubro: dict = {
            c.rubro_id: GrupoGasto(c.grupo).label for c in configs
        }

        confirmados = []
        errores = []

        with transaction.atomic():
            for det_id in detalle_op_ids:
                try:
                    det_op = OPDetalleRubro.objects.select_related('rubro_presupuestal').get(
                        pk=det_id,
                        op=op,
                    )
                except OPDetalleRubro.DoesNotExist:
                    errores.append(f'Concepto {det_id}: no pertenece a esta liquidación.')
                    continue

                # Verificar que no tenga ya un PP activo
                if PPDetalleRubro.objects.filter(
                    op_detalle_rubro=det_op,
                ).exclude(pp__estado=EstadoPP.ANULADO).exists():
                    errores.append(
                        f'Concepto {det_op.rubro_presupuestal.nombre}: ya tiene un pago registrado.'
                    )
                    continue

                rubro_label = concepto_por_rubro.get(
                    det_op.rubro_presupuestal_id,
                    det_op.rubro_presupuestal.nombre_cuenta,
                )
                concepto_label = f'{rubro_label} — {liquidacion.empleado}'

                # Crear PP AHORA con número consecutivo real
                numero_pp = IntegracionPresupuestalNominaService._generar_numero_pp(empresa, vigencia)
                pp = PagoPresupuestal.objects.create(
                    numero_pp=numero_pp,
                    vigencia_fiscal=vigencia,
                    empresa=empresa,
                    op=op,
                    valor_pago=det_op.valor,
                    concepto_pago=concepto_label,
                    medio_pago=medio_pago_raw,
                    estado=EstadoPP.ELABORADO,
                    fecha_expedicion=fecha_pago,
                    numero_comprobante_pago=numero_comprobante or None,
                    observaciones=observaciones or None,
                    created_by=request.user,
                )
                PPDetalleRubro.objects.create(
                    pp=pp,
                    rubro_presupuestal=det_op.rubro_presupuestal,
                    op_detalle_rubro=det_op,
                    valor=det_op.valor,
                    created_by=request.user,
                )
                try:
                    pp.confirmar_pago(request.user)
                    confirmados.append({
                        'numero_pp': pp.numero_pp,
                        'concepto': concepto_label,
                        'valor': str(det_op.valor),
                        'fecha_pago': str(fecha_pago),
                    })
                except Exception as exc:
                    errores.append(f'{rubro_label}: {exc}')

        # ¿Todos los conceptos de la OP están pagados?
        total_op = op.detalles_rubro.count()
        total_pagados = PPDetalleRubro.objects.filter(
            op_detalle_rubro__op=op,
            pp__estado=EstadoPP.PAGADO,
        ).count()
        todos_pagados = (total_pagados == total_op) and total_op > 0

        if todos_pagados and not errores:
            liquidacion.estado = LiquidacionPrestaciones.EstadoLiquidacion.PAGADA
            liquidacion.fecha_procesamiento = fecha_pago
            liquidacion.save(update_fields=['estado', 'fecha_procesamiento', 'updated_at'])

            # Generar comprobante de egreso inmutable
            self._generar_comprobante_egreso_liquidacion(
                liquidacion, empresa, op, fecha_pago, request.user,
            )

        liquidacion.refresh_from_db(fields=['estado'])
        return Response({
            'confirmados': confirmados,
            'errores': errores,
            'fecha_pago': str(fecha_pago),
            'estado_liquidacion': liquidacion.estado,
            'todos_pagados': todos_pagados,
        })

    def _generar_comprobante_egreso_liquidacion(self, liquidacion, empresa, op, fecha_pago, usuario):
        """
        Genera un ComprobanteEgresoNomina INMUTABLE para una liquidación
        individual de prestaciones al confirmar el pago completo.

        Crea el registro con snapshot JSON completo (entidad, tercero, items,
        descuentos, firmantes, info de pago, cadena presupuestal).
        """
        import logging

        from apps.contabilidad.infrastructure.models import (
            ComprobanteEgresoNomina,
            EstadoEgresoNomina,
            FirmanteComprobanteEgreso,
            TipoComprobanteEgreso,
        )
        from apps.presupuestal.infrastructure.models import (
            PagoPresupuestal,
        )
        from apps.presupuestal.infrastructure.models.pagos.pago_model import EstadoPP
        from django.db.models import Max
        logger = logging.getLogger(__name__)

        # No regenerar si ya existe
        if ComprobanteEgresoNomina.objects.filter(
            liquidacion_prestaciones=liquidacion, generado=True,
        ).exists():
            return

        # Datos de la entidad
        entidad = {
            'razon_social': empresa.razon_social or empresa.nombre,
            'nit': empresa.nit,
            'direccion': empresa.direccion or '',
            'telefono': empresa.telefono or '',
            'logotipo_url': getattr(empresa, 'logotipo_url', None),
        }

        # Datos del tercero (empleado)
        empleado = liquidacion.empleado
        benef = getattr(empleado, 'beneficiario', None)
        if benef:
            nombre_completo = (
                benef.nombre_completo if hasattr(benef, 'nombre_completo')
                else f'{benef.primer_nombre} {benef.primer_apellido}'.strip()
            )
            tercero = {
                'nombre': nombre_completo,
                'identificacion': f'{benef.get_tipo_identificacion_display()} {benef.numero_identificacion}',
                'direccion': benef.direccion or '',
            }
        else:
            tercero = {
                'nombre': str(empleado),
                'identificacion': '',
                'direccion': '',
            }

        # Firmantes — switch E3: lee de ResponsableSistema o ResponsableDocumento.
        from apps.configuracion.firmantes_service import obtener_firmantes
        firmantes = obtener_firmantes(empresa, tipo_documento='COMPROBANTE_EGRESO', max_firmantes=3)

        # Items del egreso (rubros de la OP)
        from apps.presupuestal.infrastructure.models.op.op_detalle_rubro_model import OPDetalleRubro
        detalles_op = OPDetalleRubro.objects.filter(op=op).select_related('rubro_presupuestal')
        items = []
        total_credito = 0
        for d in detalles_op:
            valor = float(d.valor)
            items.append({
                'codigo': d.rubro_presupuestal.codigo_completo or str(d.rubro_presupuestal.id),
                'nombre': d.rubro_presupuestal.nombre_cuenta or d.rubro_presupuestal.nombre or '',
                'doc_afectado': 'Obligación Pptal',
                'numero_doc': op.numero_op,
                'credito': valor,
                'contracredito': 0,
            })
            total_credito += valor

        # Descuentos
        descuentos = []
        if liquidacion.deducciones and float(liquidacion.deducciones) > 0:
            descuentos.append({
                'concepto': 'Deducciones de ley',
                'valor': m2(liquidacion.deducciones),
            })

        # Info de pago desde el primer PP pagado
        pps_pagados = PagoPresupuestal.objects.filter(
            op=op, estado=EstadoPP.PAGADO,
        ).order_by('numero_pp')
        pp_primero = pps_pagados.first()
        info_pago = None
        if pp_primero:
            MEDIO_DISPLAY = {
                'TRANSFERENCIA': 'Transferencia Bancaria',
                'CHEQUE': 'Cheque',
                'CONSIGNACION': 'Consignación Bancaria',
                'EFECTIVO': 'Efectivo',
                'NOTA_CREDITO': 'Nota Crédito',
            }
            info_pago = {
                'medio_pago': pp_primero.medio_pago or 'TRANSFERENCIA',
                'medio_pago_display': MEDIO_DISPLAY.get(pp_primero.medio_pago, 'Transferencia Bancaria'),
            }
            if benef and benef.numero_cuenta:
                info_pago.update({
                    'banco': str(benef.banco) if benef.banco else '',
                    'tipo_cuenta': benef.tipo_cuenta or 'AHORROS',
                    'numero_cuenta': benef.numero_cuenta,
                    'titular_cuenta': tercero['nombre'],
                })

        # Cadena presupuestal
        cadena = {}
        rp = getattr(op, 'rp', None)
        if rp:
            cadena['rp'] = {'numero': rp.numero_rp, 'fecha': str(rp.fecha_expedicion) if rp.fecha_expedicion else ''}
            cdp = getattr(rp, 'cdps', None)
            if cdp:
                primer_cdp = cdp.first() if hasattr(cdp, 'first') else None
                if primer_cdp:
                    cdp_obj = primer_cdp.cdp
                    cadena['cdp'] = {'numero': cdp_obj.numero_cdp, 'fecha': str(cdp_obj.fecha_expedicion) if cdp_obj.fecha_expedicion else ''}
        cadena['op'] = {'numero': op.numero_op, 'fecha': str(op.fecha_expedicion) if op.fecha_expedicion else ''}
        if pp_primero:
            cadena['pp'] = {'numero': pp_primero.numero_pp, 'fecha': str(pp_primero.fecha_expedicion) if pp_primero.fecha_expedicion else ''}

        # Afectación presupuestal
        afectacion = []
        if rp:
            for d in detalles_op:
                afectacion.append({
                    'cdp_numero': cadena.get('cdp', {}).get('numero', ''),
                    'rp_numero': rp.numero_rp,
                    'rubro_codigo': d.rubro_presupuestal.codigo_completo or '',
                    'rubro_nombre': d.rubro_presupuestal.nombre_cuenta or d.rubro_presupuestal.nombre or '',
                    'valor': m2(d.valor),
                })

        # Concepto
        tipo_display = liquidacion.get_tipo_display()
        concepto = f'PAGO PRESTACIONES SOCIALES — {tipo_display.upper()} — {empleado}'

        # Número de CE
        ultimo_numero = ComprobanteEgresoNomina.objects.filter(
            empresa=empresa,
        ).aggregate(Max('numero'))['numero__max'] or 0
        numero = ultimo_numero + 1

        fecha_str = fecha_pago.strftime('%Y-%m-%d') if hasattr(fecha_pago, 'strftime') else str(fecha_pago)

        # Snapshot completo
        datos = {
            'tipo_comprobante': 'empleado',
            'empleado_id': empleado.id,
            'entidad': entidad,
            'numero_comprobante': str(numero),
            'fecha': fecha_str,
            'tercero': tercero,
            'numero_egreso_presupuestal': str(numero),
            'concepto': concepto,
            'items': items,
            'total_credito': total_credito,
            'total_contracredito': 0,
            'tipo_descuentos': 'DESCUENTOS' if descuentos else 'NINGUNO',
            'descuentos': descuentos,
            'neto_pagar': m2(liquidacion.total_neto),
            'firmantes': firmantes,
            'info_pago': info_pago,
            'cadena_presupuestal': cadena,
            'afectacion_presupuestal': afectacion,
            'inmutable': True,
            'generado_por': {
                'nombre': usuario.get_full_name() or usuario.email,
                'email': usuario.email,
                'fecha_generacion': fecha_str,
            },
        }

        ce = ComprobanteEgresoNomina.objects.create(
            empresa=empresa,
            liquidacion_prestaciones=liquidacion,
            pago_presupuestal=pp_primero,
            tipo_comprobante=TipoComprobanteEgreso.INDIVIDUAL,
            empleado=empleado,
            numero=numero,
            fecha=fecha_pago,
            concepto=concepto,
            estado=EstadoEgresoNomina.PAGADO,
            total_devengados=liquidacion.total_bruto,
            total_deducciones=liquidacion.deducciones,
            total_neto=liquidacion.total_neto,
            datos_comprobante=datos,
            generado=True,
            creado_por=usuario,
        )

        # Registrar firmantes
        for idx, f in enumerate(firmantes):
            FirmanteComprobanteEgreso.objects.create(
                comprobante=ce,
                nombre=f['nombre'],
                cargo=f['cargo'],
                orden=idx + 1,
            )

        logger.info(
            'ComprobanteEgresoNomina #%d generado para liquidación prestaciones %d (empleado: %s)',
            numero, liquidacion.pk, empleado,
        )

    @action(detail=True, methods=['get'])
    def resolucion(self, request, pk=None):
        """
        Genera la Resolución de liquidación de prestaciones sociales.

        Query params:
          - formato: 'pdf' (default) | 'html'
          - numero_resolucion: texto libre, p.ej. '025-2025'
          - fecha_resolucion: YYYY-MM-DD (default: hoy)
        """
        from apps.nomina.application.services.resolucion_prestaciones_service import (
            generar_pdf,
            renderizar_html,
        )
        from django.http import HttpResponse

        liquidacion = self.get_object()

        if not liquidacion.desglose_calculo:
            return Response(
                {
                    'detail': (
                        'Esta liquidación no tiene desglose de cálculo guardado. '
                        'Solo liquidaciones creadas en la versión actual soportan resolución.'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        numero_resolucion = request.query_params.get('numero_resolucion')
        fecha_resolucion_raw = request.query_params.get('fecha_resolucion')
        formato = request.query_params.get('formato', 'pdf').lower()

        fecha_resolucion = None
        if fecha_resolucion_raw:
            try:
                fecha_resolucion = date.fromisoformat(fecha_resolucion_raw)
            except ValueError:
                return Response(
                    {'detail': f'Formato de fecha inválido: {fecha_resolucion_raw}. Use YYYY-MM-DD.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        try:
            if formato == 'html':
                html = renderizar_html(liquidacion, numero_resolucion, fecha_resolucion)
                return HttpResponse(html, content_type='text/html; charset=utf-8')

            pdf_bytes = generar_pdf(liquidacion, numero_resolucion, fecha_resolucion)
            nombre_archivo = f'resolucion_prestaciones_{liquidacion.pk}.pdf'
            response = HttpResponse(pdf_bytes, content_type='application/pdf')
            response['Content-Disposition'] = f'inline; filename="{nombre_archivo}"'
            return response

        except ValueError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except RuntimeError as exc:
            # WeasyPrint no disponible → fallback automático a HTML
            import logging as _log; _log.getLogger(__name__).warning('PDF no disponible, sirviendo HTML: %s', exc)
            try:
                html = renderizar_html(liquidacion, numero_resolucion, fecha_resolucion)
                response = HttpResponse(html, content_type='text/html; charset=utf-8')
                response['X-PDF-Fallback'] = 'true'
                return response
            except Exception as inner_exc:
                return Response(
                    {'detail': f'No se pudo generar la resolución: {inner_exc}'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

    @action(detail=True, methods=['get'], url_path='comprobante-pago')
    def comprobante_pago(self, request, pk=None):
        """
        Genera el Comprobante de Pago de prestaciones sociales.

        Muestra los PPs confirmados vinculados a esta liquidación.

        Query params:
          - formato: 'pdf' (default) | 'html'
        """
        from apps.nomina.application.services.comprobante_pago_prestaciones_service import (
            generar_pdf,
            renderizar_html,
        )

        liquidacion = self.get_object()
        formato = request.query_params.get('formato', 'pdf').lower()

        try:
            if formato == 'html':
                html = renderizar_html(liquidacion)
                return HttpResponse(html, content_type='text/html; charset=utf-8')

            pdf_bytes = generar_pdf(liquidacion)
            nombre_archivo = f'comprobante_pago_prestaciones_{liquidacion.pk}.pdf'
            response = HttpResponse(pdf_bytes, content_type='application/pdf')
            response['Content-Disposition'] = f'inline; filename="{nombre_archivo}"'
            return response

        except RuntimeError as exc:
            import logging as _log
            _log.getLogger(__name__).warning('PDF no disponible, sirviendo HTML: %s', exc)
            try:
                html = renderizar_html(liquidacion)
                response = HttpResponse(html, content_type='text/html; charset=utf-8')
                response['X-PDF-Fallback'] = 'true'
                return response
            except Exception as inner_exc:
                return Response(
                    {'detail': f'No se pudo generar el comprobante: {inner_exc}'},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

    # ──────────────────────────────────────────────────────────────────────────
    # COMPROBANTE DE EGRESO (datos para impresión — prestaciones individuales)
    # GET /nomina/liquidaciones-prestaciones/{id}/comprobante-egreso/
    # ──────────────────────────────────────────────────────────────────────────
    @action(detail=True, methods=['get'], url_path='comprobante-egreso')
    def comprobante_egreso(self, request, pk=None):
        """
        Retorna los datos del Comprobante de Egreso de una liquidación individual.

        - Si la liquidación está PAGADA y el comprobante fue generado como
          inmutable, retorna el snapshot almacenado en BD (inmutable).
        - Si la liquidación está EN_PAGO, genera una vista previa (no inmutable).

        Solo disponible para liquidaciones en estado EN_PAGO o PAGADA.
        """
        from apps.contabilidad.infrastructure.models import ComprobanteEgresoNomina
        from apps.presupuestal.infrastructure.models import (
            ObligacionPresupuestal,
        )
        from apps.presupuestal.infrastructure.models.op.op_detalle_rubro_model import OPDetalleRubro

        liquidacion = self.get_object()
        empresa = get_user_empresa(request)

        estados_validos = [
            LiquidacionPrestaciones.EstadoLiquidacion.EN_PAGO,
            LiquidacionPrestaciones.EstadoLiquidacion.PAGADA,
        ]
        if liquidacion.estado not in estados_validos:
            return Response(
                {'error': 'El comprobante de egreso solo está disponible para liquidaciones en estado En Pago o Pagada.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ── CASO 1: Comprobante inmutable ya generado (post-pago) ──
        ce_inmutable = ComprobanteEgresoNomina.objects.filter(
            liquidacion_prestaciones=liquidacion,
            empresa=empresa,
            generado=True,
        ).first()

        if ce_inmutable:
            return Response({
                'liquidacion_id': liquidacion.pk,
                'estado': liquidacion.estado,
                'inmutable': True,
                'comprobantes': [ce_inmutable.datos_comprobante],
            })

        # ── CASO 2: Vista previa (liquidación en pago, aún no confirmado todo) ──
        entidad = {
            'razon_social': empresa.razon_social or empresa.nombre,
            'nit': empresa.nit,
            'direccion': empresa.direccion or '',
            'telefono': empresa.telefono or '',
            'logotipo_url': getattr(empresa, 'logotipo_url', None),
        }

        empleado = liquidacion.empleado
        benef = getattr(empleado, 'beneficiario', None)
        if benef:
            nombre_completo = (
                benef.nombre_completo if hasattr(benef, 'nombre_completo')
                else f'{benef.primer_nombre} {benef.primer_apellido}'.strip()
            )
            tercero = {
                'nombre': nombre_completo,
                'identificacion': f'{benef.get_tipo_identificacion_display()} {benef.numero_identificacion}',
                'direccion': benef.direccion or '',
            }
        else:
            tercero = {'nombre': str(empleado), 'identificacion': '', 'direccion': ''}

        # Firmantes — switch E3: lee de ResponsableSistema o ResponsableDocumento.
        from apps.configuracion.firmantes_service import obtener_firmantes
        firmantes = obtener_firmantes(empresa, tipo_documento='LIQUIDACION_LABORAL', max_firmantes=3)

        # OP vinculada
        op = ObligacionPresupuestal.objects.filter(
            documento_tipo='NOMINA',
            documento_numero=f'LIQ-{liquidacion.pk}',
            empresa=empresa,
        ).first()

        items = []
        total_credito = 0
        cadena = {}
        afectacion = []

        if op:
            detalles_op = OPDetalleRubro.objects.filter(op=op).select_related('rubro_presupuestal')
            for d in detalles_op:
                valor = float(d.valor)
                items.append({
                    'codigo': d.rubro_presupuestal.codigo_completo or str(d.rubro_presupuestal.id),
                    'nombre': d.rubro_presupuestal.nombre_cuenta or d.rubro_presupuestal.nombre or '',
                    'doc_afectado': 'Obligación Pptal',
                    'numero_doc': op.numero_op,
                    'credito': valor,
                    'contracredito': 0,
                })
                total_credito += valor

            cadena['op'] = {'numero': op.numero_op, 'fecha': str(op.fecha_expedicion) if op.fecha_expedicion else ''}
            rp = getattr(op, 'rp', None)
            if rp:
                cadena['rp'] = {'numero': rp.numero_rp, 'fecha': str(rp.fecha_expedicion) if rp.fecha_expedicion else ''}
                cdps = getattr(rp, 'cdps', None)
                if cdps:
                    primer_cdp = cdps.first() if hasattr(cdps, 'first') else None
                    if primer_cdp:
                        cdp_obj = primer_cdp.cdp
                        cadena['cdp'] = {'numero': cdp_obj.numero_cdp, 'fecha': str(cdp_obj.fecha_expedicion) if cdp_obj.fecha_expedicion else ''}
                for d in detalles_op:
                    afectacion.append({
                        'cdp_numero': cadena.get('cdp', {}).get('numero', ''),
                        'rp_numero': rp.numero_rp,
                        'rubro_codigo': d.rubro_presupuestal.codigo_completo or '',
                        'rubro_nombre': d.rubro_presupuestal.nombre_cuenta or d.rubro_presupuestal.nombre or '',
                        'valor': m2(d.valor),
                    })

        descuentos = []
        if liquidacion.deducciones and float(liquidacion.deducciones) > 0:
            descuentos.append({'concepto': 'Deducciones de ley', 'valor': m2(liquidacion.deducciones)})

        tipo_display = liquidacion.get_tipo_display()
        concepto = f'PAGO PRESTACIONES SOCIALES — {tipo_display.upper()} — {empleado}'
        fecha_str = str(liquidacion.fecha_liquidacion)

        preview = {
            'tipo_comprobante': 'empleado',
            'empleado_id': empleado.id,
            'entidad': entidad,
            'numero_comprobante': 'BORRADOR',
            'fecha': fecha_str,
            'tercero': tercero,
            'numero_egreso_presupuestal': '',
            'concepto': concepto,
            'items': items,
            'total_credito': total_credito,
            'total_contracredito': 0,
            'tipo_descuentos': 'DESCUENTOS' if descuentos else 'NINGUNO',
            'descuentos': descuentos,
            'neto_pagar': m2(liquidacion.total_neto),
            'firmantes': firmantes,
            'cadena_presupuestal': cadena,
            'afectacion_presupuestal': afectacion,
        }

        return Response({
            'liquidacion_id': liquidacion.pk,
            'estado': liquidacion.estado,
            'inmutable': False,
            'comprobantes': [preview],
        })

    @action(detail=True, methods=['post'])
    def anular(self, request, pk=None):
        """Anula una liquidación (desde BORRADOR, APROBADA o EN_PAGO)"""
        liquidacion = self.get_object()
        estados_anulables = [
            LiquidacionPrestaciones.EstadoLiquidacion.BORRADOR,
            LiquidacionPrestaciones.EstadoLiquidacion.APROBADA,
            LiquidacionPrestaciones.EstadoLiquidacion.EN_PAGO,
        ]
        if liquidacion.estado not in estados_anulables:
            return Response(
                {'detail': f'Solo se puede anular una liquidación en estado Borrador, Aprobada o En Pago (actual: {liquidacion.get_estado_display()}).'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        liquidacion.estado = LiquidacionPrestaciones.EstadoLiquidacion.ANULADA
        liquidacion.observaciones = (liquidacion.observaciones or '') + f'\nAnulada por {request.user.email} el {date.today()}'
        liquidacion.save(update_fields=['estado', 'observaciones', 'updated_at'])
        return Response(
            LiquidacionPrestacionesDetailSerializer(liquidacion).data,
            status=status.HTTP_200_OK,
        )

    # ── Retroactivo de prestaciones ───────────────────────────────

    @action(detail=False, methods=['post'], url_path='retroactivo/simular')
    def simular_retroactivo(self, request):
        """Simula la reliquidación de prestaciones por retroactivo sin persistir"""
        from apps.nomina.application.use_cases.prestaciones_use_cases import (
            ReliquidarPrestacionesPorRetroactivoUseCase,
        )
        serializer = RetroactivoPrestacionesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        use_case = ReliquidarPrestacionesPorRetroactivoUseCase(
            empresa_id=get_user_empresa(request).id,
            **serializer.validated_data,
        )
        resultado = use_case.simular()
        return Response(resultado, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='retroactivo/aplicar')
    def aplicar_retroactivo(self, request):
        """Aplica la reliquidación de prestaciones por retroactivo (persiste)"""
        from apps.nomina.application.use_cases.prestaciones_use_cases import (
            ReliquidarPrestacionesPorRetroactivoUseCase,
        )
        serializer = RetroactivoPrestacionesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        use_case = ReliquidarPrestacionesPorRetroactivoUseCase(
            empresa_id=get_user_empresa(request).id,
            **serializer.validated_data,
        )
        liq_ajuste = use_case.ejecutar()
        return Response(
            LiquidacionPrestacionesDetailSerializer(liq_ajuste).data,
            status=status.HTTP_201_CREATED,
        )


# ===================================================================
# VIEWSET: Retroactivos
# ===================================================================

class SimulacionRetroactivoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para simulaciones de retroactivos salariales.
    
    Flujo completo:
    1. POST /retroactivos/simulaciones/            → Crear simulación (BORRADOR)
    2. POST /retroactivos/simulaciones/{id}/simular/  → Ejecutar cálculo (SIMULADO)
    3. POST /retroactivos/simulaciones/{id}/aprobar/  → Aprobar (APROBADO)
    4. POST /retroactivos/simulaciones/{id}/liquidar/ → Liquidar + generar CDP/RP/OP/PP/CE (APLICADO)
    5. POST /retroactivos/simulaciones/{id}/cancelar/ → Cancelar (CANCELADO)
    """
    permission_classes = [IsAuthenticated, HasEmpresa]

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        return SimulacionRetroactivo.objects.filter(
            empresa_id=empresa.id,
        ).order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'list':
            return SimulacionRetroactivoListSerializer
        elif self.action == 'create':
            return SimulacionRetroactivoCreateSerializer
        return SimulacionRetroactivoDetailSerializer

    def create(self, request, *args, **kwargs):
        """Crea la simulación y responde con el DetailSerializer completo."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        response_serializer = SimulacionRetroactivoDetailSerializer(
            serializer.instance,
            context=self.get_serializer_context(),
        )
        headers = self.get_success_headers(response_serializer.data)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def perform_create(self, serializer):
        """Crea una simulación en estado BORRADOR."""
        empresa = get_user_empresa(self.request)
        data = serializer.validated_data

        from apps.nomina.application.use_cases.retroactivos_use_cases import (
            ConfiguracionAumento,
            CrearSimulacionRetroactivoUseCase,
        )

        fecha_desde = data['fecha_desde']
        fecha_hasta = data.get('fecha_hasta', date.today())

        configuracion = ConfiguracionAumento(
            tipo=data.get('tipo_aumento', 'porcentaje_uniforme'),
            fecha_vigencia=fecha_desde,
            fecha_decreto=data.get('fecha_decreto', fecha_desde),
            numero_decreto=data.get('numero_decreto'),
            porcentaje_aumento=data.get('porcentaje_aumento'),
            nuevo_smlmv=data.get('nuevo_smlmv'),
            nuevo_auxilio_transporte=data.get('nuevo_auxilio_transporte'),
            incluir_retirados=data.get('incluir_retirados', False),
            porcentaje_auxilio_transporte=data.get('porcentaje_auxilio_transporte'),
            porcentaje_subsidio_alimentacion=data.get('porcentaje_subsidio_alimentacion'),
            porcentaje_auxilio_conectividad=data.get('porcentaje_auxilio_conectividad'),
        )

        use_case = CrearSimulacionRetroactivoUseCase(
            empresa_id=empresa.id,
            configuracion=configuracion,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
            nombre=data.get('nombre', f'Retroactivo {fecha_desde}'),
            descripcion=data.get('descripcion', ''),
            empleado_ids=data.get('empleado_ids', []),
            usuario_id=self.request.user.id,
        )

        from django.core.exceptions import ValidationError as DjangoValidationError
        try:
            simulacion = use_case.ejecutar()
        except DjangoValidationError as exc:
            # Convertir django.core.exceptions.ValidationError → DRF ValidationError
            # para que la respuesta sea JSON estructurado y no una cadena cruda
            raise serializers.ValidationError(
                {'detail': exc.messages[0] if exc.messages else str(exc)}
            )

        serializer.instance = simulacion

    def destroy(self, request, *args, **kwargs):
        """
        Elimina una simulación de retroactivo.
        Solo permitido para estados: borrador, simulado, error, cancelado.
        Estados aprobado/revision → usar POST /cancelar/ para preservar auditoría.
        Estados aplicado/aplicando → bloqueado (documentos presupuestales ya generados).
        """
        simulacion = self.get_object()
        estado = simulacion.estado

        ESTADOS_BLOQUEADOS = {'aplicado', 'aplicando'}
        ESTADOS_SOLO_CANCELAR = {'aprobado', 'revision'}

        if estado in ESTADOS_BLOQUEADOS:
            return Response(
                {
                    'error': (
                        f'No se puede eliminar una simulación en estado "{estado}". '
                        'Ya existen documentos presupuestales generados. '
                        'Si necesita revertir, anule los documentos primero.'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if estado in ESTADOS_SOLO_CANCELAR:
            return Response(
                {
                    'error': (
                        f'No se puede eliminar una simulación en estado "{estado}". '
                        'Use POST /cancelar/ para preservar la trazabilidad de la aprobación.'
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def simular(self, request, pk=None):
        """Ejecuta la simulación: calcula retroactivo por empleado."""
        from apps.nomina.application.use_cases.retroactivos_use_cases import (
            EjecutarSimulacionRetroactivoUseCase,
        )
        simulacion = self.get_object()
        use_case = EjecutarSimulacionRetroactivoUseCase(
            simulacion_id=simulacion.id,
            usuario_id=request.user.id,
        )
        resultado = use_case.ejecutar()
        return Response(resultado, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def aprobar(self, request, pk=None):
        """Aprueba una simulación revisada."""
        from apps.nomina.application.use_cases.retroactivos_use_cases import (
            AprobarSimulacionRetroactivoUseCase,
        )
        simulacion = self.get_object()
        serializer = AprobarSimulacionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        use_case = AprobarSimulacionRetroactivoUseCase(
            simulacion_id=simulacion.id,
            usuario_id=request.user.id,
            observaciones=serializer.validated_data.get('observaciones', ''),
        )
        resultado = use_case.ejecutar()
        return Response({
            'mensaje': 'Simulación aprobada exitosamente',
            'estado': resultado.estado,
        })

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def liquidar(self, request, pk=None):
        """
        Liquida el retroactivo aprobado y genera documentos presupuestales:
        CDP → RP → OP → PP → Comprobante de Egreso.
        
        Flujo idéntico al de aprobación de nómina regular.
        """
        simulacion = self.get_object()

        if simulacion.estado != 'aprobado':
            return Response(
                {'error': 'Solo se pueden liquidar simulaciones aprobadas'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        empresa = get_user_empresa(request)
        fecha_expedicion = request.data.get('fecha_expedicion')
        if fecha_expedicion:
            from datetime import datetime
            fecha_expedicion = datetime.strptime(fecha_expedicion, '%Y-%m-%d').date()
        else:
            fecha_expedicion = date.today()

        # 1. Aplicar retroactivo (actualizar salarios + crear históricos)
        from apps.nomina.application.use_cases.retroactivos_use_cases import (
            AplicarRetroactivoUseCase,
        )
        periodo_id = request.data.get('periodo_id')  # opcional
        apply_uc = AplicarRetroactivoUseCase(
            simulacion_id=simulacion.id,
            periodo_nomina_id=periodo_id,  # puede ser None
            usuario_id=request.user.id,
        )
        resultado_aplicacion = apply_uc.ejecutar()

        # 2. Generar documentos presupuestales (CDP→RP→OP→PP→CE)
        from apps.nomina.application.services.integracion_presupuestal_retroactivo_service import (
            IntegracionPresupuestalRetroactivoService,
        )
        servicio_presupuestal = IntegracionPresupuestalRetroactivoService()
        resultado_presupuestal = servicio_presupuestal.generar_documentos_retroactivo(
            simulacion=simulacion,
            usuario=request.user,
            fecha_expedicion=fecha_expedicion,
        )

        return Response({
            'mensaje': 'Retroactivo liquidado exitosamente',
            'simulacion_id': simulacion.id,
            'estado': simulacion.estado,
            'resultado_aplicacion': resultado_aplicacion,
            'parametros_actualizados': resultado_aplicacion.get('parametros_actualizados', {}),
            'documentos_presupuestales': {
                'cdp': resultado_presupuestal.get('cdp_numero'),
                'rp': resultado_presupuestal.get('rp_numero'),
                'op': resultado_presupuestal.get('op_numero'),
                'pp': resultado_presupuestal.get('pp_numero'),
                'cdp_patronal': resultado_presupuestal.get('cdp_patronal_numero'),
                'rp_patronal': resultado_presupuestal.get('rp_patronal_numero'),
                'op_patronal': resultado_presupuestal.get('op_patronal_numero'),
                'pp_patronal': resultado_presupuestal.get('pp_patronal_numero'),
                'comprobante_egreso': resultado_presupuestal.get('ce_numero'),
            },
            'advertencias': resultado_presupuestal.get('advertencias', []),
        })

    @action(detail=True, methods=['post'])
    def cancelar(self, request, pk=None):
        """Cancela una simulación."""
        from apps.nomina.application.use_cases.retroactivos_use_cases import (
            CancelarSimulacionRetroactivoUseCase,
        )
        simulacion = self.get_object()
        motivo = request.data.get('motivo', '')
        use_case = CancelarSimulacionRetroactivoUseCase(
            simulacion_id=simulacion.id,
            motivo=motivo,
            usuario_id=request.user.id,
        )
        resultado = use_case.ejecutar()
        return Response({
            'mensaje': 'Simulación cancelada',
            'estado': resultado.estado,
        })

    @action(detail=True, methods=['post'])
    def revertir(self, request, pk=None):
        """
        Revierte un retroactivo ya aplicado: anula documentos presupuestales
        (PP→OP→RP→CDP para TP1 y TP2), elimina el comprobante de egreso,
        restaura salarios y vuelve la simulación a estado 'aprobado'.
        """
        from apps.nomina.application.use_cases.retroactivos_use_cases import (
            RevertirRetroactivoAplicadoUseCase,
        )
        simulacion = self.get_object()
        motivo = request.data.get('motivo', 'Reversión para recálculo')
        use_case = RevertirRetroactivoAplicadoUseCase(
            simulacion_id=simulacion.id,
            motivo=motivo,
            usuario_id=request.user.id,
        )
        resultado = use_case.ejecutar()
        return Response({
            'mensaje': 'Retroactivo revertido exitosamente. Puede reliquidarlo nuevamente.',
            **resultado,
        })

    @action(detail=True, methods=['post'], url_path='devolver-borrador')
    def devolver_borrador(self, request, pk=None):
        """
        Devuelve una simulación aprobada al estado borrador para corregir
        parámetros (fechas, porcentaje) y re-simular. No aplica a 'aplicado'.
        """
        from apps.nomina.application.use_cases.retroactivos_use_cases import (
            DevolverRetroactivoABorradorUseCase,
        )
        simulacion = self.get_object()
        motivo = request.data.get('motivo', '')
        use_case = DevolverRetroactivoABorradorUseCase(
            simulacion_id=simulacion.id,
            motivo=motivo,
            usuario_id=request.user.id,
        )
        resultado = use_case.ejecutar()
        return Response({
            'mensaje': 'Simulación devuelta a borrador. Corrija los parámetros y re-simule.',
            'estado': resultado.estado,
        })

    @action(detail=True, methods=['get', 'post'], url_path='reajuste-prestaciones')
    def reajuste_prestaciones(self, request, pk=None):
        """
        GET: Retorna el cálculo de reajuste de prestaciones existente (si lo hay).
        POST: Calcula (o recalcula) el reajuste de prestaciones por retroactivo salarial.

        Aplica a simulaciones en estado 'aprobado' o 'aplicado'.

        Fórmula: reajuste = valor_pagado × (salario_nuevo - salario_anterior) / salario_anterior
        Aplica a todas las LiquidacionPrestaciones PAGADA o EN_PAGO cuya fecha_fin >= fecha_vigencia.
        """
        simulacion = self.get_object()

        if request.method == 'GET':
            try:
                reajuste = simulacion.reajuste_prestaciones
                return Response({
                    'id': reajuste.id,
                    'estado': reajuste.estado,
                    'total_reajuste': str(reajuste.total_reajuste),
                    'total_empleados': reajuste.total_empleados,
                    'detalle_empleados': reajuste.detalle_empleados,
                    'liquidaciones_generadas_ids': reajuste.liquidaciones_generadas_ids,
                    'fecha_calculo': reajuste.fecha_calculo,
                    'fecha_liquidacion': reajuste.fecha_liquidacion,
                })
            except ReajustePrestaciones.DoesNotExist:
                return Response(None, status=status.HTTP_200_OK)

        # POST: calcular / recalcular
        if simulacion.estado not in ('aprobado', 'aplicado'):
            return Response(
                {'error': 'Solo se puede calcular el reajuste para simulaciones aprobadas o aplicadas.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        from apps.nomina.application.use_cases.reajuste_prestaciones_use_cases import (
            CalcularReajustePrestacionesUseCase,
        )
        try:
            use_case = CalcularReajustePrestacionesUseCase(
                simulacion_id=simulacion.id,
                usuario_id=request.user.id,
            )
            reajuste = use_case.ejecutar()
            return Response({
                'mensaje': f'Reajuste calculado: {reajuste.total_empleados} empleados, '
                           f'${reajuste.total_reajuste:,.0f} total.',
                'id': reajuste.id,
                'estado': reajuste.estado,
                'total_reajuste': str(reajuste.total_reajuste),
                'total_empleados': reajuste.total_empleados,
                'detalle_empleados': reajuste.detalle_empleados,
                'fecha_calculo': reajuste.fecha_calculo,
            })
        except ValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='liquidar-reajuste-prestaciones')
    @transaction.atomic
    def liquidar_reajuste_prestaciones(self, request, pk=None):
        """
        Genera las liquidaciones de reajuste de prestaciones sociales (estado BORRADOR).

        Por cada empleado afectado crea una LiquidacionPrestaciones con
        tipo_ajuste=RETROACTIVO. El usuario continúa el flujo normal en
        Prestaciones Sociales → Individuales.

        Precondición: debe existir un ReajustePrestaciones.estado == 'calculado'.
        """
        simulacion = self.get_object()

        if simulacion.estado not in ('aprobado', 'aplicado'):
            return Response(
                {'error': 'Solo se puede liquidar el reajuste para simulaciones aprobadas o aplicadas.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        fecha_str = request.data.get('fecha_liquidacion')
        fecha_liquidacion = None
        if fecha_str:
            from datetime import datetime as dt
            fecha_liquidacion = dt.strptime(fecha_str, '%Y-%m-%d').date()

        from apps.nomina.application.use_cases.reajuste_prestaciones_use_cases import (
            LiquidarReajustePrestacionesUseCase,
        )
        try:
            use_case = LiquidarReajustePrestacionesUseCase(
                simulacion_id=simulacion.id,
                usuario_id=request.user.id,
                fecha_liquidacion=fecha_liquidacion,
            )
            resultado = use_case.ejecutar()
            return Response(resultado)
        except ValidationError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='generar-archivo-pila')
    def generar_archivo_pila(self, request, pk=None):
        """
        Genera archivo plano PILA tipo N (corrección) para un período específico.

        Solo disponible para simulaciones en estado 'aplicado'.
        Retorna un archivo de texto pipe-separated para carga en operador PILA.

        Body:
            periodo_corregido: str (YYYY-MM) — Mes a corregir
            numero_planilla_asociada: str — Número de planilla original
            fecha_pago_asociada: str (YYYY-MM-DD) — Fecha pago planilla original
        """
        from datetime import datetime as dt
        from decimal import Decimal

        from apps.nomina.domain.services.pila_n_service import GeneradorArchivoPILAN
        from django.http import HttpResponse as DjangoHttpResponse

        simulacion = self.get_object()

        if simulacion.estado != 'aplicado':
            return Response(
                {'error': 'Solo se puede generar archivo PILA N para retroactivos liquidados (estado: aplicado).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validar campos requeridos
        periodo_str = request.data.get('periodo_corregido')
        num_planilla = request.data.get('numero_planilla_asociada')
        fecha_pago_str = request.data.get('fecha_pago_asociada')

        errores = {}
        if not periodo_str:
            errores['periodo_corregido'] = 'Campo requerido (formato: YYYY-MM).'
        if not num_planilla:
            errores['numero_planilla_asociada'] = 'Campo requerido.'
        if not fecha_pago_str:
            errores['fecha_pago_asociada'] = 'Campo requerido (formato: YYYY-MM-DD).'
        if errores:
            return Response(errores, status=status.HTTP_400_BAD_REQUEST)

        # Parsear período
        try:
            periodo_parts = periodo_str.split('-')
            periodo_corregido = dt(int(periodo_parts[0]), int(periodo_parts[1]), 1).date()
        except (ValueError, IndexError):
            return Response(
                {'periodo_corregido': 'Formato inválido. Use YYYY-MM.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validar que el período esté dentro del rango del retroactivo
        if periodo_corregido < simulacion.fecha_desde.replace(day=1):
            return Response(
                {'periodo_corregido': f'El período debe ser posterior o igual a {simulacion.fecha_desde.strftime("%Y-%m")}'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        fecha_hasta_mes = simulacion.fecha_hasta.replace(day=1) if simulacion.fecha_hasta else None
        if fecha_hasta_mes and periodo_corregido > fecha_hasta_mes:
            return Response(
                {'periodo_corregido': f'El período debe ser anterior o igual a {simulacion.fecha_hasta.strftime("%Y-%m")}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Parsear fecha de pago
        try:
            fecha_pago_asociada = dt.strptime(fecha_pago_str, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'fecha_pago_asociada': 'Formato inválido. Use YYYY-MM-DD.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Obtener SMMLV del período
        from apps.nomina.infrastructure.models.parametro_nomina import ParametroNomina
        smmlv = Decimal('1423500')  # Valor por defecto 2025
        try:
            parametro = ParametroNomina.objects.filter(
                empresa=simulacion.empresa,
                vigencia__anio=periodo_corregido.year,
            ).first()
            if parametro and parametro.salario_minimo_mensual:
                smmlv = parametro.salario_minimo_mensual
        except Exception:
            pass

        # Generar archivo
        try:
            contenido = GeneradorArchivoPILAN.generar(
                simulacion=simulacion,
                periodo_corregido=periodo_corregido,
                numero_planilla_asociada=str(num_planilla),
                fecha_pago_asociada=fecha_pago_asociada,
                smmlv=smmlv,
            )
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        # Retornar como archivo descargable
        nit_limpio = simulacion.empresa.nit.replace('-', '') if simulacion.empresa.nit else 'SIN_NIT'
        filename = f'PILA_N_{nit_limpio}_{periodo_str}_{simulacion.id}.txt'

        response = DjangoHttpResponse(contenido, content_type='text/plain; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


# ===================================================================
# VIEWSET: Configuración
# ===================================================================

class ParametrosAnualesViewSet(viewsets.ModelViewSet):
    """ViewSet para parámetros de nómina por empresa y vigencia (ParametroNomina)."""
    permission_classes = [IsAuthenticated, HasEmpresa]

    def get_queryset(self):
        return ParametroNomina.objects.filter(
            empresa=self.request.user.empresa
        ).select_related('vigencia').order_by('-vigencia__anio')

    def get_serializer_class(self):
        if self.action == 'create':
            return ParametrosAnualesCreateSerializer
        return ParametrosAnualesSerializer

    @action(detail=False, methods=['get'])
    def vigentes(self, request):
        """Obtiene los parámetros del año indicado o de la vigencia activa.
        Prioridad: ?anio= → vigencia del request (X-Vigencia-Id) → año actual → más reciente."""
        from apps.comun.models import VigenciaFiscal
        anio_param = request.query_params.get('anio')

        empresa = request.user.empresa

        if anio_param and anio_param.isdigit():
            anio = int(anio_param)
        elif hasattr(request, 'vigencia_fiscal') and request.vigencia_fiscal:
            anio = request.vigencia_fiscal.anio
        else:
            # Fallback: vigencia ABIERTA de la empresa, NUNCA date.today().year
            from apps.comun.models import VigenciaFiscal
            vigencia_abierta = VigenciaFiscal.objects.filter(
                empresa=empresa, estado='ABIERTA'
            ).order_by('-anio').first()
            anio = vigencia_abierta.anio if vigencia_abierta else None

        vigencia = VigenciaFiscal.objects.filter(empresa=empresa, anio=anio).first()
        parametros = ParametroNomina.objects.filter(empresa=empresa, vigencia=vigencia).first() if vigencia else None

        # Fallback: si no hay parámetros para el año solicitado, usar los más recientes
        if not parametros:
            parametros = ParametroNomina.objects.filter(
                empresa=empresa
            ).select_related('vigencia').order_by('-vigencia__anio').first()

        if parametros:
            serializer = ParametrosAnualesSerializer(parametros)
            return Response(serializer.data)

        return Response(
            {
                'error': f'No hay parámetros de nómina configurados para la vigencia {anio}.',
                'instruccion': 'Configure los parámetros en Configuración → Parámetros de Nómina.',
            },
            status=status.HTTP_404_NOT_FOUND
        )

    def perform_create(self, serializer):
        """Crea los parámetros asociándolos a la empresa del usuario y la vigencia indicada."""
        from apps.comun.models import VigenciaFiscal
        from rest_framework.exceptions import ValidationError as DRFValidationError

        empresa = self.request.user.empresa
        vigencia_id = serializer.validated_data.pop('vigencia_id', None)
        if not vigencia_id:
            raise DRFValidationError('El campo vigencia_id es requerido.')
        try:
            vigencia = VigenciaFiscal.objects.get(pk=vigencia_id, empresa=empresa)
        except VigenciaFiscal.DoesNotExist:
            raise DRFValidationError(
                'La vigencia fiscal indicada no existe o no pertenece a esta empresa.'
            )
        if ParametroNomina.objects.filter(empresa=empresa, vigencia=vigencia).exists():
            raise DRFValidationError(
                f'Ya existen parámetros para la vigencia {vigencia.anio}. '
                'Use el endpoint de edición para modificarlos.'
            )
        serializer.save(empresa=empresa, vigencia=vigencia, anio=vigencia.anio)


class ConfiguracionNominaViewSet(viewsets.ModelViewSet):
    """ViewSet para configuración de nómina de la empresa"""
    permission_classes = [IsAuthenticated, HasEmpresa]

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        return ConfiguracionNomina.objects.filter(empresa_id=empresa.id)

    def get_serializer_class(self):
        if self.action in ['update', 'partial_update']:
            return ConfiguracionNominaUpdateSerializer
        return ConfiguracionNominaSerializer

    def list(self, request, *args, **kwargs):
        """
        Retorna la configuración de nómina de la empresa.
        Si no existe, la crea automáticamente con valores por defecto
        tomados del modelo Empresa.
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return Response({'error': 'Usuario sin empresa asignada'}, status=400)

        config, _ = ConfiguracionNomina.objects.get_or_create(
            empresa=empresa,
            defaults={
                'razon_social': getattr(empresa, 'razon_social', None) or empresa.nombre or 'Sin nombre',
                'nit': getattr(empresa, 'nit', None) or '000000000',
                'digito_verificacion': '0',
                'clase_riesgo_arl': 'I',
                'periodicidad_pago': 'mensual',
                'metodo_pago': 'transferencia',
                'direccion': getattr(empresa, 'direccion', '') or '',
                'municipio': getattr(empresa, 'ciudad', '') or '',
                'departamento': getattr(empresa, 'departamento', '') or '',
                'telefono': getattr(empresa, 'telefono', '') or '',
                'email': getattr(empresa, 'email', '') or '',
                'representante_legal': getattr(empresa, 'representante_legal', '') or '',
            },
        )
        serializer = ConfiguracionNominaSerializer(config)
        return Response([serializer.data])


# ===================================================================
# VIEWSETS: Catálogos
# ===================================================================

# ===================================================================
# VIEWSETS: Catálogos
# ===================================================================

class EPSViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Catálogo de EPS Colombia.
    Filtros disponibles:
      ?regimen=CONTRIBUTIVO|SUBSIDIADO|AMBOS
      ?departamento=52  (código DANE)
    """
    permission_classes = [IsAuthenticated, HasEmpresa]
    serializer_class = EPSSerializer

    def get_queryset(self):
        qs = EPS.objects.filter(is_active=True)
        regimen = self.request.query_params.get('regimen')
        departamento = self.request.query_params.get('departamento')

        if regimen:
            qs = qs.filter(tipo_regimen__in=[regimen, 'AMBOS'])
        if departamento:
            # Cobertura en el departamento específico O nacional (lista vacía)
            from django.db.models import Q
            qs = qs.filter(
                Q(departamentos_cobertura__contains=[departamento]) |
                Q(departamentos_cobertura=[])
            )
        return qs


class FondoPensionViewSet(viewsets.ReadOnlyModelViewSet):
    """Catálogo de AFP (Fondos de Pensión)"""
    permission_classes = [IsAuthenticated, HasEmpresa]
    serializer_class = FondoPensionSerializer
    queryset = FondoPension.objects.filter(is_active=True)


class FondoCesantiasViewSet(viewsets.ReadOnlyModelViewSet):
    """Catálogo de Fondos de Cesantías"""
    permission_classes = [IsAuthenticated, HasEmpresa]
    serializer_class = FondoCesantiasSerializer
    queryset = FondoCesantias.objects.filter(is_active=True)


class CajaCompensacionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Catálogo de Cajas de Compensación.
    Filtro disponible: ?departamento=52  (código DANE)
    """
    permission_classes = [IsAuthenticated, HasEmpresa]
    serializer_class = CajaCompensacionSerializer

    def get_queryset(self):
        qs = CajaCompensacion.objects.filter(is_active=True)
        departamento = self.request.query_params.get('departamento')
        if departamento:
            qs = qs.filter(codigo_departamento=departamento)
        return qs


class ARLViewSet(viewsets.ReadOnlyModelViewSet):
    """Catálogo de ARL"""
    permission_classes = [IsAuthenticated, HasEmpresa]
    serializer_class = ARLSerializer
    queryset = ARL.objects.filter(is_active=True)


class BancoNominaViewSet(viewsets.ReadOnlyModelViewSet):
    """Catálogo de Bancos"""
    permission_classes = [IsAuthenticated, HasEmpresa]
    serializer_class = BancoNominaSerializer
    queryset = BancoNomina.objects.filter(is_active=True)


class EsSuperAdmin(BasePermission):
    """Permiso que solo permite acceso a usuarios con is_superuser=True."""
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_superuser)


# ===================================================================
# VIEWSET: Dashboard
# ===================================================================

class NominaDashboardViewSet(viewsets.ViewSet):
    """
    ViewSet para el dashboard del módulo de nómina.
    """
    permission_classes = [IsAuthenticated, HasEmpresa]
    
    def list(self, request):
        empresa = get_user_empresa(request)
        # Respetar la vigencia seleccionada por el usuario en el frontend
        from apps.comun.utils.empresa_context import get_vigencia_activa
        anio_param = request.query_params.get('anio')
        if anio_param and anio_param.isdigit():
            anio_actual = int(anio_param)
        else:
            anio_actual = get_vigencia_activa(request)
            if anio_actual is None:
                # Última vigencia disponible de la empresa
                from apps.comun.models import VigenciaFiscal
                vig = VigenciaFiscal.objects.filter(empresa=empresa).order_by('-anio').first()
                anio_actual = vig.anio if vig else date.today().year
        mes_actual = date.today().month
        
        # Obtener parámetros vigentes desde ParametroNomina (por empresa + vigencia)
        from apps.comun.models import VigenciaFiscal
        vigencia_actual = VigenciaFiscal.objects.filter(empresa=empresa, anio=anio_actual).first()
        params_nomina = ParametroNomina.objects.filter(empresa=empresa, vigencia=vigencia_actual).first() if vigencia_actual else None
        if params_nomina:
            parametros_data = {
                'smlmv': m2(params_nomina.salario_minimo_mensual),
                'auxilio_transporte': m2(params_nomina.auxilio_transporte_valor),
                'uvt': m2(params_nomina.uvt),
            }
        else:
            parametros_data = None
        
        # Estadísticas
        total_empleados = Empleado.objects.filter(empresa_id=empresa.id).count()
        empleados_activos = Empleado.objects.filter(
            empresa_id=empresa.id, 
            estado='activo'
        ).count()
        
        # Último período
        ultimo_periodo = PeriodoNomina.objects.filter(
            empresa_id=empresa.id
        ).order_by('-anio', '-mes').first()
        
        # Totales del mes
        if ultimo_periodo:
            total_nomina_mes = ultimo_periodo.total_neto_pagar or 0
            total_aportes_mes = ultimo_periodo.total_aportes_patronales or 0
        else:
            total_nomina_mes = 0
            total_aportes_mes = 0
        
        # Pendientes
        periodos_abiertos = PeriodoNomina.objects.filter(
            empresa_id=empresa.id,
            estado__in=['borrador', 'calculado', 'aprobado']
        ).count()
        
        novedades_pendientes = Novedad.objects.filter(
            empleado__empresa_id=empresa.id,
            estado='pendiente'
        ).count()
        
        solicitudes_vacaciones = SolicitudVacaciones.objects.filter(
            empresa_id=empresa.id,
            estado='pendiente'
        ).count()
        
        return Response({
            'anio': anio_actual,
            'mes': mes_actual,
            'parametros_vigentes': parametros_data,
            'total_empleados': total_empleados,
            'empleados_activos': empleados_activos,
            'totalEmpleados': total_empleados,
            'empleadosActivos': empleados_activos,
            'periodosActivos': periodos_abiertos,
            'periodosAprobados': PeriodoNomina.objects.filter(
                empresa_id=empresa.id, estado='aprobado'
            ).count(),
            'nominaMesActual': m2(total_nomina_mes),
            'costoTotalMesActual': m2(total_nomina_mes + total_aportes_mes),
            'total_nomina_mes': m2(total_nomina_mes),
            'total_aportes_mes': m2(total_aportes_mes),
            'periodos_abiertos': periodos_abiertos,
            'novedades_pendientes': novedades_pendientes,
            'solicitudes_vacaciones_pendientes': solicitudes_vacaciones,
            'ultimo_periodo': {
                'codigo': ultimo_periodo.codigo if ultimo_periodo else None,
                'estado': ultimo_periodo.estado if ultimo_periodo else None,
            } if ultimo_periodo else None,
        })

    @action(detail=False, methods=['get'], url_path='stats')
    def stats(self, request):
        """
        Alias de list() — GET /api/nomina/dashboard/stats/
        Devuelve las mismas estadísticas que list(), en formato camelCase.
        """
        return self.list(request)

    @action(detail=False, methods=['get'], url_path='costo-mensual')
    def costo_mensual(self, request):
        """
        Costos de nómina de los últimos 6 períodos.
        GET /api/nomina/dashboard/costo-mensual/
        """
        empresa = get_user_empresa(request)
        limit = int(request.query_params.get('limit', 6))
        periodos = PeriodoNomina.objects.filter(
            empresa_id=empresa.id,
            estado__in=['aprobado', 'cerrado', 'calculado'],
        ).order_by('-anio', '-mes')[:limit]

        data = []
        for p in periodos:
            data.append({
                'id': p.id,
                'anio': p.anio,
                'mes': p.mes,
                'numero': getattr(p, 'numero', p.id),
                'estado': p.estado,
                'fechaFin': str(p.fecha_fin),
                'totalNeto': m2(p.total_neto_pagar or 0),
                'totalDevengado': m2(p.total_devengados or 0),
                'totalAportesPatronales': m2(p.total_aportes_patronales or 0),
                'totalProvisiones': m2(p.total_provisiones or 0),
                'costoTotal': m2((p.total_neto_pagar or 0) + (p.total_aportes_patronales or 0)),
                'empleadosCount': NominaEmpleado.objects.filter(periodo=p).count(),
            })
        return Response(data)

    @action(detail=False, methods=['get'], url_path='contrataciones-mensual')
    def contrataciones_mensual(self, request):
        """
        Número de nuevas contrataciones por mes (últimos 6 meses).
        GET /api/nomina/dashboard/contrataciones-mensual/
        """
        from django.db.models import Count
        from django.db.models.functions import ExtractMonth, ExtractYear

        empresa = get_user_empresa(request)
        limit = int(request.query_params.get('limit', 6))

        data = (
            Empleado.objects
            .filter(empresa_id=empresa.id)
            .annotate(anio=ExtractYear('fecha_ingreso'), mes=ExtractMonth('fecha_ingreso'))
            .values('anio', 'mes')
            .annotate(cantidad=Count('id'))
            .order_by('-anio', '-mes')[:limit]
        )
        return Response(list(data))

    @action(detail=False, methods=['get'], url_path='configuracion')
    def configuracion(self, request):
        """
        Devuelve la configuración de nómina de la empresa.
        GET /api/nomina/dashboard/configuracion/
        """
        empresa = get_user_empresa(request)
        try:
            config = ConfiguracionNomina.objects.get(empresa_id=empresa.id)
            serializer = ConfiguracionNominaSerializer(config)
            return Response(serializer.data)
        except ConfiguracionNomina.DoesNotExist:
            return Response({
                'configurado': False,
                'empresa_id': empresa.id,
            }, status=status.HTTP_200_OK)


# ===================================================================
# VIEWSET: Configuración de Rubros Presupuestales (Nómina)
# ===================================================================

class ConfiguracionRubroNominaViewSet(viewsets.ModelViewSet):
    """
    CRUD de ConfiguracionRubroNomina.

    Mapea grupos de gasto de nómina a rubros presupuestales:
    - SALARIOS     → rubro presupuestal de salarios
    - PRESTACIONES → rubro presupuestal de prestaciones sociales
    - PARAFISCALES → rubro presupuestal de aportes parafiscales
    - SEG_SOCIAL   → rubro presupuestal de seguridad social

    Endpoints:
    - GET    /configuracion-rubros/?vigencia=2025  - Listar
    - POST   /configuracion-rubros/               - Crear
    - GET    /configuracion-rubros/{id}/          - Detalle
    - PUT    /configuracion-rubros/{id}/          - Actualizar
    - DELETE /configuracion-rubros/{id}/          - Eliminar
    """
    permission_classes = [IsAuthenticated, HasEmpresa]

    def get_serializer_class(self):
        from apps.nomina.presentation.serializers import ConfiguracionRubroNominaSerializer
        return ConfiguracionRubroNominaSerializer

    def get_queryset(self):
        empresa = get_user_empresa(self.request)
        from apps.nomina.infrastructure.models.configuracion_rubros import ConfiguracionRubroNomina
        qs = ConfiguracionRubroNomina.objects.filter(
            empresa=empresa
        ).select_related('rubro')
        
        vigencia = self.request.query_params.get('vigencia')
        if vigencia:
            qs = qs.filter(vigencia=int(vigencia))
        
        activo = self.request.query_params.get('activo')
        if activo is not None:
            qs = qs.filter(activo=activo.lower() in ('true', '1', 'yes'))
        
        return qs.order_by('vigencia', 'grupo')

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['request'] = self.request
        return ctx

    def perform_create(self, serializer):
        """Crea la configuración validando que el año tenga vigencia existente."""
        from apps.comun.models import VigenciaFiscal
        from rest_framework.exceptions import ValidationError as DRFValidationError

        empresa = get_user_empresa(self.request)
        vigencia = serializer.validated_data.get('vigencia')

        if vigencia and not VigenciaFiscal.objects.filter(empresa=empresa, anio=vigencia).exists():
            raise DRFValidationError(
                f"No existe una vigencia fiscal para el año {vigencia} en esta empresa. "
                f"Cree la vigencia en Vigencias Fiscales antes de configurar rubros de nómina."
            )
        # El serializer.create() ya asigna empresa desde request.user.empresa
        serializer.save()

    @action(detail=False, methods=['get'], url_path='grupos')
    def grupos(self, request):
        """Lista los GrupoGasto disponibles con sus labels."""
        from apps.nomina.infrastructure.models.configuracion_rubros import GrupoGasto
        data = [{'value': g.value, 'label': g.label} for g in GrupoGasto]
        return Response(data)

    @action(detail=False, methods=['get'], url_path='centros-costos')
    def centros_costos(self, request):
        """
        Lista los centros de costos disponibles (EICE).

        Ahora usa el módulo centros_costos como fuente de verdad.
        """
        from apps.centros_costos.infrastructure.models import CentroCostoModel
        from apps.comun.utils import get_user_empresa
        empresa = get_user_empresa(request)

        if not empresa:
            return Response([], status=status.HTTP_400_BAD_REQUEST)

        # Filtrar centros de costos según el tipo de empresa

        tipo_entidad = 'EICE' if empresa.es_eice else 'ESTANDAR'
        queryset = CentroCostoModel.obtener_por_tipo_entidad(tipo_entidad, activo=True)

        data = [
            {
                'id': cc.id,
                'value': cc.codigo,
                'label': cc.nombre,
                'codigo': cc.codigo,
                'nombre': cc.nombre,
            }
            for cc in queryset
        ]
        return Response(data)

