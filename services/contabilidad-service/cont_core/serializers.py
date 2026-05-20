"""Serializers DRF del núcleo contable."""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from common.tenant import tenant_id_from_request, user_id_from_request

from .models import (
    AsientoContable,
    ComprobanteContable,
    ConfiguracionContable,
    EstadoComprobante,
    OrigenReferencia,
    PeriodoContable,
    PlanCuentas,
    TipoComprobante,
)
from .presupuesto import validar_referencia_externa
from .validators import (
    validar_asiento_valores,
    validar_comprobante_editable,
    validar_cuenta_imputable,
    validar_partida_doble,
    validar_periodo_abierto,
)

ZERO = Decimal("0.00")


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------


def _tenant_and_user(context):
    request = context.get("request")
    tenant_id = tenant_id_from_request(request)
    user_id = user_id_from_request(request)
    return tenant_id, user_id


# ----------------------------------------------------------------------
# Plan de cuentas
# ----------------------------------------------------------------------


class PlanCuentasSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlanCuentas
        fields = [
            "id",
            "codigo",
            "nombre",
            "naturaleza",
            "nivel",
            "padre",
            "es_imputable",
            "activo",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate_padre(self, padre):
        if padre is None:
            return padre
        tenant_id, _ = _tenant_and_user(self.context)
        if padre.tenant_id != tenant_id:
            raise serializers.ValidationError("La cuenta padre pertenece a otro tenant.")
        return padre

    def create(self, validated_data):
        tenant_id, user_id = _tenant_and_user(self.context)
        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = user_id
        validated_data["updated_by"] = user_id
        return super().create(validated_data)

    def update(self, instance, validated_data):
        _, user_id = _tenant_and_user(self.context)
        validated_data["updated_by"] = user_id
        return super().update(instance, validated_data)


# ----------------------------------------------------------------------
# Tipo de comprobante
# ----------------------------------------------------------------------


class TipoComprobanteSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoComprobante
        fields = [
            "id",
            "codigo",
            "nombre",
            "consecutivo_actual",
            "activo",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "consecutivo_actual", "created_at", "updated_at"]

    def create(self, validated_data):
        tenant_id, user_id = _tenant_and_user(self.context)
        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = user_id
        validated_data["updated_by"] = user_id
        return super().create(validated_data)

    def update(self, instance, validated_data):
        _, user_id = _tenant_and_user(self.context)
        validated_data["updated_by"] = user_id
        return super().update(instance, validated_data)


# ----------------------------------------------------------------------
# Período
# ----------------------------------------------------------------------


class PeriodoContableSerializer(serializers.ModelSerializer):
    class Meta:
        model = PeriodoContable
        fields = [
            "id",
            "vigencia",
            "mes",
            "estado",
            "fecha_apertura",
            "fecha_cierre",
            "cerrado_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "estado",
            "fecha_cierre",
            "cerrado_by",
            "created_at",
            "updated_at",
        ]

    def validate_mes(self, mes):
        if mes < 1 or mes > 12:
            raise serializers.ValidationError("`mes` debe estar entre 1 y 12.")
        return mes

    def create(self, validated_data):
        tenant_id, user_id = _tenant_and_user(self.context)
        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = user_id
        validated_data["updated_by"] = user_id
        validated_data.setdefault("fecha_apertura", timezone.localdate())
        return super().create(validated_data)


# ----------------------------------------------------------------------
# Configuración (singleton por tenant)
# ----------------------------------------------------------------------


class ConfiguracionContableSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConfiguracionContable
        fields = [
            "id",
            "cuenta_caja",
            "cuenta_banco",
            "cuenta_gasto_general",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def _validar_cuenta_tenant(self, cuenta, tenant_id, label):
        if cuenta is None:
            return
        if cuenta.tenant_id != tenant_id:
            raise serializers.ValidationError({label: "La cuenta pertenece a otro tenant."})

    def validate(self, attrs):
        tenant_id, _ = _tenant_and_user(self.context)
        for label in ("cuenta_caja", "cuenta_banco", "cuenta_gasto_general"):
            self._validar_cuenta_tenant(attrs.get(label), tenant_id, label)
        return attrs

    def create(self, validated_data):
        tenant_id, user_id = _tenant_and_user(self.context)
        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = user_id
        validated_data["updated_by"] = user_id
        return super().create(validated_data)

    def update(self, instance, validated_data):
        _, user_id = _tenant_and_user(self.context)
        validated_data["updated_by"] = user_id
        return super().update(instance, validated_data)


# ----------------------------------------------------------------------
# Asientos + Comprobante
# ----------------------------------------------------------------------


class AsientoContableSerializer(serializers.ModelSerializer):
    class Meta:
        model = AsientoContable
        fields = [
            "id",
            "cuenta",
            "debito",
            "credito",
            "detalle",
            "tercero_id",
            "centro_costo_id",
            "orden",
        ]
        read_only_fields = ["id"]


class ComprobanteContableSerializer(serializers.ModelSerializer):
    asientos = AsientoContableSerializer(many=True)
    total_debito = serializers.SerializerMethodField()
    total_credito = serializers.SerializerMethodField()

    class Meta:
        model = ComprobanteContable
        fields = [
            "id",
            "tipo",
            "numero",
            "fecha",
            "vigencia",
            "mes",
            "periodo",
            "concepto",
            "estado",
            "origen_referencia",
            "origen_id",
            "contabilizado_at",
            "contabilizado_by",
            "anulado_at",
            "anulado_by",
            "motivo_anulacion",
            "asientos",
            "total_debito",
            "total_credito",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "numero",
            "estado",
            "contabilizado_at",
            "contabilizado_by",
            "anulado_at",
            "anulado_by",
            "motivo_anulacion",
            "created_at",
            "updated_at",
        ]

    def get_total_debito(self, obj):
        return f"{obj.total_debito():.2f}"

    def get_total_credito(self, obj):
        return f"{obj.total_credito():.2f}"

    # ---- Validaciones ----

    def _validar_tenant_fk(self, instance, tenant_id, label):
        if instance is None:
            return
        if instance.tenant_id != tenant_id:
            raise serializers.ValidationError({label: "Pertenece a otro tenant."})

    def validate(self, attrs):
        tenant_id, _ = _tenant_and_user(self.context)

        tipo = attrs.get("tipo") or getattr(self.instance, "tipo", None)
        periodo = attrs.get("periodo") or getattr(self.instance, "periodo", None)
        self._validar_tenant_fk(tipo, tenant_id, "tipo")
        self._validar_tenant_fk(periodo, tenant_id, "periodo")

        if periodo is not None:
            validar_periodo_abierto(periodo)
            mes = attrs.get("mes", getattr(self.instance, "mes", None))
            vigencia = attrs.get("vigencia", getattr(self.instance, "vigencia", None))
            if mes and vigencia and (periodo.mes != mes or periodo.vigencia != vigencia):
                raise serializers.ValidationError(
                    "El período no coincide con vigencia/mes del comprobante."
                )

        origen_referencia = attrs.get(
            "origen_referencia",
            getattr(self.instance, "origen_referencia", OrigenReferencia.MANUAL),
        )
        origen_id = attrs.get(
            "origen_id", getattr(self.instance, "origen_id", "") or ""
        )
        validar_referencia_externa(origen_referencia, origen_id)

        asientos = attrs.get("asientos")
        if asientos is not None:
            self._validar_asientos(asientos, tenant_id)
        return attrs

    def _validar_asientos(self, asientos, tenant_id):
        if not asientos:
            raise serializers.ValidationError({"asientos": "Lista vacía."})
        for a in asientos:
            validar_asiento_valores(a.get("debito") or ZERO, a.get("credito") or ZERO)
            cuenta = a.get("cuenta")
            if cuenta is None:
                raise serializers.ValidationError({"asientos": "Cada asiento requiere `cuenta`."})
            if cuenta.tenant_id != tenant_id:
                raise serializers.ValidationError(
                    {"asientos": f"La cuenta {cuenta.codigo} pertenece a otro tenant."}
                )
            validar_cuenta_imputable(cuenta)
        validar_partida_doble(asientos)

    # ---- Persistencia ----

    @transaction.atomic
    def create(self, validated_data):
        tenant_id, user_id = _tenant_and_user(self.context)
        asientos_data = validated_data.pop("asientos", [])

        tipo = TipoComprobante.objects.select_for_update().get(
            pk=validated_data["tipo"].pk
        )
        tipo.consecutivo_actual = (tipo.consecutivo_actual or 0) + 1
        tipo.save(update_fields=["consecutivo_actual", "updated_at"])

        validated_data["tenant_id"] = tenant_id
        validated_data["created_by"] = user_id
        validated_data["updated_by"] = user_id
        validated_data["numero"] = tipo.consecutivo_actual

        comprobante = ComprobanteContable.objects.create(**validated_data)
        for idx, a in enumerate(asientos_data):
            AsientoContable.objects.create(
                comprobante=comprobante,
                tenant_id=tenant_id,
                cuenta=a["cuenta"],
                debito=a.get("debito") or ZERO,
                credito=a.get("credito") or ZERO,
                detalle=a.get("detalle", ""),
                tercero_id=a.get("tercero_id"),
                centro_costo_id=a.get("centro_costo_id"),
                orden=a.get("orden", idx),
            )
        return comprobante

    @transaction.atomic
    def update(self, instance, validated_data):
        _, user_id = _tenant_and_user(self.context)
        validar_comprobante_editable(instance.estado)
        asientos_data = validated_data.pop("asientos", None)

        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.updated_by = user_id
        instance.save()

        if asientos_data is not None:
            tenant_id, _ = _tenant_and_user(self.context)
            instance.asientos.all().delete()
            for idx, a in enumerate(asientos_data):
                AsientoContable.objects.create(
                    comprobante=instance,
                    tenant_id=tenant_id,
                    cuenta=a["cuenta"],
                    debito=a.get("debito") or ZERO,
                    credito=a.get("credito") or ZERO,
                    detalle=a.get("detalle", ""),
                    tercero_id=a.get("tercero_id"),
                    centro_costo_id=a.get("centro_costo_id"),
                    orden=a.get("orden", idx),
                )
        return instance


class ContabilizarSerializer(serializers.Serializer):
    """Body opcional para POST /comprobantes/{id}/contabilizar/."""

    confirmar = serializers.BooleanField(default=True)


class AnularSerializer(serializers.Serializer):
    motivo = serializers.CharField(max_length=500)
