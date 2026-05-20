"""
Middleware para establecer zona horaria de Colombia
"""
import zoneinfo
from django.utils import timezone


class ColombiaTimezoneMiddleware:
    """
    Middleware que establece la zona horaria de Colombia (America/Bogota)
    para todas las requests.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
        self.tz = zoneinfo.ZoneInfo('America/Bogota')
    
    def __call__(self, request):
        # Activar la zona horaria de Colombia
        timezone.activate(self.tz)
        
        response = self.get_response(request)
        
        # Desactivar después de la respuesta
        timezone.deactivate()
        
        return response
