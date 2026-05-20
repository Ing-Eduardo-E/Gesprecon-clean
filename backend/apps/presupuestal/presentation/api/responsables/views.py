"""
ViewSet para Responsables de Documentos del Sistema
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction

from apps.presupuestal.infrastructure.models.responsable_documento import (
    ResponsableDocumento,
    TipoResponsable,
    RolEnDocumento,
)
from .serializers import (
    ResponsableDocumentoListSerializer,
    ResponsableDocumentoCreateUpdateSerializer,
    TipoResponsableOptionSerializer,
    RolFirmaOptionSerializer,
    ALL_ROL_FIELDS,
)

# Mapeo nombre_array -> campo_modelo (mismo que en serializer)
_ARRAY_TO_FIELD = {
    'roles_cdp': 'rol_en_cdp',
    'roles_rp': 'rol_en_rp',
    'roles_obligacion': 'rol_en_obligacion',
    'roles_pago': 'rol_en_pago',
    'roles_comprobante_egreso': 'rol_en_comprobante_egreso',
    'roles_comprobante_pila': 'rol_en_comprobante_pila',
    'roles_nomina': 'rol_en_nomina',
    'roles_liquidacion_laboral': 'rol_en_liquidacion_laboral',
    'roles_prima_cesantias': 'rol_en_prima_cesantias',
    'roles_estudio_previo': 'rol_en_estudio_previo',
    'roles_contrato': 'rol_en_contrato',
    'roles_acta_inicio': 'rol_en_acta_inicio',
    'roles_informe_supervision': 'rol_en_informe_supervision',
    'roles_acta_liquidacion_contrato': 'rol_en_acta_liquidacion_contrato',
    'roles_factura_comercial': 'rol_en_factura_comercial',
    'roles_acuerdo_pago': 'rol_en_acuerdo_pago',
}


class ResponsableDocumentoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para CRUD de responsables de documentos del sistema.
    Gestiona responsables para presupuestal, contabilidad, nómina, contratación y comercial.
    """
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update', 'crear_multiple']:
            return ResponsableDocumentoCreateUpdateSerializer
        return ResponsableDocumentoListSerializer

    def get_queryset(self):
        """Filtra por empresa del usuario"""
        user = self.request.user
        if hasattr(user, 'empresa') and user.empresa:
            return ResponsableDocumento.objects.filter(
                empresa=user.empresa
            ).select_related('beneficiario')
        return ResponsableDocumento.objects.none()

    def perform_create(self, serializer):
        """Asigna la empresa del usuario al crear"""
        serializer.save(empresa=self.request.user.empresa)

    @action(detail=False, methods=['get'])
    def activos(self, request):
        """Lista solo responsables activos"""
        queryset = self.get_queryset().filter(es_activo=True)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def tipos(self, request):
        """Lista los tipos de responsable disponibles"""
        tipos = [
            {'value': choice[0], 'label': choice[1]}
            for choice in TipoResponsable.choices
        ]
        return Response(tipos)

    @action(detail=False, methods=['get'])
    def roles(self, request):
        """Lista los roles de firma disponibles"""
        roles = [
            {'value': choice[0], 'label': choice[1]}
            for choice in RolEnDocumento.choices
        ]
        return Response(roles)

    @action(detail=True, methods=['post'])
    def activar(self, request, pk=None):
        """Activa un responsable"""
        responsable = self.get_object()
        responsable.es_activo = True
        responsable.save()
        serializer = ResponsableDocumentoListSerializer(responsable)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def desactivar(self, request, pk=None):
        """Desactiva un responsable"""
        responsable = self.get_object()
        responsable.es_activo = False
        responsable.save()
        serializer = ResponsableDocumentoListSerializer(responsable)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='crear_multiple')
    def crear_multiple(self, request):
        """
        Crea un registro de responsable con todos sus roles en todos los módulos.
        Acepta arrays de roles (roles_cdp, roles_rp, ..., roles_acuerdo_pago)
        y asigna el primer elemento de cada array al campo correspondiente.
        """
        data = request.data.copy()
        empresa = request.user.empresa

        # Extraer arrays de roles y mapear al campo del modelo
        roles_asignados = {}
        for array_key, field_name in _ARRAY_TO_FIELD.items():
            val = data.pop(array_key, []) or []
            roles_asignados[field_name] = val[0] if val else None

        # Datos base del responsable
        base_data = {
            'tipo_responsable': data.get('tipo_responsable'),
            'nombre_manual': data.get('nombre_manual') or None,
            'cargo_manual': data.get('cargo_manual') or None,
            'beneficiario_id': data.get('beneficiario'),
            'es_activo': data.get('es_activo', True),
            'orden_visualizacion': data.get('orden_visualizacion', 0),
            'observaciones': data.get('observaciones') or None,
        }

        # Limpiar nulos opcionales
        for campo in ('nombre_manual', 'cargo_manual', 'beneficiario_id', 'observaciones'):
            if not base_data[campo]:
                base_data.pop(campo)

        if not base_data.get('beneficiario_id') and not base_data.get('nombre_manual'):
            return Response(
                {'error': 'Debe especificar un beneficiario o un nombre manual'},
                status=status.HTTP_400_BAD_REQUEST
            )

        responsable_data = {
            **base_data,
            'empresa': empresa,
            **roles_asignados,
        }

        with transaction.atomic():
            responsable = ResponsableDocumento.objects.create(**responsable_data)

        return Response({
            'mensaje': 'Responsable creado exitosamente',
            'cantidad_creados': 1,
            'responsables': [ResponsableDocumentoListSerializer(responsable).data],
        }, status=status.HTTP_201_CREATED)



