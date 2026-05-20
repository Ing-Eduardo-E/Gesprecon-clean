from __future__ import annotations

from rest_framework import serializers

from estudios_previos.models import EstudioPrevio


class EstudioPrevioSerializer(serializers.ModelSerializer):
    class Meta:
        model = EstudioPrevio
        fields = ("id", "proceso", "version", "secciones", "sha256",
                  "created_at", "updated_at", "created_by", "updated_by")
        read_only_fields = ("id", "sha256", "version", "created_at", "updated_at",
                             "created_by", "updated_by")
