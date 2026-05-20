from __future__ import annotations

from rest_framework import serializers

from modificaciones_contrato.models import ModificacionContrato


class ModificacionContratoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModificacionContrato
        fields = ("id", "contrato", "tipo", "valor", "dias", "descripcion", "fecha",
                  "created_at", "updated_at", "created_by", "updated_by")
        read_only_fields = ("id", "created_at", "updated_at",
                             "created_by", "updated_by")
