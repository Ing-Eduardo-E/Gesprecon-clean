"""
Use Case: Clonar Proceso de Contratación

Permite crear un nuevo proceso copiando los datos de configuración de un proceso
anterior (tipo, modalidad, objeto, obligaciones, plazo, forma de pago), útil para
contratos recurrentes donde solo cambia el CDP de respaldo.

Seguridad:
- Valida que el proceso base pertenezca a la empresa del usuario.
- Valida que el CDP pertenezca a la empresa del usuario.
- El nuevo proceso es independiente del original (no herencia, solo copia de datos).
"""
from django.core.exceptions import ValidationError, PermissionDenied

from apps.contratacion.infrastructure.models import ProcesoContratacionModel
from apps.contratacion.infrastructure.models import EstudioPrevioModel

from .crear_proceso_desde_cdp_use_case import CrearProcesoDesdeCDPUseCase


class ClonarProcesoUseCase:
    """
    Clona un proceso de contratación existente sobre un nuevo CDP.

    Copia desde el proceso base:
    - tipo_contratacion, modalidad_seleccion, objeto_contrato
    - Si tiene estudio previo: justificación, especificaciones, obligaciones,
      plazo, forma de pago.

    Los datos clonados pueden personalizarse via 'overrides'.
    """

    def execute(
        self,
        proceso_base_id: int,
        cdp_id: int,
        empresa_id: int,
        usuario_id: int,
        overrides: dict | None = None,
        generar_documentos: bool = True,
    ) -> dict:
        """
        Ejecuta la clonación del proceso.

        Args:
            proceso_base_id: ID del ProcesoContratacionModel a clonar.
            cdp_id: ID del nuevo CDP que respaldará el proceso clonado.
            empresa_id: ID de la empresa del usuario (multi-tenant).
            usuario_id: ID del usuario que inicia el proceso.
            overrides: Dict con campos que sobreescriben los del proceso base.
                       Estructura: {datos_proceso: {...}, datos_estudio: {...}}
            generar_documentos: Si True, genera documentos automáticamente.

        Returns:
            dict con 'proceso', 'estudio', 'cdp', 'documentos',
            'proceso_base' (info del proceso clonado).

        Raises:
            ValidationError: Si el proceso base no existe o tiene datos incompletos.
            PermissionDenied: Si el proceso base o CDP no pertenecen a la empresa.
        """
        overrides = overrides or {}

        # ── 1. Cargar y validar el proceso base ───────────────────────────────
        try:
            proceso_base = ProcesoContratacionModel.objects.select_related(
                'empresa'
            ).prefetch_related(
                'estudios_previos'
            ).get(id=proceso_base_id)
        except ProcesoContratacionModel.DoesNotExist:
            raise ValidationError(
                f"Proceso de contratación #{proceso_base_id} no encontrado."
            )

        if proceso_base.empresa_id != empresa_id:
            raise PermissionDenied(
                "No tiene permiso para clonar este proceso. "
                "El proceso no pertenece a su empresa."
            )

        # ── 2. Extraer datos del proceso base ─────────────────────────────────
        datos_proceso_base = {
            'tipo_contratacion': getattr(proceso_base, 'tipo_contratacion', ''),
            'modalidad_seleccion': getattr(proceso_base, 'modalidad_seleccion', ''),
            'descripcion': getattr(proceso_base, 'objeto_contrato', '') or getattr(proceso_base, 'descripcion', ''),
        }

        datos_estudio_base = {}
        estudio_previo = proceso_base.estudios_previos.first()
        if estudio_previo:
            datos_estudio_base = {
                'justificacion': getattr(estudio_previo, 'justificacion', ''),
                'justificacion_tecnica': getattr(estudio_previo, 'justificacion_tecnica', ''),
                'justificacion_legal': getattr(estudio_previo, 'justificacion_legal', ''),
                'justificacion_economica': getattr(estudio_previo, 'justificacion_economica', ''),
                'especificaciones_tecnicas': getattr(estudio_previo, 'especificaciones_tecnicas', ''),
                'criterios_evaluacion': getattr(estudio_previo, 'criterios_evaluacion', ''),
                'obligaciones_contratista': getattr(estudio_previo, 'obligaciones_contratista', ''),
                'obligaciones_contratante': getattr(estudio_previo, 'obligaciones_contratante', ''),
                'forma_pago': getattr(estudio_previo, 'forma_pago', ''),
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

        # Anotar el proceso base en los metadatos del resultado
        resultado['proceso_base'] = {
            'id': proceso_base.id,
            'numero_proceso': getattr(proceso_base, 'numero_proceso', ''),
        }

        return resultado
