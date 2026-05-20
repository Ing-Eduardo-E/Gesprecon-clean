from rest_framework import viewsets, permissions
from apps.comun.models import CatalogoEntidad
from apps.comun.api.serializers.catalogo_serializers import CatalogoEntidadSerializer

class CatalogoEntidadViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para consultar catálogos de entidades (EPS, Bancos, etc.)
    """
    queryset = CatalogoEntidad.objects.filter(activo=True)
    serializer_class = CatalogoEntidadSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        tipo = self.request.query_params.get('tipo', None)
        if tipo:
            queryset = queryset.filter(tipo=tipo)
        return queryset
