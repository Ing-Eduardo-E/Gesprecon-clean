from __future__ import annotations

from rest_framework import serializers

from flujo.models import CDP, OP, PP, RP


class CDPSerializer(serializers.ModelSerializer):
    class Meta:
        model = CDP
        fields = ("id", "gasto", "valor", "fecha", "estado",
                  "created_at", "updated_at", "created_by", "updated_by")
        read_only_fields = ("id", "estado", "created_at", "updated_at",
                             "created_by", "updated_by")


class RPSerializer(serializers.ModelSerializer):
    class Meta:
        model = RP
        fields = ("id", "cdp", "valor", "fecha", "estado",
                  "created_at", "updated_at", "created_by", "updated_by")
        read_only_fields = ("id", "estado", "created_at", "updated_at",
                             "created_by", "updated_by")


class OPSerializer(serializers.ModelSerializer):
    class Meta:
        model = OP
        fields = ("id", "rp", "valor", "fecha", "estado",
                  "created_at", "updated_at", "created_by", "updated_by")
        read_only_fields = ("id", "estado", "created_at", "updated_at",
                             "created_by", "updated_by")


class PPSerializer(serializers.ModelSerializer):
    class Meta:
        model = PP
        fields = ("id", "op", "valor", "fecha", "estado",
                  "created_at", "updated_at", "created_by", "updated_by")
        read_only_fields = ("id", "estado", "created_at", "updated_at",
                             "created_by", "updated_by")
