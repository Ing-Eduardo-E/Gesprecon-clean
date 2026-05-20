from rest_framework import serializers
from apps.comun.models import CatalogoEntidad

class CatalogoEntidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = CatalogoEntidad
        fields = '__all__'
