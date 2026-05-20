"""
Middleware de contexto de empresa para GESPRECON.

ARQUITECTURA: Este sistema usa shared database con aislamiento por FK 'empresa'.
Cada modelo de negocio tiene empresa = ForeignKey('comun.Empresa').
El aislamiento se garantiza filtrando queryset por request.user.empresa en cada ViewSet.

Este middleware simplemente expone request.empresa como atajo para las vistas
que necesiten acceder rápidamente al tenant del usuario autenticado.
"""


class TenantMiddleware:
    """
    Middleware que establece request.empresa a partir del usuario autenticado.

    - Si el usuario está autenticado: request.empresa = user.empresa (puede ser None para SUPERADMIN)
    - Si no está autenticado: request.empresa = None

    Nota: el aislamiento real de datos ocurre en get_queryset() de cada ViewSet
    mediante .filter(empresa=request.user.empresa). Este middleware sólo es un atajo
    de conveniencia; no reemplaza esa responsabilidad.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Establecer contexto de empresa antes de procesar la request
        if hasattr(request, 'user') and request.user.is_authenticated:
            request.empresa = getattr(request.user, 'empresa', None)
        else:
            request.empresa = None

        return self.get_response(request)
