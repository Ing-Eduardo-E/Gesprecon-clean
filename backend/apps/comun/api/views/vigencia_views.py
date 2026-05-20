"""
Views para VigenciaFiscal API
"""
from typing import Optional, Dict, Any
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from apps.comun.models import VigenciaFiscal, EstadoVigencia, Empresa
from apps.comun.utils.empresa_context import get_user_empresa, get_vigencia_activa
from apps.autenticacion.models import Usuario
from apps.comun.api.serializers.vigencia_serializers import (
    VigenciaFiscalSerializer,
    VigenciaFiscalListSerializer,
    VigenciaFiscalCreateSerializer,
    VigenciaFiscalCerrarSerializer
)


def _api_response(
    success: bool,
    data: Optional[Dict[str, Any] | list] = None,
    message: Optional[str] = None,
    errors: Optional[Dict[str, Any]] = None,
    status_code: int = 200
) -> Response:
    """
    Formatea respuestas de API de manera estandarizada.

    Args:
        success: bool - Indica si la operacion fue exitosa
        data: dict/list - Datos de respuesta
        message: str - Mensaje descriptivo
        errors: dict - Errores de validacion
        status_code: int - Codigo de estado HTTP

    Returns:
        Response - Objeto Response de DRF
    """
    response_data = {
        'success': success,
        'data': data,
        'message': message,
        'errors': errors,
        'timestamp': timezone.now().isoformat()
    }
    return Response(response_data, status=status_code)


def _check_permiso_presupuesto(usuario: Usuario) -> bool:
    """
    Verifica si el usuario tiene permisos para crear presupuesto.

    Args:
        usuario: Usuario autenticado con rol asignado

    Returns:
        bool - True si tiene permisos de presupuesto
    """
    if hasattr(usuario, 'rol') and usuario.rol:
        codigo = usuario.rol.codigo
        return codigo == 'SUPERADMIN' or codigo in ['PRESUPUESTO', 'ADMINISTRADOR']
    return False


def _check_permiso_cerrar_vigencia(usuario: Usuario) -> bool:
    """
    Verifica si el usuario tiene permiso para cerrar vigencias.

    Args:
        usuario: Usuario autenticado con rol asignado

    Returns:
        bool - True si tiene permiso para cerrar
    """
    if hasattr(usuario, 'rol') and usuario.rol:
        codigo = usuario.rol.codigo
        return codigo == 'SUPERADMIN' or codigo == 'ADMINISTRADOR'
    return False


class VigenciaFiscalViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestion de VigenciaFiscal

    Endpoints:
    - GET /api/vigencias/ - Listar todas las vigencias del usuario
    - POST /api/vigencias/ - Crear nueva vigencia
    - GET /api/vigencias/{id}/ - Detalle de una vigencia
    - PUT /api/vigencias/{id}/ - Actualizar vigencia
    - DELETE /api/vigencias/{id}/ - Eliminar vigencia
    - GET /api/vigencias/empresa/{empresa_id}/ - Vigencias de una empresa especifica
    - GET /api/vigencias/activa/ - Vigencia activa del usuario
    - POST /api/vigencias/futura/ - Crear vigencia futura
    - POST /api/vigencias/historica/ - Crear vigencia historica
    - POST /api/vigencias/{id}/cerrar/ - Cerrar vigencia
    - POST /api/vigencias/{id}/activar/ - Activar vigencia futura
    """

    permission_classes = [IsAuthenticated]
    queryset = VigenciaFiscal.objects.all()

    def get_serializer_class(self):
        if self.action == 'list':
            return VigenciaFiscalListSerializer
        if self.action in ['create', 'crear_futura', 'crear_historica']:
            return VigenciaFiscalCreateSerializer
        if self.action == 'cerrar':
            return VigenciaFiscalCerrarSerializer
        return VigenciaFiscalSerializer

    def get_queryset(self):
        """Filtrar vigencias segun la empresa del usuario"""
        empresa = get_user_empresa(self.request)
        if not empresa:
            return VigenciaFiscal.objects.none()
        return VigenciaFiscal.objects.filter(
            empresa=empresa
        ).select_related('empresa')

    def list(self, request, *args, **kwargs):
        """Listar vigencias con formato estandarizado"""
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)

        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return _api_response(
                success=True,
                data=serializer.data,
                message='Vigencias listadas exitosamente'
            )

        serializer = self.get_serializer(queryset, many=True)
        return _api_response(
            success=True,
            data=serializer.data,
            message='Vigencias listadas exitosamente'
        )

    def retrieve(self, request, *args, **kwargs):
        """Obtener detalle de vigencia con formato estandarizado"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return _api_response(
            success=True,
            data=serializer.data,
            message='Vigencia encontrada'
        )

    def create(self, request, *args, **kwargs):
        """Crear nueva vigencia con formato estandarizado"""
        empresa = get_user_empresa(request)
        if not empresa:
            return _api_response(
                success=False,
                message='Usuario sin empresa asignada',
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Validar permisos
        if not _check_permiso_presupuesto(request.user):
            return _api_response(
                success=False,
                message='No tiene permisos para crear vigencias',
                status_code=status.HTTP_403_FORBIDDEN
            )

        # Agregar empresa a los datos
        request_data = request.data.copy()
        request_data['empresa'] = empresa.id

        serializer = self.get_serializer(data=request_data)
        if not serializer.is_valid():
            return _api_response(
                success=False,
                message='Error de validacion',
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )

        try:
            serializer.save(empresa=empresa)
        except Exception as e:
            return _api_response(
                success=False,
                message='Error al crear la vigencia',
                errors={'anio': [str(e)]} if 'anio' in str(e) else {'__all__': [str(e)]},
                status_code=status.HTTP_400_BAD_REQUEST
            )
        return _api_response(
            success=True,
            data=serializer.data,
            message='Vigencia creada exitosamente',
            status_code=status.HTTP_201_CREATED
        )

    def update(self, request, *args, **kwargs):
        """Actualizar vigencia con formato estandarizado"""
        instance = self.get_object()

        # Validar que pueda ser editada
        if not instance.es_editable:
            return _api_response(
                success=False,
                message='Solo se pueden editar vigencias editables (estado ABIERTA)',
                status_code=status.HTTP_400_BAD_REQUEST
            )

        serializer = self.get_serializer(instance, data=request.data, partial=True)
        if not serializer.is_valid():
            return _api_response(
                success=False,
                message='Error de validacion',
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )

        serializer.save()
        return _api_response(
            success=True,
            data=serializer.data,
            message='Vigencia actualizada exitosamente'
        )

    def destroy(self, request, *args, **kwargs):
        """Eliminar vigencia con validaciones"""
        instance = self.get_object()

        # No permitir eliminar vigencias ABIERTA  # ABIERTA como texto legible
        if instance.estado == EstadoVigencia.ABIERTA:
            return _api_response(
                success=False,
                message='No se puede eliminar una vigencia ABIERTA. Ciérrela primero.',  # Texto corregido
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # TODO: Verificar que no tenga documentos asociados
        # Esto requeriria verificar en todos los modulos

        instance.delete()
        return _api_response(
            success=True,
            message='Vigencia eliminada exitosamente'
        )

    @action(detail=False, methods=['get'], url_path='empresa/(?P<empresa_id>[0-9]+)')
    def listar_por_empresa(self, request, empresa_id=None):
        """
        Listar vigencias de una empresa especifica
        Query params:
        - incluir_cerradas: boolean (default: false)
        - incluir_futuras: boolean (default: false)
        """
        empresa_usuario = get_user_empresa(request)

        # Validar primero que la empresa existe
        try:
            Empresa.objects.get(id=empresa_id)
        except Empresa.DoesNotExist:
            return _api_response(
                success=False,
                message='La empresa especificada no existe',
                status_code=status.HTTP_404_NOT_FOUND
            )

        # Validar que el usuario tenga acceso a esta empresa
        if empresa_usuario and empresa_usuario.id != int(empresa_id):
            # Solo SUPERADMIN puede ver otras empresas
            if not (hasattr(request.user, 'rol') and
                    request.user.rol and
                    request.user.rol.codigo == 'SUPERADMIN'):
                return _api_response(
                    success=False,
                    message='No tiene permisos para ver vigencias de esta empresa',
                    status_code=status.HTTP_403_FORBIDDEN
                )

        incluir_cerradas = request.query_params.get('incluir_cerradas', 'false').lower() == 'true'
        incluir_futuras = request.query_params.get('incluir_futuras', 'false').lower() == 'true'

        # Construir filtros usando constantes
        filters = Q(empresa_id=empresa_id)

        if not incluir_cerradas and not incluir_futuras:
            filters &= Q(estado=EstadoVigencia.ABIERTA)
        elif not incluir_cerradas:
            filters &= Q(estado__in=[EstadoVigencia.ABIERTA, EstadoVigencia.FUTURA])
        elif not incluir_futuras:
            filters &= Q(estado__in=[EstadoVigencia.ABIERTA, EstadoVigencia.CERRADA])

        vigencias = VigenciaFiscal.objects.filter(filters).select_related('empresa')
        serializer = VigenciaFiscalSerializer(vigencias, many=True)

        return _api_response(
            success=True,
            data=serializer.data,
            message='Vigencias listadas exitosamente'
        )

    @action(detail=False, methods=['get'])
    def activa(self, request):
        """Obtener la vigencia activa del usuario"""
        vigencia_anio = get_vigencia_activa(request)

        if vigencia_anio is None:
            return _api_response(
                success=False,
                message='No hay vigencia activa para esta empresa',
                status_code=status.HTTP_404_NOT_FOUND
            )

        empresa = get_user_empresa(request)
        if not empresa:
            return _api_response(
                success=False,
                message='Usuario sin empresa asignada',
                status_code=status.HTTP_400_BAD_REQUEST
            )

        try:
            vigencia = VigenciaFiscal.objects.get(
                empresa=empresa,
                anio=vigencia_anio
            )
            serializer = VigenciaFiscalSerializer(vigencia)
            return _api_response(
                success=True,
                data=serializer.data,
                message='Vigencia activa encontrada'
            )
        except VigenciaFiscal.DoesNotExist:
            return _api_response(
                success=False,
                message='No hay vigencia activa para esta empresa',
                status_code=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['post'], url_path='futura')
    def crear_futura(self, request):
        """
        Crear una vigencia futura (anio siguiente).

        Reglas:
        - Solo se puede crear desde el 10 de Diciembre
        - El anio debe ser el siguiente a la vigencia activa
        - Requiere permisos de presupuesto
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return _api_response(
                success=False,
                message='Usuario sin empresa asignada',
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Validar permisos
        if not _check_permiso_presupuesto(request.user):
            return _api_response(
                success=False,
                message='No tiene permisos para crear vigencias futuras',
                status_code=status.HTTP_403_FORBIDDEN
            )

        # Determinar el anio siguiente
        anio_actual = get_vigencia_activa(request)
        if anio_actual is None:
            # Si no hay vigencia activa, usar la más reciente de la empresa
            from apps.comun.models import VigenciaFiscal
            vig = VigenciaFiscal.objects.filter(empresa=empresa).order_by('-anio').first()
            anio_actual = vig.anio if vig else timezone.now().year

        request_data = request.data.copy()
        request_data['empresa'] = empresa.id
        request_data['anio'] = anio_actual + 1
        request_data['estado'] = EstadoVigencia.FUTURA

        serializer = self.get_serializer(data=request_data)
        if not serializer.is_valid():
            return _api_response(
                success=False,
                message='Error de validacion',
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )

        try:
            vigencia = serializer.save(empresa=empresa)
            return _api_response(
                success=True,
                data=VigenciaFiscalSerializer(vigencia).data,
                message=f'Vigencia futura {vigencia.anio} creada exitosamente',
                status_code=status.HTTP_201_CREATED
            )
        except Exception as e:
            return _api_response(
                success=False,
                message=str(e),
                status_code=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'], url_path='historica')
    def crear_historica(self, request):
        """
        Crear una vigencia historica.

        Reglas:
        - El anio debe ser anterior a la vigencia activa
        - Requiere permisos de presupuesto
        - No debe existir ya una vigencia para ese anio
        """
        empresa = get_user_empresa(request)
        if not empresa:
            return _api_response(
                success=False,
                message='Usuario sin empresa asignada',
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Validar permisos
        if not _check_permiso_presupuesto(request.user):
            return _api_response(
                success=False,
                message='No tiene permisos para crear vigencias historicas',
                status_code=status.HTTP_403_FORBIDDEN
            )

        anio_actual = get_vigencia_activa(request)
        if anio_actual is None:
            return _api_response(
                success=False,
                message='No hay una vigencia activa de referencia',
                status_code=status.HTTP_400_BAD_REQUEST
            )

        request_data = request.data.copy()
        request_data['empresa'] = empresa.id

        # El anio debe ser menor al actual
        anio_solicitado = int(request_data.get('anio', 0))
        if anio_solicitado >= anio_actual:
            return _api_response(
                success=False,
                message=f'El anio debe ser menor a la vigencia activa ({anio_actual})',
                status_code=status.HTTP_400_BAD_REQUEST
            )

        request_data['estado'] = EstadoVigencia.CERRADA

        serializer = self.get_serializer(data=request_data)
        if not serializer.is_valid():
            return _api_response(
                success=False,
                message='Error de validacion',
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Para vigencias históricas saltamos la validación de secuencialidad
            # ya que por definición son versiones anteriores a la vigencia actual.
            # Las demás validaciones (fecha_cierre, unicidad) ya fueron aplicadas.
            validated_data = dict(serializer.validated_data)
            validated_data['empresa'] = empresa
            vigencia = VigenciaFiscal(**validated_data)
            vigencia.save(skip_validation=True)
            return _api_response(
                success=True,
                data=VigenciaFiscalSerializer(vigencia).data,
                message=f'Vigencia historica {vigencia.anio} creada exitosamente',
                status_code=status.HTTP_201_CREATED
            )
        except Exception as e:
            return _api_response(
                success=False,
                message=str(e),
                status_code=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['get'], url_path='preview-cierre')
    def preview_cierre(self, request, pk=None):
        """
        Preview del cierre de vigencia: detecta automáticamente
        qué RPs y OPs tienen saldo pendiente para constituir
        Reservas Presupuestales y Cuentas por Pagar.

        Retorna conteos y valores sin modificar datos.
        """
        vigencia = self.get_object()

        if vigencia.estado != EstadoVigencia.ABIERTA:
            return _api_response(
                success=False,
                message='Solo se puede previsualizar el cierre de vigencias ABIERTAS',
                status_code=status.HTTP_400_BAD_REQUEST
            )

        empresa = vigencia.empresa

        # Importar modelos necesarios
        from apps.presupuestal.infrastructure.models.rp.rp_model import (
            RegistroPresupuestal, EstadoRP
        )
        from apps.presupuestal.infrastructure.models.op.op_model import (
            ObligacionPresupuestal, EstadoOP
        )
        from django.db.models import Sum
        from decimal import Decimal

        # Detectar RPs con saldo pendiente
        # RegistroPresupuestal no tiene FK 'rubro'; los rubros están en
        # detalles_rubro → rubro_presupuestal (relación multi-rubro por RP).
        rps_pendientes = RegistroPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia.anio,
            estado__in=[EstadoRP.EXPEDIDO, EstadoRP.PARCIALMENTE_EJECUTADO]
        ).prefetch_related('detalles_rubro__rubro_presupuestal', 'obligaciones')

        reservas_preview = []
        valor_total_reservas = Decimal('0.00')

        for rp in rps_pendientes:
            saldo = rp.saldo_disponible
            if saldo > 0:
                # Descontar OPs pendientes (esas van como CxP)
                ops_rp = rp.obligaciones.filter(
                    estado__in=[EstadoOP.ELABORADA, EstadoOP.CAUSADA]
                )
                valor_ops = ops_rp.aggregate(
                    total=Sum('valor_total')
                )['total'] or Decimal('0.00')
                valor_reserva = saldo - valor_ops
                if valor_reserva > 0:
                    reservas_preview.append({
                        'rp_numero': rp.numero_rp,
                        'rp_id': rp.id,
                        'beneficiario': str(rp.beneficiario) if hasattr(rp, 'beneficiario') and rp.beneficiario else 'N/A',
                        'objeto': (rp.objeto_contrato or '')[:100],
                        'valor': str(valor_reserva),
                    })
                    valor_total_reservas += valor_reserva

        # Detectar OPs causadas con saldo pendiente
        ops_pendientes = ObligacionPresupuestal.objects.filter(
            empresa=empresa,
            vigencia_fiscal=vigencia.anio,
            estado=EstadoOP.CAUSADA
        ).select_related('rp')

        cxp_preview = []
        valor_total_cxp = Decimal('0.00')

        for op in ops_pendientes:
            saldo = op.saldo_pendiente
            if saldo > 0:
                cxp_preview.append({
                    'op_numero': op.numero_op,
                    'op_id': op.id,
                    'rp_numero': op.rp.numero_rp if op.rp else 'N/A',
                    'concepto': (op.concepto or '')[:100],
                    'valor': str(saldo),
                })
                valor_total_cxp += saldo

        # Vigencias disponibles como destino (futuras o la siguiente)
        vigencias_destino = VigenciaFiscal.objects.filter(
            empresa=empresa,
            anio__gt=vigencia.anio
        ).order_by('anio').values('id', 'anio', 'estado')

        return _api_response(
            success=True,
            data={
                'vigencia_cierre': {
                    'id': vigencia.id,
                    'anio': vigencia.anio,
                },
                'reservas': {
                    'cantidad': len(reservas_preview),
                    'valor_total': str(valor_total_reservas),
                    'detalle': reservas_preview,
                },
                'cuentas_por_pagar': {
                    'cantidad': len(cxp_preview),
                    'valor_total': str(valor_total_cxp),
                    'detalle': cxp_preview,
                },
                'tiene_rezago': len(reservas_preview) > 0 or len(cxp_preview) > 0,
                'vigencias_destino': list(vigencias_destino),
            },
            message='Preview de cierre generado'
        )

    @action(detail=True, methods=['post'], url_path='cerrar')
    def cerrar(self, request, pk=None):
        """
        Cerrar una vigencia fiscal con constitución automática de reservas/CxP.

        Si se proporciona vigencia_nueva_id, ejecuta automáticamente el proceso
        de constitución de reservas presupuestales y cuentas por pagar
        (Art. 89 D.111/96).

        Reglas:
        - Solo se pueden cerrar vigencias ABIERTA
        - Requiere permiso de cierre
        - Si hay RPs/OPs pendientes y se proporciona vigencia_nueva_id,
          se constituyen automáticamente reservas/CxP
        """
        vigencia = self.get_object()

        # Validar estado
        if vigencia.estado != EstadoVigencia.ABIERTA:
            return _api_response(
                success=False,
                message='Solo se pueden cerrar vigencias en estado ABIERTA',
                status_code=status.HTTP_400_BAD_REQUEST
            )

        # Validar permisos
        if not _check_permiso_cerrar_vigencia(request.user):
            return _api_response(
                success=False,
                message='No tiene permisos para cerrar vigencias',
                status_code=status.HTTP_403_FORBIDDEN
            )

        # Usar serializer
        serializer = self.get_serializer(vigencia, data=request.data, partial=True)
        if not serializer.is_valid():
            return _api_response(
                success=False,
                message='Error de validacion',
                errors=serializer.errors,
                status_code=status.HTTP_400_BAD_REQUEST
            )

        vigencia_nueva_id = serializer.validated_data.get('vigencia_nueva_id')
        notas_cierre = serializer.validated_data.get('notas_cierre', '')

        resultado_constitucion = None

        with transaction.atomic():
            # 1. Si se proporcionó vigencia_nueva_id, constituir reservas/CxP
            if vigencia_nueva_id:
                try:
                    vigencia_nueva = VigenciaFiscal.objects.get(
                        id=vigencia_nueva_id,
                        empresa=vigencia.empresa
                    )
                except VigenciaFiscal.DoesNotExist:
                    return _api_response(
                        success=False,
                        message='Vigencia destino no encontrada',
                        status_code=status.HTTP_404_NOT_FOUND
                    )

                if vigencia_nueva.anio <= vigencia.anio:
                    return _api_response(
                        success=False,
                        message='La vigencia destino debe ser posterior a la vigencia de cierre',
                        status_code=status.HTTP_400_BAD_REQUEST
                    )

                from apps.presupuestal.infrastructure.models.reservas import (
                    ReservaPresupuestal
                )

                resultado_constitucion = ReservaPresupuestal.constituir_reservas_vigencia(
                    empresa=vigencia.empresa,
                    vigencia_cierre=vigencia,
                    vigencia_nueva=vigencia_nueva,
                    usuario=request.user,
                )

            # 2. Cerrar la vigencia
            from apps.comun.utils.timezone_utils import get_colombia_date_today

            vigencia.estado = EstadoVigencia.CERRADA
            vigencia.fecha_cierre = get_colombia_date_today()
            vigencia.notas_cierre = notas_cierre

            # Auto-detectar flags de rezago
            if resultado_constitucion:
                vigencia.tiene_reservas = resultado_constitucion['reservas_creadas'] > 0
                vigencia.tiene_cuentas_pagar = resultado_constitucion['cuentas_pagar_creadas'] > 0
            else:
                vigencia.tiene_reservas = False
                vigencia.tiene_cuentas_pagar = False

            vigencia.save(skip_validation=True)

        # Construir respuesta
        response_data = VigenciaFiscalSerializer(vigencia).data

        if resultado_constitucion:
            response_data['constitucion'] = {
                'reservas_creadas': resultado_constitucion['reservas_creadas'],
                'cuentas_pagar_creadas': resultado_constitucion['cuentas_pagar_creadas'],
                'valor_reservas': str(resultado_constitucion['valor_reservas']),
                'valor_cuentas_pagar': str(resultado_constitucion['valor_cuentas_pagar']),
                'errores': resultado_constitucion['errores'],
            }

        mensaje = f'Vigencia {vigencia.anio} cerrada exitosamente'
        if resultado_constitucion:
            r = resultado_constitucion['reservas_creadas']
            c = resultado_constitucion['cuentas_pagar_creadas']
            if r or c:
                mensaje += f'. Se constituyeron {r} reservas y {c} cuentas por pagar.'

        return _api_response(
            success=True,
            data=response_data,
            message=mensaje
        )

    @action(detail=True, methods=['post'], url_path='activar')
    def activar(self, request, pk=None):
        """
        Activar una vigencia futura, cerrando la actual.

        Reglas:
        - Solo SUPERADMIN puede activar vigencias
        - Solo se pueden activar vigencias FUTURA
        - La vigencia activa actual se cerrara automaticamente
        """
        # Solo SUPERADMIN puede activar vigencias
        if not (hasattr(request.user, 'rol') and
                request.user.rol and
                request.user.rol.codigo == 'SUPERADMIN'):
            return _api_response(
                success=False,
                message='Solo los superadministradores pueden activar vigencias',
                status_code=status.HTTP_403_FORBIDDEN
            )

        vigencia_futura = self.get_object()

        # Validar estado
        if vigencia_futura.estado != EstadoVigencia.FUTURA:
            return _api_response(
                success=False,
                message='Solo se pueden activar vigencias en estado FUTURA',  # FUTURA como texto legible
                status_code=status.HTTP_400_BAD_REQUEST
            )

        empresa = vigencia_futura.empresa

        # Usar transaccion para asegurar consistencia
        with transaction.atomic():
            # Cerrar la vigencia activa actual
            try:
                vigencia_actual = VigenciaFiscal.objects.get(
                    empresa=empresa,
                    estado=EstadoVigencia.ABIERTA
                )
                vigencia_actual.estado = EstadoVigencia.CERRADA
                # Usar fecha actual de Colombia
                from apps.comun.utils.timezone_utils import get_colombia_date_today
                vigencia_actual.fecha_cierre = get_colombia_date_today()
                vigencia_actual.save(update_fields=['estado', 'fecha_cierre'])
            except VigenciaFiscal.DoesNotExist:
                # No hay vigencia activa, continuar
                pass

            # Activar la vigencia futura
            from apps.comun.utils.timezone_utils import get_colombia_date_today
            vigencia_futura.estado = EstadoVigencia.ABIERTA
            vigencia_futura.fecha_apertura = get_colombia_date_today()
            vigencia_futura.fecha_cierre = None
            vigencia_futura.save(update_fields=['estado', 'fecha_apertura', 'fecha_cierre'])

            # Actualizar empresa.vigencia_actual
            empresa.vigencia_actual = vigencia_futura
            empresa.save(update_fields=['vigencia_actual'])

        return _api_response(
            success=True,
            data=VigenciaFiscalSerializer(vigencia_futura).data,
            message=f'Vigencia {vigencia_futura.anio} activada exitosamente'
        )
