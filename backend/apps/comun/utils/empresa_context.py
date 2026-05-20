"""
Utilidades de contexto de empresa para vistas de API

Proporciona funciones helper para obtener la empresa del usuario autenticado
en el contexto de las vistas de Django REST Framework.
"""
from rest_framework.permissions import BasePermission


class HasEmpresa(BasePermission):
    """
    Permiso que verifica que el usuario autenticado tenga empresa asignada.
    Usar junto con IsAuthenticated en ViewSets que requieran contexto de empresa.
    """
    message = 'El usuario no tiene una empresa asignada. Contacte al administrador.'

    def has_permission(self, request, view):
        return bool(
            hasattr(request, 'user')
            and request.user.is_authenticated
            and getattr(request.user, 'empresa', None) is not None
        )


def get_user_empresa(request):
    """
    Obtiene la empresa asociada al usuario autenticado.
    
    Esta función es un helper para extraer la empresa del usuario
    en vistas basadas en ViewSet o APIView.
    
    Args:
        request: HttpRequest o Request de DRF con usuario autenticado
        
    Returns:
        Empresa: Instancia del modelo Empresa asociada al usuario, o None si:
            - El usuario no está autenticado
            - El usuario no tiene empresa asociada
    
    Ejemplo de uso en ViewSet:
        `python
        class MiViewSet(viewsets.ModelViewSet):
            def get_queryset(self):
                empresa = get_user_empresa(self.request)
                if not empresa:
                    return self.queryset.none()
                return self.queryset.filter(empresa=empresa)
        `
    
    Ejemplo de uso en APIView:
        `python
        @api_view(['GET'])
        def mi_vista(request):
            empresa = get_user_empresa(request)
            if not empresa:
                return Response({'error': 'Usuario sin empresa'}, status=400)
            # ... lógica con empresa
        `
    """
    if hasattr(request, 'user') and request.user.is_authenticated:
        return getattr(request.user, 'empresa', None)
    return None


def get_vigencia_activa(request):
    """
    Obtiene el año de la vigencia fiscal activa de la empresa del usuario.
    
    Esta función es un helper para obtener la vigencia fiscal activa
    de forma consistente en todo el backend, evitando el uso de
    timezone.now().year como fallback que puede causar inconsistencias.
    
    Args:
        request: HttpRequest o Request de DRF con usuario autenticado
        
    Returns:
        int: Año de la vigencia fiscal activa, o None si:
            - El usuario no tiene empresa asociada
            - La empresa no tiene vigencia activa
    
    Ejemplo de uso en ViewSet:
        ```python
        class MiViewSet(viewsets.ModelViewSet):
            @action(detail=False, methods=['get'])
            def mi_accion(self, request):
                vigencia = get_vigencia_activa(request)
                if not vigencia:
                    return Response({'error': 'Sin vigencia activa'}, status=400)
                # ... lógica con vigencia
        ```
    
    IMPORTANTE: No se usa timezone.now().year como fallback.
    Si no hay vigencia activa, se debe lanzar un error apropiado.
    """
    from apps.comun.models import VigenciaFiscal
    
    empresa = get_user_empresa(request)
    if not empresa:
        return None
    
    try:
        # 1. Intentar obtener la vigencia desde el contexto global (header)
        vigencia_id = request.META.get('HTTP_X_VIGENCIA_ID') if hasattr(request, 'META') else None
        
        if vigencia_id:
            try:
                vigencia = VigenciaFiscal.objects.get(
                    id=vigencia_id,
                    empresa=empresa
                )
                return vigencia.anio
            except VigenciaFiscal.DoesNotExist:
                # Si el ID enviado no es válido para esta empresa, hacer fallback
                pass

        # 2. Fallback: Obtener la vigencia ABIERTA por defecto
        vigencia = VigenciaFiscal.objects.get(
            empresa=empresa,
            estado='ABIERTA'
        )
        return vigencia.anio
    except VigenciaFiscal.DoesNotExist:
        return None


def get_vigencia_activa_o_error(request, raise_on_none=True):
    """
    Obtiene el año de la vigencia fiscal activa o lanza un error.
    
    Args:
        request: HttpRequest o Request de DRF con usuario autenticado
        raise_on_none: Si True, lanza ValueError si no hay vigencia activa
        
    Returns:
        int: Año de la vigencia fiscal activa
        
    Raises:
        ValueError: Si raise_on_none es True y no hay vigencia activa
    """
    vigencia = get_vigencia_activa(request)
    if vigencia is None and raise_on_none:
        raise ValueError("No hay una vigencia fiscal activa configurada para esta empresa")
    return vigencia

