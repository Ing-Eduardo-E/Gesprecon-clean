"""Vistas públicas de JWKS — Decreto: NUNCA exponer claves privadas."""

from __future__ import annotations

from django.http import JsonResponse
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from jwks.services import build_jwks_payload


@extend_schema(exclude=True)
def jwks_view(_request) -> JsonResponse:
    """``GET /.well-known/jwks.json`` — claves públicas vivas + previas."""
    payload = build_jwks_payload()
    response = JsonResponse(payload)
    response["Cache-Control"] = "public, max-age=300"
    return response


class JWKSAPIView(APIView):
    """Alias bajo ``/api/iam/jwks/`` — útil para que aparezca en OpenAPI."""

    authentication_classes: list = []
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Claves públicas RS256 (JWKS)",
        description=(
            "Publica las claves públicas activas + previas (no retiradas) para validar "
            "JWT emitidos por iam-service. Formato RFC 7517."
        ),
        responses={200: dict},
        tags=["jwks"],
    )
    def get(self, _request: Request) -> Response:
        return Response(build_jwks_payload())
