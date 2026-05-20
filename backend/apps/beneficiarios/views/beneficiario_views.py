"""
Views para el módulo de Beneficiarios
"""

from datetime import datetime
from typing import Any

from django.db.models import QuerySet
from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from apps.beneficiarios.application.use_cases import (
    validar_cambio_tipo,
    verificar_relaciones,
)
from apps.beneficiarios.domain.services.eventos import (
    diff_observables,
    emitir_activado,
    emitir_actualizado,
    emitir_creado,
    emitir_eliminado,
    emitir_importacion_masiva,
    emitir_inactivado,
    snapshot_observables,
)
from apps.beneficiarios.domain.services.excel import (
    ExcelImportError,
    build_template_workbook,
    export_beneficiarios_workbook,
    importar_beneficiarios_xlsx,
)
from apps.beneficiarios.domain.services.sync_nomina import (
    CAMPOS_SINCRONIZABLES,
    sincronizar_empleado_si_existe,
)
from apps.beneficiarios.models import (
    Beneficiario,
    EstadoBeneficiario,
)
from apps.beneficiarios.presentation.api.filters import BeneficiarioFilter
from apps.beneficiarios.presentation.api.pagination import BeneficiariosPagination
from apps.beneficiarios.serializers import (
    BeneficiarioCreateUpdateSerializer,
    BeneficiarioDetailSerializer,
    BeneficiarioListSerializer,
)


class BeneficiarioViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión completa de Beneficiarios.

    F3.6.2 — incorpora:
      • ``BeneficiarioFilter`` (django-filter) con filtros avanzados
        (ciudad, departamento, rango de fechas, banco, responsable).
      • ``BeneficiariosPagination`` con ``page_size`` configurable (1..1000).
      • ``destroy()`` con verificación transversal vía
        ``verificar_relaciones`` (nómina, presupuesto, contabilidad,
        contratación, deudores, comercial, configuración, viáticos).

    NO cambia endpoints, nombres de campos ni payloads para mantener
    compatibilidad con el frontend.
    """

    permission_classes = [IsAuthenticated]
    pagination_class = BeneficiariosPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = BeneficiarioFilter
    search_fields = [
        "primer_nombre",
        "primer_apellido",
        "segundo_nombre",
        "segundo_apellido",
        "razon_social",
        "numero_identificacion",
        "email",
        "direccion",
    ]
    ordering_fields = ["primer_apellido", "razon_social", "created_at", "updated_at"]
    ordering = ["primer_apellido", "primer_nombre"]

    def get_queryset(self) -> QuerySet[Beneficiario]:  # type: ignore[override]
        """
        Filtrar beneficiarios por empresa del usuario autenticado (multi-tenant).

        Se mantiene compatibilidad con los parámetros legacy ``?estado=`` y
        ``?solo_responsables=true`` (también disponibles vía FilterSet:
        ``?estado=`` y ``?responsable=true``).
        """
        user = self.request.user

        # Type cast para acceder a atributos personalizados
        if not user or not hasattr(user, "empresa") or not user.empresa:  # type: ignore
            return Beneficiario.objects.none()

        queryset = Beneficiario.objects.filter(empresa=user.empresa)  # type: ignore

        # Compatibilidad legacy con el frontend actual
        request = self.request
        if isinstance(request, Request):
            estado = request.query_params.get("estado", None)
            solo_responsables = request.query_params.get("solo_responsables", None)
        else:
            estado = request.GET.get("estado", None)  # type: ignore
            solo_responsables = request.GET.get("solo_responsables", None)  # type: ignore

        if estado:
            queryset = queryset.filter(estado=estado)

        if solo_responsables and solo_responsables.lower() == "true":
            queryset = queryset.filter(
                estado=EstadoBeneficiario.ACTIVO, tipo_beneficiario="EMPLEADO"
            )

        # Optimización N+1: el serializer accede a empresa.nombre, banco,
        # y empleado_nomina (OneToOne) en `en_nomina` / `empleado_id`.
        return queryset.select_related("empresa", "empleado_nomina", "banco")

    def get_serializer_class(self) -> type[Any]:
        """
        Seleccionar serializer según la acción
        """
        if self.action == "list":
            return BeneficiarioListSerializer
        elif self.action in ["create", "update", "partial_update"]:
            return BeneficiarioCreateUpdateSerializer
        else:
            return BeneficiarioDetailSerializer

    def perform_create(self, serializer: Any) -> None:
        """
        Asignar empresa del usuario al crear beneficiario y emitir evento
        ``beneficiarios.creado.v1`` al outbox (F3.6.5).
        """
        user = self.request.user
        created_by = ""

        # Obtener nombre completo del usuario de forma segura
        if hasattr(user, "get_full_name") and callable(user.get_full_name):  # type: ignore
            created_by = user.get_full_name()  # type: ignore

        if not created_by and hasattr(user, "email"):
            created_by = user.email  # type: ignore

        serializer.save(
            empresa=user.empresa,  # type: ignore
            created_by=created_by,
        )
        emitir_creado(serializer.instance)

    def perform_update(self, serializer: Any) -> None:
        """
        Registrar quién actualizó el beneficiario
        """
        user = self.request.user
        updated_by = ""

        # Obtener nombre completo del usuario de forma segura
        if hasattr(user, "get_full_name") and callable(user.get_full_name):  # type: ignore
            updated_by = user.get_full_name()  # type: ignore

        if not updated_by and hasattr(user, "email"):
            updated_by = user.email  # type: ignore

        serializer.save(updated_by=updated_by)

    def _bloqueo_cambio_tipo(self, request) -> Response | None:
        """
        F3.6.3 Bloque C — Si la solicitud cambia ``tipo_beneficiario``
        verifica que el nuevo valor sea compatible con los vínculos
        activos en otros módulos. Devuelve ``Response(400)`` con el
        diagnóstico cuando hay bloqueo; ``None`` cuando se puede seguir.
        """
        nuevo_tipo = request.data.get("tipo_beneficiario") if hasattr(request, "data") else None
        if not nuevo_tipo:
            return None
        beneficiario = self.get_object()
        diagnostico = validar_cambio_tipo(beneficiario, nuevo_tipo)
        if diagnostico is None:
            return None
        return Response(diagnostico, status=status.HTTP_400_BAD_REQUEST)

    def _snapshot_sincronizables(self, beneficiario) -> dict:
        """Snapshot de los campos sincronizables — para detectar cambios."""
        return {campo: getattr(beneficiario, campo, None) for campo in CAMPOS_SINCRONIZABLES}

    def _sincronizar_post_update(self, beneficiario, snapshot: dict) -> None:
        """
        F3.6.3 Bloque D — Replica los campos sincronizables al Empleado
        de nómina vinculado, solo si efectivamente cambiaron.
        """
        beneficiario.refresh_from_db()
        cambiados = [
            campo
            for campo in CAMPOS_SINCRONIZABLES
            if getattr(beneficiario, campo, None) != snapshot.get(campo)
        ]
        if not cambiados:
            return
        sincronizar_empleado_si_existe(beneficiario, campos_cambiados=cambiados)

    def _emitir_actualizado_si_cambios(self, beneficiario, snap_observable: dict) -> None:
        """
        F3.6.5 — Tras un update, compara snapshot vs estado actual y emite
        ``beneficiarios.actualizado.v1`` solo si hay cambios reales.
        """
        actual = snapshot_observables(beneficiario)
        cambios = diff_observables(snap_observable, actual)
        if cambios:
            emitir_actualizado(beneficiario, cambios)

    def update(self, request, *args, **kwargs):
        bloqueo = self._bloqueo_cambio_tipo(request)
        if bloqueo is not None:
            return bloqueo
        instance = self.get_object()
        snap_sync = self._snapshot_sincronizables(instance)
        snap_obs = snapshot_observables(instance)
        response = super().update(request, *args, **kwargs)
        if response.status_code in (status.HTTP_200_OK, status.HTTP_201_CREATED):
            actualizado = self.get_object()
            self._sincronizar_post_update(actualizado, snap_sync)
            self._emitir_actualizado_si_cambios(actualizado, snap_obs)
        return response

    def partial_update(self, request, *args, **kwargs):
        # DRF default partial_update delega a self.update(partial=True); para
        # evitar duplicar la lógica (bloqueo de tipo, snapshots, emisión de
        # eventos, sincronización con nómina) reusamos directamente update().
        kwargs["partial"] = True
        return self.update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        """
        Eliminar beneficiario solo si NO está en uso en ningún módulo.

        F3.6.2 — la verificación se delega a
        ``apps.beneficiarios.application.use_cases.verificar_relaciones``,
        que inspecciona dinámicamente todas las FK / OneToOne entrantes
        (nómina, presupuesto, contabilidad, contratación, deudores,
        comercial, configuración, viáticos, …) sin requerir mantener una
        lista hardcodeada.

        Devuelve HTTP 400 con ``{error, detalle, relaciones}`` cuando hay
        bloqueos. Si no, ejecuta el borrado real y captura cualquier
        ``ProtectedError`` residual por seguridad.
        """
        from django.db.models import ProtectedError

        beneficiario = self.get_object()
        nombre = (
            beneficiario.nombre_completo
            or beneficiario.numero_identificacion
            or f"ID {beneficiario.pk}"
        )

        relaciones = verificar_relaciones(beneficiario)
        if relaciones:
            return Response(
                {
                    "error": f'No se puede eliminar a "{nombre}"',
                    "detalle": (
                        "El beneficiario tiene registros activos en otros "
                        "módulos del sistema. Primero debe anular, reasignar "
                        "o eliminar dichos registros."
                    ),
                    "relaciones": relaciones,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        snap_delete = {
            "beneficiario_id": beneficiario.pk,
            "tenant_id": getattr(beneficiario, "tenant_id", None),
            "tipo_beneficiario": beneficiario.tipo_beneficiario,
            "numero_identificacion": beneficiario.numero_identificacion,
            "nombre_completo": beneficiario.nombre_completo,
        }

        try:
            response = super().destroy(request, *args, **kwargs)
        except ProtectedError as e:
            modelos_bloqueantes = sorted(
                {obj.__class__.__name__ for obj in list(e.protected_objects)[:20]}
            )
            return Response(
                {
                    "error": f'No se puede eliminar a "{nombre}"',
                    "detalle": "Existen registros vinculados que impiden la eliminación.",
                    "modelos": modelos_bloqueantes,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        # Emisión post-borrado (on_commit garantiza que no se publica si
        # la transacción del delete hace rollback).
        emitir_eliminado(snap_delete)
        return response

    @action(detail=True, methods=["post"])
    def activar(self, request, pk=None):
        """
        Activar un beneficiario inactivo (emite ``beneficiarios.activado.v1``).
        """
        beneficiario = self.get_object()
        estado_previo = beneficiario.estado
        beneficiario.estado = EstadoBeneficiario.ACTIVO
        beneficiario.updated_by = request.user.get_full_name() or request.user.email
        beneficiario.save()
        if estado_previo != EstadoBeneficiario.ACTIVO:
            emitir_activado(beneficiario)

        serializer = self.get_serializer(beneficiario)
        return Response(serializer.data)

    @action(detail=True, methods=["post"])
    def inactivar(self, request, pk=None):
        """
        Inactivar un beneficiario (emite ``beneficiarios.inactivado.v1``).
        """
        beneficiario = self.get_object()
        estado_previo = beneficiario.estado
        beneficiario.estado = EstadoBeneficiario.INACTIVO
        beneficiario.updated_by = request.user.get_full_name() or request.user.email
        beneficiario.save()
        if estado_previo != EstadoBeneficiario.INACTIVO:
            emitir_inactivado(beneficiario)

        serializer = self.get_serializer(beneficiario)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def activos(self, request):
        """
        Listar solo beneficiarios activos
        """
        queryset = self.get_queryset().filter(estado=EstadoBeneficiario.ACTIVO)
        serializer = BeneficiarioListSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def responsables(self, request):
        """
        Listar beneficiarios que pueden ser responsables de documentos.
        Incluye: Empleados y Contratistas.
        """
        queryset = self.get_queryset().filter(
            estado=EstadoBeneficiario.ACTIVO, tipo_beneficiario__in=["EMPLEADO", "CONTRATISTA"]
        )
        serializer = BeneficiarioListSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def descargar_plantilla(self, request: Request) -> HttpResponse:
        """
        F3.6.4 — Plantilla Excel profesional (3 hojas + validaciones).

        Delegada a ``apps.beneficiarios.domain.services.excel.template``.
        """
        wb = build_template_workbook()
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = (
            f"attachment; filename=plantilla_beneficiarios_{datetime.now().strftime('%Y%m%d')}.xlsx"
        )
        wb.save(response)
        return response

    @action(detail=False, methods=["post"])
    def importar_excel(self, request: Request) -> Response:  # type: ignore
        """
        F3.6.4 — Importación profesional con validación fila por fila,
        normalización automática y rollback atómico.

        Query params:
        - ``strict=true`` (default): rollback total si cualquier fila falla.
        - ``strict=false``: omite filas con error y persiste las válidas.
        """
        if not hasattr(request, "FILES") or "file" not in request.FILES:  # type: ignore
            return Response(
                {"error": "No se proporcionó archivo"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        archivo = request.FILES.get("file")  # type: ignore
        if not archivo:
            return Response(
                {"error": "No se proporcionó archivo"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user
        created_by = ""
        if hasattr(user, "get_full_name") and callable(user.get_full_name):  # type: ignore
            created_by = user.get_full_name()  # type: ignore
        if not created_by and hasattr(user, "email"):
            created_by = user.email  # type: ignore

        strict_param = request.query_params.get("strict", "true").lower()
        strict_atomic = strict_param not in ("false", "0", "no")

        try:
            reporte = importar_beneficiarios_xlsx(
                file_obj=archivo,
                empresa=user.empresa,  # type: ignore
                request=request,
                created_by=created_by,
                strict_atomic=strict_atomic,
            )
        except ExcelImportError as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        emitir_importacion_masiva(
            tenant_id=getattr(user.empresa, "pk", None),  # type: ignore
            reporte=reporte,
        )
        return Response(reporte, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"], url_path="exportar")
    def exportar_excel(self, request: Request) -> HttpResponse:
        """
        F3.6.4 — Exporta beneficiarios filtrados a Excel profesional.

        Query params especiales (además de los filtros estándar):
        - ``solo=responsables`` exporta sólo EMPLEADOS+CONTRATISTAS activos.
        - ``solo=activos``       exporta sólo ACTIVOS.
        """
        queryset = self.filter_queryset(self.get_queryset())
        solo = request.query_params.get("solo", "").lower()
        if solo == "responsables":
            queryset = queryset.filter(
                estado=EstadoBeneficiario.ACTIVO,
                tipo_beneficiario__in=["EMPLEADO", "CONTRATISTA"],
            )
        elif solo == "activos":
            queryset = queryset.filter(estado=EstadoBeneficiario.ACTIVO)

        wb = export_beneficiarios_workbook(queryset)
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        sufijo = solo or "todos"
        response["Content-Disposition"] = (
            f"attachment; filename=beneficiarios_{sufijo}_{datetime.now().strftime('%Y%m%d')}.xlsx"
        )
        wb.save(response)
        return response
