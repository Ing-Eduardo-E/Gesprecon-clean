"""
Permission classes DRF centralizadas para GESPRECON
Arquitectura Hexagonal: Adaptadores delgados que delegan al dominio (usuario.tiene_permiso)

Éstas son los ADAPTADORES del puerto de seguridad. La lógica de negocio reside
exclusivamente en el modelo Usuario (dominio), no aquí.

Jerarquía:
    IsSuperAdmin         → user.es_superadmin
    IsAdminGeneral       → user.es_admin_empresa
    IsAdminOrSuperAdmin  → cualquiera de los anteriores
    HasPermiso(codigo)   → user.tiene_permiso(codigo)  [factory function]
    EmpresaDataIsolation → obj.empresa == user.empresa [nivel objeto]
"""
import logging
from rest_framework.permissions import BasePermission

logger = logging.getLogger('apps.comun.permissions')


# ---------------------------------------------------------------------------
# Clases base de rol
# ---------------------------------------------------------------------------

class IsSuperAdmin(BasePermission):
    """
    Permite acceso únicamente a SuperAdministradores del sistema.
    El SuperAdmin NO tiene empresa asociada (empresa=NULL).
    """
    message = 'No tienes permisos de SuperAdministrador.'

    def has_permission(self, request, view):
        try:
            if not request.user or not request.user.is_authenticated:
                return False
            if not request.user.is_active:
                logger.warning(f'Usuario inactivo intentó acceso SuperAdmin: {request.user.email}')
                return False
            result = bool(request.user.es_superadmin)
            if not result:
                logger.warning(
                    f'Acceso SuperAdmin denegado: {request.user.email} '
                    f'(rol={getattr(request.user.rol, "codigo", "SIN_ROL")})'
                )
            return result
        except Exception as e:
            logger.error(f'Error en IsSuperAdmin.has_permission: {e}')
            return False

    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)


class IsAdminGeneral(BasePermission):
    """
    Permite acceso únicamente a Administradores Generales de empresa.
    Excluye al SuperAdmin: éste usa sus propios endpoints.
    """
    message = 'Se requiere rol de Administrador General.'

    def has_permission(self, request, view):
        try:
            if not request.user or not request.user.is_authenticated:
                return False
            if not request.user.is_active:
                return False
            result = bool(request.user.es_admin_empresa)
            if not result:
                logger.warning(
                    f'Acceso Admin General denegado: {request.user.email} '
                    f'(rol={getattr(request.user.rol, "codigo", "SIN_ROL")})'
                )
            return result
        except Exception as e:
            logger.error(f'Error en IsAdminGeneral.has_permission: {e}')
            return False

    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)


class IsAdminOrSuperAdmin(BasePermission):
    """
    Permite acceso a SuperAdmin O Admin General.
    Útil para endpoints que ambos roles deben poder usar.
    """
    message = 'Se requiere rol de Administrador (General o SuperAdmin).'

    def has_permission(self, request, view):
        try:
            if not request.user or not request.user.is_authenticated:
                return False
            if not request.user.is_active:
                return False
            result = bool(request.user.es_superadmin or request.user.es_admin_empresa)
            if not result:
                logger.warning(
                    f'Acceso Admin/SuperAdmin denegado: {request.user.email} '
                    f'(rol={getattr(request.user.rol, "codigo", "SIN_ROL")})'
                )
            return result
        except Exception as e:
            logger.error(f'Error en IsAdminOrSuperAdmin.has_permission: {e}')
            return False

    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)


# ---------------------------------------------------------------------------
# Factory de permisos modulares (puerto → dominio)
# ---------------------------------------------------------------------------

class _HasPermiso(BasePermission):
    """
    Permission class genérica creada por HasPermiso().
    Delega al método de dominio usuario.tiene_permiso().
    """

    def __init__(self, codigo_permiso: str):
        self.codigo_permiso = codigo_permiso
        self.message = f'No tienes el permiso requerido: {codigo_permiso}'

    def has_permission(self, request, view):
        try:
            if not request.user or not request.user.is_authenticated:
                return False
            if not request.user.is_active:
                return False
            result = request.user.tiene_permiso(self.codigo_permiso)
            if not result:
                logger.warning(
                    f'Permiso "{self.codigo_permiso}" denegado: {request.user.email} '
                    f'(rol={getattr(request.user.rol, "codigo", "SIN_ROL")})'
                )
            return result
        except Exception as e:
            logger.error(f'Error en HasPermiso("{self.codigo_permiso}").has_permission: {e}')
            return False

    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)


def HasPermiso(codigo_permiso: str) -> _HasPermiso:
    """
    Factory que retorna una clase Permission configurada para el permiso indicado.

    Uso:
        permission_classes = [IsAuthenticated, HasPermiso('presupuesto.crear')]

    Jerarquía respetada por usuario.tiene_permiso():
        1. SuperAdmin       → siempre True
        2. Admin General    → siempre True
        3. Usuario regular  → verifica permisos asignados

    Args:
        codigo_permiso: Código único del permiso (ej: 'presupuesto.crear')

    Returns:
        Instancia de _HasPermiso configurada
    """
    return _HasPermiso(codigo_permiso)


# ---------------------------------------------------------------------------
# Aislamiento multi-tenant a nivel de objeto
# ---------------------------------------------------------------------------

class EmpresaDataIsolation(BasePermission):
    """
    Verifica que el objeto accedido pertenezca a la empresa del usuario.
    Usar como segundo permiso en has_object_permission para multi-tenancy.

    El SuperAdmin puede acceder a datos de cualquier empresa (operaciones de sistema).

    Uso:
        permission_classes = [IsAuthenticated, EmpresaDataIsolation]
    """
    message = 'No tienes acceso a datos de otra empresa.'

    def has_permission(self, request, view):
        # Permitir a nivel colección; el filtrado real ocurre en get_queryset()
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        try:
            if not request.user or not request.user.is_authenticated:
                return False
            # SuperAdmin puede acceder a cualquier objeto del sistema
            if request.user.es_superadmin:
                return True
            # Verificar que el objeto pertenezca a la empresa del usuario
            obj_empresa = getattr(obj, 'empresa', None)
            user_empresa = getattr(request.user, 'empresa', None)
            if obj_empresa is None or user_empresa is None:
                logger.warning(
                    f'EmpresaDataIsolation: empresa no determinable '
                    f'(user={request.user.email}, obj={obj.__class__.__name__}:{getattr(obj, "pk", "?")})'
                )
                return False
            result = obj_empresa == user_empresa
            if not result:
                logger.warning(
                    f'Aislamiento tenant violado: {request.user.email} '
                    f'intentó acceder a {obj.__class__.__name__}:{obj.pk} '
                    f'(empresa {obj_empresa.id} ≠ {user_empresa.id})'
                )
            return result
        except Exception as e:
            logger.error(f'Error en EmpresaDataIsolation.has_object_permission: {e}')
            return False
