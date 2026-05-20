from __future__ import annotations

import base64

from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.response import Response

from common.tenant import tenant_id_from_request, user_id_from_request
from common.viewsets import TenantOwnedViewSet
from contratos.models import Contrato
from contratos.serializers import (
    ContratoSerializer, CrearContratoDesdeRPSerializer,
)
from procurement.models import DocumentoContractual
from procurement.use_cases import (
    crear_contrato_desde_rp,
    generar_documento,
    registrar_documento,
)


class _GenerarDocumentoSerializer(serializers.Serializer):
    tipo_documento = serializers.CharField(max_length=80)
    template_source = serializers.CharField()
    contexto = serializers.DictField()
    formato = serializers.ChoiceField(choices=["PDF", "DOCX"], default="PDF")


class _RegistrarDocumentoSerializer(serializers.Serializer):
    tipo_documento = serializers.CharField(max_length=80)
    contenido_base64 = serializers.CharField()
    archivo_url = serializers.CharField(required=False, allow_blank=True, default="")
    metadata = serializers.DictField(required=False, default=dict)


class ContratoViewSet(TenantOwnedViewSet):
    queryset = Contrato.objects.select_related("proceso").all()
    serializer_class = ContratoSerializer
    filterset_fields = ["estado", "contratista_id", "proceso"]

    @action(detail=False, methods=["post"], url_path="crear_desde_rp")
    def crear_desde_rp(self, request):
        ser = CrearContratoDesdeRPSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        contrato = crear_contrato_desde_rp(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            **ser.validated_data,
        )
        return Response(ContratoSerializer(contrato).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="documentos")
    def documentos(self, request, pk=None):
        contrato: Contrato = self.get_object()
        qs = DocumentoContractual.objects.filter(contrato=contrato).order_by(
            "tipo_documento", "-version",
        )
        data = [
            {"id": str(d.id), "tipo": d.tipo_documento, "version": d.version,
             "sha256": d.sha256, "archivo_url": d.archivo_url}
            for d in qs
        ]
        return Response(data)

    @action(detail=True, methods=["post"], url_path="generar_documento")
    def generar_documento(self, request, pk=None):
        contrato: Contrato = self.get_object()
        ser = _GenerarDocumentoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        doc = generar_documento(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            contrato=contrato,
            tipo_documento=ser.validated_data["tipo_documento"],
            template_source=ser.validated_data["template_source"],
            contexto=ser.validated_data["contexto"],
            formato=ser.validated_data["formato"],
        )
        return Response(
            {"id": str(doc.id), "tipo": doc.tipo_documento, "version": doc.version,
             "sha256": doc.sha256},
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="registrar_documento")
    def registrar_documento(self, request, pk=None):
        contrato: Contrato = self.get_object()
        ser = _RegistrarDocumentoSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            contenido = base64.b64decode(
                ser.validated_data["contenido_base64"], validate=True,
            )
        except (ValueError, base64.binascii.Error) as exc:
            return Response({"contenido_base64": f"Base64 inválido: {exc}"},
                              status=status.HTTP_400_BAD_REQUEST)
        doc = registrar_documento(
            tenant_id=tenant_id_from_request(request),
            user_id=user_id_from_request(request),
            contrato=contrato,
            tipo_documento=ser.validated_data["tipo_documento"],
            contenido_bytes=contenido,
            archivo_url=ser.validated_data.get("archivo_url", ""),
            metadata=ser.validated_data.get("metadata") or {},
        )
        return Response(
            {"id": str(doc.id), "tipo": doc.tipo_documento, "version": doc.version,
             "sha256": doc.sha256},
            status=status.HTTP_201_CREATED,
        )

