from __future__ import annotations

from rest_framework import serializers

from supervision.models import Supervision


class SupervisionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supervision
        fields = ("id", "contrato", "supervisor_id", "informes",
                  "created_at", "updated_at", "created_by", "updated_by")
        read_only_fields = ("id", "created_at", "updated_at",
                             "created_by", "updated_by")
