"""
Middleware de Security Headers para GESPRECON.

Agrega headers de seguridad HTTP a todas las respuestas:
- Content-Security-Policy (CSP)
- Permissions-Policy
- X-Permitted-Cross-Domain-Policies
- Cross-Origin-Opener-Policy (COOP)
- Cross-Origin-Resource-Policy (CORP)

Los headers que Django maneja nativamente (X-Frame-Options, X-Content-Type-Options,
Referrer-Policy, HSTS) se configuran en settings.py.
"""
from django.conf import settings


class SecurityHeadersMiddleware:
    """
    Agrega headers de seguridad que Django no incluye por defecto.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self._frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')

    def __call__(self, request):
        response = self.get_response(request)

        # ── Content-Security-Policy ──
        # Política restrictiva para una API REST (no sirve HTML público)
        csp_directives = [
            "default-src 'none'",
            f"connect-src 'self' {self._frontend_url}",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "form-action 'self'",
        ]

        # En desarrollo, permitir unsafe-inline para browsable API de DRF
        if settings.DEBUG:
            csp_directives = [
                "default-src 'self'",
                "style-src 'self' 'unsafe-inline'",
                "script-src 'self' 'unsafe-inline'",
                "img-src 'self' data:",
                f"connect-src 'self' {self._frontend_url}",
                "frame-ancestors 'self'",
                "base-uri 'self'",
                "form-action 'self'",
            ]

        response['Content-Security-Policy'] = '; '.join(csp_directives)

        # ── Permissions-Policy ──
        # Deshabilitar APIs del navegador que una API REST no necesita
        response['Permissions-Policy'] = (
            'accelerometer=(), '
            'camera=(), '
            'geolocation=(), '
            'gyroscope=(), '
            'magnetometer=(), '
            'microphone=(), '
            'payment=(), '
            'usb=()'
        )

        # ── Cross-Origin headers ──
        response['X-Permitted-Cross-Domain-Policies'] = 'none'
        response['Cross-Origin-Opener-Policy'] = 'same-origin'
        response['Cross-Origin-Resource-Policy'] = 'same-origin'

        return response
