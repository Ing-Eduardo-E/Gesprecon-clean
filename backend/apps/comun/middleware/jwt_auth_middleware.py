"""
JWT Auth Middleware — pobla request.user desde la cookie access_token antes
de la cadena de middlewares de Django.

Motivo: CookieJWTAuthentication corre en DRF.APIView.dispatch (después del
middleware chain), por lo que TenantMiddleware y RLSMiddleware se ejecutan
cuando request.user todavía es AnonymousUser. Esto anula RLS para el 100%
de las peticiones JWT.

Este middleware debe registrarse INMEDIATAMENTE DESPUÉS de
AuthenticationMiddleware y ANTES de TenantMiddleware.
"""
from django.utils.functional import SimpleLazyObject
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework.exceptions import AuthenticationFailed


def _resolve_jwt_user(request):
    cookie_token = request.COOKIES.get('access_token')
    if not cookie_token:
        return None

    auth = JWTAuthentication()
    try:
        validated = auth.get_validated_token(cookie_token)
        return auth.get_user(validated)
    except (InvalidToken, TokenError, AuthenticationFailed):
        return None


class JWTAuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        existing_user = getattr(request, 'user', None)
        if existing_user is None or not existing_user.is_authenticated:
            jwt_user = _resolve_jwt_user(request)
            if jwt_user is not None:
                request.user = SimpleLazyObject(lambda: jwt_user)
        return self.get_response(request)
