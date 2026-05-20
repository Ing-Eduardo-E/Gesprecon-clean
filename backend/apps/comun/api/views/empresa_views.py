from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from apps.comun.models import Empresa
from apps.comun.api.serializers.empresa_serializers import (
    EmpresaSerializer,
    EmpresaListSerializer
)


class EmpresaViewSet(viewsets.ModelViewSet):
    """
    ViewSet de solo lectura para Empresa
    
    Los usuarios solo pueden ver la información de su propia empresa.
    El SuperAdmin puede ver todas las empresas.
    """
    
    permission_classes = [IsAuthenticated]
    queryset = Empresa.objects.all()
    
    def get_serializer_class(self):
        if self.action == 'list':
            return EmpresaListSerializer
        return EmpresaSerializer
    
    def get_queryset(self):
        """Filtrar empresas según el usuario"""
        user = self.request.user
        
        # Si es superadmin, puede ver todas las empresas
        if hasattr(user, 'rol') and user.rol and user.rol.codigo == 'SUPERADMIN':
            return Empresa.objects.all()
        
        # Usuarios normales solo ven su empresa
        if hasattr(user, 'empresa') and user.empresa:
            return Empresa.objects.filter(id=user.empresa.id)
        
        # Si no tiene empresa, no devuelve nada
        return Empresa.objects.none()
    
    def list(self, request, *args, **kwargs):
        """
        Override list para devolver directamente la empresa del usuario
        en lugar de un array, compatible con el frontend que espera
        un objeto directo en GET /api/empresa/
        """
        user = request.user
        
        # Si es superadmin, devolver lista completa
        if hasattr(user, 'rol') and user.rol and user.rol.codigo == 'SUPERADMIN':
            queryset = self.filter_queryset(self.get_queryset())
            serializer = self.get_serializer(queryset, many=True)
            return Response(serializer.data)
        
        # Para usuarios normales, devolver solo su empresa como objeto único
        if not hasattr(user, 'empresa') or not user.empresa:
            return Response(
                {
                    'success': False,
                    'message': 'Usuario sin empresa asignada',
                    'error_code': 'SIN_EMPRESA'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Devolver la empresa completa del usuario
        serializer = EmpresaSerializer(user.empresa, context={'request': request})
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    @action(detail=False, methods=['get'])
    def mi_empresa(self, request):
        """Obtener la empresa del usuario autenticado"""
        user = request.user
        
        if not hasattr(user, 'empresa') or not user.empresa:
            return Response(
                {'error': 'Usuario sin empresa asignada'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = EmpresaSerializer(user.empresa, context={'request': request})
        return Response(serializer.data)
    
    @action(detail=False, methods=['put'], url_path='actualizar')
    def actualizar(self, request):
        """Actualizar información de la empresa del usuario"""
        user = request.user
        
        if not hasattr(user, 'empresa') or not user.empresa:
            return Response(
                {
                    'success': False,
                    'message': 'Usuario sin empresa asignada',
                    'error_code': 'SIN_EMPRESA'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = user.empresa
        serializer = EmpresaSerializer(empresa, data=request.data, partial=True, context={'request': request})
        
        if serializer.is_valid():
            serializer.save()
            return Response({
                'success': True,
                'data': serializer.data,
                'message': 'Empresa actualizada exitosamente'
            })
        
        return Response(
            {
                'success': False,
                'message': 'Error al actualizar empresa',
                'errors': serializer.errors
            },
            status=status.HTTP_400_BAD_REQUEST
        )
    
    @action(detail=False, methods=['post'], url_path='subir_logo', 
            parser_classes=[MultiPartParser, FormParser])
    def subir_logo(self, request):
        """Subir logo de la empresa"""
        user = request.user
        
        if not hasattr(user, 'empresa') or not user.empresa:
            return Response(
                {
                    'success': False,
                    'message': 'Usuario sin empresa asignada',
                    'error_code': 'SIN_EMPRESA'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if 'logo' not in request.FILES:
            return Response(
                {
                    'success': False,
                    'message': 'No se proporcionó archivo de logo'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = user.empresa
        logo_file = request.FILES['logo']
        
        # Validar tamaño del archivo (máx 2MB)
        if logo_file.size > 2 * 1024 * 1024:
            return Response(
                {
                    'success': False,
                    'message': 'El archivo es demasiado grande. Tamaño máximo: 2MB'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validar tipo de archivo
        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif']
        if logo_file.content_type not in allowed_types:
            return Response(
                {
                    'success': False,
                    'message': 'Formato de archivo no permitido. Use JPG, PNG o GIF'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Guardar el logo
        empresa.logotipo = logo_file
        empresa.save()
        
        serializer = EmpresaSerializer(empresa, context={'request': request})
        return Response({
            'success': True,
            'data': serializer.data,
            'message': 'Logo actualizado exitosamente'
        })
    
    @action(detail=False, methods=['get'])
    def estadisticas(self, request):
        """Obtener estadísticas de la empresa"""
        user = request.user
        
        if not hasattr(user, 'empresa') or not user.empresa:
            return Response(
                {
                    'success': False,
                    'message': 'Usuario sin empresa asignada',
                    'error_code': 'SIN_EMPRESA'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        empresa = user.empresa
        
        # TODO: Implementar estadísticas reales según los modelos disponibles
        estadisticas = {
            'total_usuarios': 0,
            'total_vigencias': 0,
            'presupuesto_actual': 0,
            'ejecucion_presupuestal': 0
        }
        
        return Response({
            'success': True,
            'data': estadisticas
        })
