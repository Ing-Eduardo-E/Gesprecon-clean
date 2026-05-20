from __future__ import annotations

from rest_framework import serializers

from modificaciones.models import ModificacionPresupuestal


class ModificacionCreateSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=("ADICION", "REDUCCION", "TRASLADO"))
    valor = serializers.DecimalField(max_digits=18, decimal_places=2)
    fecha = serializers.DateField()
    rubro_origen_id = serializers.UUIDField(required=False, allow_null=True)
    rubro_destino_id = serializers.UUIDField(required=False, allow_null=True)
    descripcion = serializers.CharField(required=False, allow_blank=True, default="")


class ModificacionReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModificacionPresupuestal
        fields = ("id", "tipo", "valor", "fecha", "descripcion",
                  "rubro_origen", "rubro_destino",
                  "created_at", "updated_at", "created_by", "updated_by")
