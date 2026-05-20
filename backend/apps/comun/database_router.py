"""
Database Router para Multi-Tenancy

Dirige las consultas a la base de datos correcta según el tenant activo.
"""
from threading import local

# Thread-local storage para el tenant actual
_thread_locals = local()


def get_current_tenant():
    """Obtiene el tenant actual del contexto de la request"""
    return getattr(_thread_locals, 'tenant', None)


def set_current_tenant(tenant):
    """Establece el tenant actual en el contexto"""
    _thread_locals.tenant = tenant


def get_current_db():
    """Obtiene la BD actual basada en el tenant"""
    tenant = get_current_tenant()
    if tenant and hasattr(tenant, 'subdomain'):
        return f"tenant_{tenant.subdomain}"
    return 'default'


class TenantDatabaseRouter:
    """
    Router que dirige queries a la BD correcta según el tenant activo.
    
    Modelos en apps 'core' (autenticacion, comun.Tenant) van a 'default'.
    Todos los demás modelos van a la BD del tenant activo.
    """
    
    # Apps que siempre van a la BD core (default)
    CORE_APPS = [
        'auth',
        'contenttypes',
        'sessions',
        'admin',
        'autenticacion',  # Usuarios van en BD core
        'comun',          # Empresa, VigenciaFiscal - requeridos por autenticacion
    ]
    
    # Modelos específicos que van a BD core
    CORE_MODELS = [
        'comun.tenant',
        'comun.catalogoentidad',
    ]
    
    def _is_core_model(self, model):
        """Determina si un modelo pertenece al core"""
        app_label = model._meta.app_label
        model_name = model._meta.model_name
        
        # Apps completas que van a core
        if app_label in self.CORE_APPS:
            return True
        
        # Modelos específicos que van a core
        full_name = f"{app_label}.{model_name}"
        if full_name in self.CORE_MODELS:
            return True
        
        return False
    
    def db_for_read(self, model, **hints):
        """Determina la BD para operaciones de lectura"""
        if self._is_core_model(model):
            return 'default'
        return get_current_db()
    
    def db_for_write(self, model, **hints):
        """Determina la BD para operaciones de escritura"""
        if self._is_core_model(model):
            return 'default'
        return get_current_db()
    
    def allow_relation(self, obj1, obj2, **hints):
        """
        Permite relaciones entre modelos de la misma BD.
        Las relaciones entre core y tenant se manejan por lógica de aplicación.
        """
        # Si ambos son del core, permitir
        if self._is_core_model(obj1) and self._is_core_model(obj2):
            return True
        
        # Si ambos son del tenant, permitir
        if not self._is_core_model(obj1) and not self._is_core_model(obj2):
            return True
        
        # Relaciones mixtas se permiten (se manejan en código)
        return True
    
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """
        Determina si una migración debe correr en una BD específica.
        
        - 'default': Todas las migraciones (mientras no haya BDs tenant)
        - 'tenant_*': Migraciones de apps de negocio (cuando existan)
        
        Nota: Mientras el sistema use una sola BD (default), todas las
        migraciones se ejecutan ahí. Cuando se implementen BDs tenant,
        las apps de negocio migrarán solo en tenant_*.
        """
        from django.conf import settings
        
        # Verificar si existen BDs de tenant configuradas
        tenant_dbs = [
            alias for alias in settings.DATABASES
            if alias.startswith('tenant_')
        ]
        has_tenant_dbs = len(tenant_dbs) > 0
        
        # Si no hay BDs tenant, permitir todo en default
        if not has_tenant_dbs:
            return None  # Defer to Django's default behavior
        
        # --- Multi-tenant activo ---
        
        # Para la BD default, solo apps core
        if db == 'default':
            if app_label in self.CORE_APPS:
                return True
            if model_name and f"{app_label}.{model_name}" in self.CORE_MODELS:
                return True
            # Permitir crear Tenant en default
            if app_label == 'comun' and model_name == 'tenant':
                return True
            return False
        
        # Para BDs de tenant, todo excepto core
        if db.startswith('tenant_'):
            if app_label in self.CORE_APPS:
                return False
            if model_name and f"{app_label}.{model_name}" in self.CORE_MODELS:
                return False
            return True
        
        return None
