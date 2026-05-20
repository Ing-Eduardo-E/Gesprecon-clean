"""
CookieJWTAuthentication
======================
Autenticación JWT que lee el access_token desde una HttpOnly cookie
en lugar del header Authorization: Bearer.

Esto previene acceso al token desde JavaScript (XSS).
"""
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework.exceptions import AuthenticationFailed


class CookieJWTAuthentication(JWTAuthentication):
    """
    Extiende JWTAuthentication para leer el token desde la cookie
    'access_token' (HttpOnly) en lugar del header Authorization.

    Mantiene compatibilidad con header Authorization como fallback
    (útil para Swagger UI, mobile clients, tests).
    """

    def authenticate(self, request):
        # 1. Intentar desde cookie HttpOnly (flujo normal del browser)
        cookie_token = request.COOKIES.get('access_token')
        if cookie_token:
            try:
                validated_token = self.get_validated_token(cookie_token)
                user = self.get_user(validated_token)
                return (user, validated_token)
            except (InvalidToken, TokenError, AuthenticationFailed):
                # Cookie presente pero inválida — no hacer fallback al header
                # para evitar bypass de seguridad
                return None

        # 2. Fallback al header Authorization: Bearer (Swagger, tests, mobile)
        return super().authenticate(request)
