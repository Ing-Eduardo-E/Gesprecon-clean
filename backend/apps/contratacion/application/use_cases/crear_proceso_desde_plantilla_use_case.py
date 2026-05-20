"""
Use Case: Crear Proceso de Contratación desde Plantilla

Permite pre-llenar el asistente precontractual con los datos de una PlantillaProcesoModel
guardada, facilitando la contratación recurrente (ej: contador trimestral).

Seguridad:
- Valida que la plantilla pertenezca a la empresa del usuario.
- Valida que el CDP pertenezca a la empresa del usuario.
- Delega la creación real al CrearProcesoDesdeCDPUseCase.
"""
from django.core.exceptions import ValidationError, PermissionDenied

from apps.contratacion.infrastructure.models.plantilla_proceso_model import PlantillaProcesoModel
from apps.presupuestal.infrastructure.models.cdp.cdp_model import CertificadoDisponibilidadPresupuestal

from .crear_proceso_desde_cdp_use_case import CrearProcesoDesdeCDPUseCase


class CrearProcesoDesdePlantillaUseCase:
    """
    Crea un proceso de contratación usando una plantilla guardada.

    Flujo:
    1. Validar que plantilla y CDP pertenezcan a la empresa del usuario.
    2. Construir datos_proceso y datos_estudio desde la plantilla.
    3. Aplicar overrides opcionales (el usuario puede personalizar antes de guardar).
    4. Delegar al CrearProcesoDesdeCDPUseCase.
    """

    def execute(
        self,
        plantilla_id: int,
        cdp_id: int,
        empresa_id: int,
        usuario_id: int,
        overrides: dict | None = None,
        generar_documentos: bool = True,
    ) -> dict:
        """
        Ejecuta la creación del proceso desde plantilla.

        Args:
            plantilla_id: ID de la PlantillaProcesoModel.
            cdp_id: ID del CDP que respaldará el proceso.
            empresa_id: ID de la empresa del usuario (multi-tenant).
            usuario_id: ID del usuario que inicia el proceso.
            overrides: Dict con campos que el usuario quiere personalizar,
                       sobreescribe los valores de la plantilla.
                       Claves posibles:
                         - datos_proceso: {tipo_contratacion, modalidad_seleccion, descripcion}
                         - datos_estudio: {justificacion_tecnica, justificacion_legal, ...}
            generar_documentos: Si True, genera los documentos automáticamente.

        Returns:
            dict con 'proceso', 'estudio', 'cdp', 'documentos'.

        Raises:
            ValidationError: Si la plantilla no existe, el CDP no es válido, etc.
            PermissionDenied: Si la plantilla o el CDP no pertenecen a la empresa.
        """
        overrides = overrides or {}

        # ── 1. Cargar y validar la plantilla ─────────────────────────────────
        try:
            plantilla = PlantillaProcesoModel.objects.select_related('empresa').get(
                id=plantilla_id
            )
        except PlantillaProcesoModel.DoesNotExist:
            raise ValidationError(f"Plantilla #{plantilla_id} no encontrada.")

        if plantilla.empresa_id != empresa_id:
            raise PermissionDenied(
                "No tiene permiso para usar esta plantilla. "
                "La plantilla no pertenece a su empresa."
            )

        if not plantilla.activa:
            raise ValidationError(
                f"La plantilla '{plantilla.nombre}' está inactiva y no puede usarse."
            )

        # ── 2. Construir datos desde la plantilla ─────────────────────────────
        datos_proceso_base = {
            'tipo_contratacion': plantilla.tipo_contratacion,
            'modalidad_seleccion': plantilla.modalidad_seleccion,
            'descripcion': plantilla.objeto_template,
        }

        datos_estudio_base = {
            'justificacion': plantilla.justificacion_template,
            'justificacion_tecnica': plantilla.justificacion_tecnica_template,
            'justificacion_legal': plantilla.justificacion_legal_template,
            'justificacion_economica': plantilla.justificacion_economica_template,
            'obligaciones_contratista': plantilla.obligaciones_contratista,
            'obligaciones_contratante': plantilla.obligaciones_contratante,
            'plazo_dias': plantilla.plazo_dias,
            'forma_pago': plantilla.forma_pago,
        }

        # ── 3. Aplicar overrides del usuario ──────────────────────────────────
        datos_proceso = {**datos_proceso_base, **overrides.get('datos_proceso', {})}
        datos_estudio = {**datos_estudio_base, **overrides.get('datos_estudio', {})}

        # ── 4. Delegar al use case existente ──────────────────────────────────
        use_case = CrearProcesoDesdeCDPUseCase()
        resultado = use_case.execute(
            cdp_id=cdp_id,
            empresa_id=empresa_id,
            usuario_id=usuario_id,
            datos_proceso=datos_proceso,
            datos_estudio=datos_estudio,
            generar_documentos=generar_documentos,
        )

        # Anotar la plantilla utilizada en los metadatos del resultado
        resultado['plantilla_utilizada'] = {
            'id': plantilla.id,
            'nombre': plantilla.nombre,
        }

        return resultado
