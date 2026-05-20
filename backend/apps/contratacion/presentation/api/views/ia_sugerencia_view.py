"""
Endpoint IA: sugerir objeto y obligaciones del contrato.
"""
from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.contratacion.application.services import IAObjetoObligacionesService


class IASugerenciaObjetoObligacionesView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        tipo_contratacion = request.data.get('tipo_contratacion', '').strip()
        rol_contratista = request.data.get('rol_contratista', '').strip()
        contexto_breve = request.data.get('contexto_breve', '').strip()

        if not tipo_contratacion or not rol_contratista:
            return Response(
                {'detail': 'tipo_contratacion y rol_contratista son requeridos.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        service = IAObjetoObligacionesService()
        try:
            resultado = service.sugerir(
                empresa=request.user.empresa,
                tipo_contratacion=tipo_contratacion,
                rol_contratista=rol_contratista,
                contexto_breve=contexto_breve,
            )
        except RuntimeError as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(resultado.to_dict(), status=status.HTTP_200_OK)
