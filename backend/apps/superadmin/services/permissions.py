"""
Permisos personalizados para el módulo SuperAdmin
Sistema GESPRECON - Seguridad granular
"""
import logging
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from typing import Any

logger = logging.getLogger('apps.superadmin.permissions')


class IsSuperAdminPermission(BasePermission):
    """
    Permiso que solo permite acceso a SuperAdministradores
    
    Valida:
    - Usuario autenticado
    - Usuario activo
    - Rol SUPER_ADMIN
    - Registra intentos de acceso no autorizado
    """
    
    def has_permission(self, request: Request, view: Any) -> bool:  # type: ignore[override]
        """
        Verificar si el usuario tiene permisos de SuperAdmin

        Args:
            request: Request HTTP
            view: Vista siendo accedida

        Returns:
            bool: True si tiene permisos, False en caso contrario
        """
        try:
            # Usuario debe estar autenticado
            if not request.user or not request.user.is_authenticated:
                logger.warning(f"Acceso no autenticado a endpoint SuperAdmin: {request.path}")
                return False
            
            # Usuario debe estar activo
            if not request.user.is_active:
                logger.warning(f"Usuario inactivo intentó acceso SuperAdmin: {request.user.email}")
                return False
            
            # Usuario debe tener rol SuperAdmin
            if not (hasattr(request.user, 'rol') and 
                   request.user.rol and 
                   request.user.rol.codigo == 'SUPERADMIN'):
                logger.warning(
                    f"Usuario sin permisos SuperAdmin intentó acceso: {request.user.email} "
                    f"- Rol: {getattr(request.user.rol, 'codigo', 'SIN_ROL') if hasattr(request.user, 'rol') else 'SIN_ROL'}"
                )
                return False
            
            # Log de acceso autorizado
            logger.info(f"Acceso SuperAdmin autorizado: {request.user.email} -> {request.path}")
            return True
            
        except Exception as e:
            logger.error(f"Error verificando permisos SuperAdmin: {str(e)}")
            return False

    def has_object_permission(self, request: Request, view: Any, obj: Any) -> bool:  # type: ignore[override]
        """
        Verificar permisos a nivel de objeto

        SuperAdmin tiene acceso a todos los objetos del sistema
        """
        return self.has_permission(request, view)


class IsSuperAdminOrOwnerPermission(BasePermission):
    """
    Permiso que permite acceso a SuperAdmin o al propietario del objeto

    Útil para endpoints donde el SuperAdmin puede ver todo,
    pero otros usuarios solo pueden ver sus propios datos
    """

    def has_permission(self, request: Request, view: Any) -> bool:  # type: ignore[override]
        """Todos los usuarios autenticados pueden acceder"""
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request: Request, view: Any, obj: Any) -> bool:  # type: ignore[override]
        """
        SuperAdmin puede acceder a todo,
        otros usuarios solo a sus objetos
        """
        try:
            # SuperAdmin tiene acceso total
            if (hasattr(request.user, 'rol') and 
                request.user.rol and 
                request.user.rol.codigo == 'SUPERADMIN'):
                return True
            
            # Verificar si es propietario del objeto
            if hasattr(obj, 'user'):
                return obj.user == request.user
            elif hasattr(obj, 'created_by'):
                return obj.created_by == request.user
            elif hasattr(obj, 'empresa') and hasattr(request.user, 'empresa'):
                return obj.empresa == request.user.empresa
            
            return False
            
        except Exception as e:
            logger.error(f"Error verificando permisos de propietario: {str(e)}")
            return False


class IsSuperAdminReadOnlyPermission(BasePermission):
    """
    Permiso que permite a SuperAdmin solo lectura

    Útil para endpoints de estadísticas y reportes donde
    no se requiere modificación
    """

    def has_permission(self, request: Request, view: Any) -> bool:  # type: ignore[override]
        """
        Verificar acceso de solo lectura para SuperAdmin
        """
        # Debe ser SuperAdmin
        if not (request.user and 
                request.user.is_authenticated and 
                hasattr(request.user, 'rol') and 
                request.user.rol and 
                request.user.rol.codigo == 'SUPERADMIN'):
            return False
        
        # Solo métodos de lectura
        return request.method in ['GET', 'HEAD', 'OPTIONS']


class IsSystemMaintenanceModePermission(BasePermission):
    """
    Permiso especial para modo de mantenimiento

    Solo SuperAdmin puede acceder cuando el sistema está en mantenimiento
    """

    def has_permission(self, request: Request, view: Any) -> bool:  # type: ignore[override]
        """
        Verificar acceso en modo mantenimiento
        """
        # TODO: Implementar lógica de modo mantenimiento
        # from django.conf import settings
        # if getattr(settings, 'MAINTENANCE_MODE', False):
        #     return IsSuperAdminPermission().has_permission(request, view)
        
        # Por ahora, comportamiento normal
        return True


def get_client_ip(request: Request) -> str:
    """
    Obtener IP del cliente de manera segura
    
    Args:
        request: Request HTTP
        
    Returns:
        str: Dirección IP del cliente
    """
    try:
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR', 'UNKNOWN')
        return ip
    except Exception:
        return 'UNKNOWN'


def log_permission_denied(request: Request, reason: str) -> None:
    """
    Registrar intento de acceso denegado
    
    Args:
        request: Request HTTP
        reason: Razón de la denegación
    """
    try:
        user_email = getattr(request.user, 'email', 'ANONIMO') if request.user else 'ANONIMO'
        client_ip = get_client_ip(request)
        
        logger.warning(
            f"ACCESO_DENEGADO - Usuario: {user_email} | "
            f"IP: {client_ip} | "
            f"Endpoint: {request.path} | "
            f"Método: {request.method} | "
            f"Razón: {reason}"
        )
    except Exception as e:
        logger.error(f"Error registrando acceso denegado: {str(e)}")


# Decorador para funciones que requieren SuperAdmin
def require_superadmin(view_func):
    """
    Decorador para funciones que requieren permisos de SuperAdmin
    
    Usage:
        @require_superadmin
        def my_function(request, ...):
            pass
    """
    def wrapper(request, *args, **kwargs):
        permission = IsSuperAdminPermission()
        if not permission.has_permission(request, None):
            log_permission_denied(request, "Función requiere SuperAdmin")
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Solo SuperAdministradores pueden acceder a esta funcionalidad")
        
        return view_func(request, *args, **kwargs)
    
    return wrapper