class ResponsableDocumentoViewSet(viewsets.ModelViewSet):
    """
    ViewSet para CRUD de responsables de documentos presupuestales
    """
    permission_classes = [IsAuthenticated]
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update', 'crear_multiple']:
            return ResponsableDocumentoCreateUpdateSerializer
        return ResponsableDocumentoListSerializer

    def get_queryset(self):
        """Filtra por empresa del usuario"""
        user = self.request.user
        if hasattr(user, 'empresa') and user.empresa:
            return ResponsableDocumento.objects.filter(
                empresa=user.empresa
            ).select_related('beneficiario')
        return ResponsableDocumento.objects.none()

    def perform_create(self, serializer):
        """Asigna la empresa del usuario al crear"""
        serializer.save(empresa=self.request.user.empresa)

    @action(detail=False, methods=['get'])
    def activos(self, request):
        """Lista solo responsables activos"""
        queryset = self.get_queryset().filter(es_activo=True)
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def tipos(self, request):
        """Lista los tipos de responsable disponibles"""
        tipos = [
            {'value': choice[0], 'label': choice[1]}
            for choice in TipoResponsable.choices
        ]
        return Response(tipos)

    @action(detail=False, methods=['get'])
    def roles(self, request):
        """Lista los roles de firma disponibles"""
        roles = [
            {'value': choice[0], 'label': choice[1]}
            for choice in RolEnDocumento.choices
        ]
        return Response(roles)

    @action(detail=True, methods=['post'])
    def activar(self, request, pk=None):
        """Activa un responsable"""
        responsable = self.get_object()
        responsable.es_activo = True
        responsable.save()
        serializer = ResponsableDocumentoListSerializer(responsable)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def desactivar(self, request, pk=None):
        """Desactiva un responsable"""
        responsable = self.get_object()
        responsable.es_activo = False
        responsable.save()
        serializer = ResponsableDocumentoListSerializer(responsable)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='crear_multiple')
    def crear_multiple(self, request):
        """
        Crea múltiples registros de responsable con diferentes roles.
        Útil cuando un responsable tiene varios roles en diferentes documentos.
        
        Si se envían roles_cdp, roles_rp, etc. como arrays, se creará UN registro
        con el primer rol de cada tipo. Si necesita múltiples roles del mismo tipo
        en documentos diferentes, debe crear registros separados.
        """
        data = request.data.copy()
        empresa = request.user.empresa
        
        # Extraer arrays de roles del request original (antes de pasar al serializer)
        roles_cdp = data.pop('roles_cdp', []) or []
        roles_rp = data.pop('roles_rp', []) or []
        roles_obligacion = data.pop('roles_obligacion', []) or []
        roles_pago = data.pop('roles_pago', []) or []
        
        # Preparar datos base para el responsable
        base_data = {
            'tipo_responsable': data.get('tipo_responsable'),
            'nombre_manual': data.get('nombre_manual') or None,
            'cargo_manual': data.get('cargo_manual') or None,
            'beneficiario_id': data.get('beneficiario'),
            'es_activo': data.get('es_activo', True),
            'orden_visualizacion': data.get('orden_visualizacion', 0),
            'observaciones': data.get('observaciones') or None,
        }
        
        # Limpiar campos vacíos
        if not base_data['nombre_manual']:
            base_data.pop('nombre_manual')
        if not base_data['cargo_manual']:
            base_data.pop('cargo_manual')
        if not base_data['beneficiario_id']:
            base_data.pop('beneficiario_id')
        if not base_data['observaciones']:
            base_data.pop('observaciones')
        
        # Validar que tenga beneficiario o nombre_manual
        if not base_data.get('beneficiario_id') and not base_data.get('nombre_manual'):
            return Response(
                {'error': 'Debe especificar un beneficiario o un nombre manual'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Crear un solo registro con todos los roles asignados (tomando el primero de cada array)
        responsable_data = {
            **base_data,
            'empresa': empresa,
            'rol_en_cdp': roles_cdp[0] if roles_cdp else None,
            'rol_en_rp': roles_rp[0] if roles_rp else None,
            'rol_en_obligacion': roles_obligacion[0] if roles_obligacion else None,
            'rol_en_pago': roles_pago[0] if roles_pago else None,
        }
        
        with transaction.atomic():
            responsable = ResponsableDocumento.objects.create(**responsable_data)
        
        return Response({
            'mensaje': 'Responsable creado exitosamente',
            'cantidad_creados': 1,
            'responsables': [ResponsableDocumentoListSerializer(responsable).data]
        }, status=status.HTTP_201_CREATED)
