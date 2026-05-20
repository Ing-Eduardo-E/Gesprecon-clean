"""Serializers de libros contables (read-only)."""

from __future__ import annotations

from rest_framework import serializers

from .models import (
    LibroAuxiliarBancos,
    LibroAuxiliarCaja,
    LibroDiario,
    LibroMayor,
)


class LibroDiarioSerializer(serializers.ModelSerializer):
    cuenta_codigo = serializers.CharField(source="cuenta.codigo", read_only=True)
    cuenta_nombre = serializers.CharField(source="cuenta.nombre", read_only=True)
    comprobante_numero = serializers.IntegerField(
        source="comprobante.numero", read_only=True
    )
    tipo_comprobante = serializers.CharField(
        source="comprobante.tipo.codigo", read_only=True
    )

    class Meta:
        model = LibroDiario
        fields = [
            "id",
            "comprobante",
            "comprobante_numero",
            "tipo_comprobante",
            "asiento",
            "cuenta",
            "cuenta_codigo",
            "cuenta_nombre",
            "fecha",
            "vigencia",
            "mes",
            "debito",
            "credito",
            "detalle",
            "tercero_id",
            "centro_costo_id",
            "tipo_movimiento",
            "orden",
            "created_at",
        ]
        read_only_fields = fields


class LibroMayorSerializer(serializers.ModelSerializer):
    cuenta_codigo = serializers.CharField(source="cuenta.codigo", read_only=True)
    cuenta_nombre = serializers.CharField(source="cuenta.nombre", read_only=True)

    class Meta:
        model = LibroMayor
        fields = [
            "id",
            "cuenta",
            "cuenta_codigo",
            "cuenta_nombre",
            "vigencia",
            "mes",
            "debitos",
            "creditos",
            "saldo",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class _BaseAuxSerializer(serializers.ModelSerializer):
    cuenta_codigo = serializers.CharField(source="cuenta.codigo", read_only=True)
    cuenta_nombre = serializers.CharField(source="cuenta.nombre", read_only=True)
    comprobante_numero = serializers.IntegerField(
        source="comprobante.numero", read_only=True
    )

    class Meta:
        fields = [
            "id",
            "cuenta",
            "cuenta_codigo",
            "cuenta_nombre",
            "comprobante",
            "comprobante_numero",
            "asiento",
            "fecha",
            "vigencia",
            "mes",
            "debito",
            "credito",
            "detalle",
            "tercero_id",
            "tipo_movimiento",
            "created_at",
        ]
        read_only_fields = fields


class LibroAuxiliarBancosSerializer(_BaseAuxSerializer):
    class Meta(_BaseAuxSerializer.Meta):
        model = LibroAuxiliarBancos


class LibroAuxiliarCajaSerializer(_BaseAuxSerializer):
    class Meta(_BaseAuxSerializer.Meta):
        model = LibroAuxiliarCaja
