"""
ViewSet: ConfiguracionViaticosViewSet

GET/PATCH de configuración de viáticos (singleton por empresa).
"""
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from ....infrastructure.models.configuracion_viaticos import ConfiguracionViaticos
from ...serializers.configuracion_serializers import (
    ConfiguracionViaticosSerializer,
    ConfiguracionViaticosUpdateSerializer,
)


class ConfiguracionViaticosViewSet(viewsets.ModelViewSet):
    """
    ViewSet para configuración de viáticos.

    Singleton por empresa — si no existe, la crea vacía.
    """
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_queryset(self):
        empresa = self.request.user.empresa
        return ConfiguracionViaticos.objects.filter(empresa=empresa)

    def get_serializer_class(self):
        if self.action in ['partial_update']:
            return ConfiguracionViaticosUpdateSerializer
        return ConfiguracionViaticosSerializer

    def list(self, request, *args, **kwargs):
        """Retorna la configuración de la empresa (singleton)."""
        empresa = request.user.empresa
        config, _ = ConfiguracionViaticos.objects.get_or_create(
            empresa=empresa,
            defaults={
                'autoridad_comisionante': '',
                'cargo_autoridad': '',
                'departamento_sede': '',
                'municipio_sede': '',
            }
        )
        return Response(ConfiguracionViaticosSerializer(config).data)
