from django.apps import AppConfig


class GestionUsuariosConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.gestion_usuarios'
    verbose_name = 'Gestión de Usuarios'
    
    def ready(self):
        """Importar señales cuando la aplicación esté lista"""
        try:
            import apps.gestion_usuarios.signals  # noqa: F401
        except ImportError:
            pass
