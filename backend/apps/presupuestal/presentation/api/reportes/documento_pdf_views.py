"""
Views para generación de documentos PDF individuales (CDP, RP, OP, PP)
"""
from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework.response import Response

from apps.presupuestal.application.use_cases.reportes.generar_documento_pdf_use_case import (
    GenerarDocumentoPDFUseCase,
)


class CDPDocumentoPDFView(APIView):
    """GET /reportes/documentos/cdp/{id}/pdf/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            use_case = GenerarDocumentoPDFUseCase(empresa=request.user.empresa)
            buf, filename = use_case.generar_cdp_pdf(pk)
            response = HttpResponse(buf.getvalue(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        except Exception as e:
            if 'does not exist' in str(e) or 'matching query' in str(e):
                return Response({'error': 'CDP no encontrado'}, status=status.HTTP_404_NOT_FOUND)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RPDocumentoPDFView(APIView):
    """GET /reportes/documentos/rp/{id}/pdf/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            use_case = GenerarDocumentoPDFUseCase(empresa=request.user.empresa)
            buf, filename = use_case.generar_rp_pdf(pk)
            response = HttpResponse(buf.getvalue(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        except Exception as e:
            if 'does not exist' in str(e) or 'matching query' in str(e):
                return Response({'error': 'RP no encontrado'}, status=status.HTTP_404_NOT_FOUND)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class OPDocumentoPDFView(APIView):
    """GET /reportes/documentos/op/{id}/pdf/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            use_case = GenerarDocumentoPDFUseCase(empresa=request.user.empresa)
            buf, filename = use_case.generar_op_pdf(pk)
            response = HttpResponse(buf.getvalue(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        except Exception as e:
            if 'does not exist' in str(e) or 'matching query' in str(e):
                return Response({'error': 'OP no encontrada'}, status=status.HTTP_404_NOT_FOUND)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class PPDocumentoPDFView(APIView):
    """GET /reportes/documentos/pp/{id}/pdf/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            use_case = GenerarDocumentoPDFUseCase(empresa=request.user.empresa)
            buf, filename = use_case.generar_pp_pdf(pk)
            response = HttpResponse(buf.getvalue(), content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        except Exception as e:
            if 'does not exist' in str(e) or 'matching query' in str(e):
                return Response({'error': 'PP no encontrado'}, status=status.HTTP_404_NOT_FOUND)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
