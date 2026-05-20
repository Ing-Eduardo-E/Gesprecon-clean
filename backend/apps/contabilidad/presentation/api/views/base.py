from rest_framework import viewsets
from rest_framework.response import Response

class ContabilidadBaseViewSet(viewsets.ModelViewSet):
    """
    Base ViewSet que envuelve las respuestas en el formato esperado por el frontend contable:
    {
        "success": True,
        "data": ...,
        "status": 200
    }
    """
    def finalize_response(self, request, response, *args, **kwargs):
        if response.status_code < 400 and not isinstance(response.data, dict) or (isinstance(response.data, dict) and 'success' not in response.data):
            response.data = {
                'success': True,
                'data': response.data,
                'status': response.status_code
            }
        elif response.status_code >= 400 and isinstance(response.data, dict) and 'success' not in response.data:
             response.data = {
                'success': False,
                'message': response.data.get('detail', 'Error en la solicitud'),
                'errors': response.data,
                'status': response.status_code
            }
        return super().finalize_response(request, response, *args, **kwargs)
