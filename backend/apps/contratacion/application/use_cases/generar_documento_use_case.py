"""
Use Case para generación de documentos contractuales
"""
import json
from decimal import Decimal
from datetime import date, datetime
from typing import Optional, Dict, Any
from django.utils import timezone
from django.core.exceptions import ValidationError

from ...domain.enums import TipoDocumentoSIA, EstadoDocumento
from ...infrastructure.models import (
    DocumentoContractualModel,
    ContratoModel,
    EstudioPrevioModel,
    ProcesoContratacionModel
)
from ..services.documento_context_builder import DocumentoContextBuilder
from ..services.template_renderer_service import TemplateRendererService


class GenerarDocumentoUseCase:
    """
    Use Case para generar documentos contractuales desde plantillas Jinja2

    Responsabilidades:
    - Validar datos de entrada
    - Obtener entidades relacionadas (contrato, estudio, proceso)
    - Construir contexto completo para la plantilla
    - Renderizar plantilla HTML
    - Crear DocumentoContractualModel
    """

    def __init__(self):
        self.context_builder = DocumentoContextBuilder()
        self.template_renderer = TemplateRendererService()

    def execute(
        self,
        tipo_documento: str,
        empresa_id: int,
        usuario_id: int,
        proceso_contratacion_id: Optional[int] = None,
        contrato_id: Optional[int] = None,
        estudio_previo_id: Optional[int] = None,
        datos_adicionales: Optional[Dict[str, Any]] = None,
        numero_documento: Optional[str] = None
    ) -> DocumentoContractualModel:
        """
        Genera un documento contractual

        Args:
            tipo_documento: Tipo de documento a generar (TipoDocumentoSIA)
            empresa_id: ID de la empresa (multi-tenant)
            usuario_id: ID del usuario que genera el documento
            proceso_contratacion_id: ID del proceso de contratación (opcional)
            contrato_id: ID del contrato (opcional)
            estudio_previo_id: ID del estudio previo (opcional)
            datos_adicionales: Datos adicionales para el contexto (opcional)
            numero_documento: Número del documento (se genera automáticamente si no se provee)

        Returns:
            DocumentoContractualModel creado

        Raises:
            ValidationError: Si los datos de entrada no son válidos
        """
        # 1. Validar tipo de documento
        if not self._validar_tipo_documento(tipo_documento):
            raise ValidationError(f"Tipo de documento inválido: {tipo_documento}")

        # 2. Validar que al menos una entidad relacionada esté presente
        if not any([proceso_contratacion_id, contrato_id, estudio_previo_id]):
            raise ValidationError(
                "Debe proporcionar al menos uno: proceso_contratacion_id, contrato_id o estudio_previo_id"
            )

        # 3. Obtener entidades relacionadas
        proceso = self._obtener_proceso_contratacion(proceso_contratacion_id, empresa_id)
        contrato = self._obtener_contrato(contrato_id, empresa_id)
        estudio = self._obtener_estudio_previo(estudio_previo_id, empresa_id)

        # 4. Determinar tipo de contratación para seleccionar plantilla
        tipo_contratacion = self._obtener_tipo_contratacion(contrato, estudio, proceso)

        # 5. Construir contexto para la plantilla
        contexto = self._construir_contexto(
            tipo_documento=tipo_documento,
            contrato=contrato,
            estudio=estudio,
            proceso=proceso,
            datos_adicionales=datos_adicionales
        )

        # 6. Seleccionar plantilla
        template_path = self.template_renderer.get_template_path(
            tipo_documento=tipo_documento,
            tipo_contratacion=tipo_contratacion
        )

        # 7. Renderizar plantilla
        try:
            contenido_html = self.template_renderer.render_template(
                template_name=template_path,
                context=contexto
            )
        except Exception as e:
            raise ValidationError(f"Error al renderizar plantilla {template_path}: {str(e)}")

        # 8. Generar número de documento si no se provee
        if not numero_documento:
            numero_documento = self._generar_numero_documento(
                tipo_documento=tipo_documento,
                empresa_id=empresa_id,
                contrato=contrato
            )

        # 9. Obtener nombre del documento
        nombre_documento = self._obtener_nombre_documento(tipo_documento, contrato, estudio)

        # 10. Crear DocumentoContractualModel
        documento = DocumentoContractualModel.objects.create(
            # Identificación
            numero_documento=numero_documento,
            nombre_documento=nombre_documento,
            tipo_documento=tipo_documento,

            # Relaciones
            empresa_id=empresa_id,
            proceso_contratacion=proceso,
            contrato=contrato,
            estudio_previo=estudio,

            # Contenido (serializado a JSON-safe para evitar TypeError con Decimal/Date)
            contenido_json=self._make_json_safe(contexto),
            plantilla_usada=template_path,

            # Estado y versionamiento
            estado=EstadoDocumento.BORRADOR.value,
            version=1,
            es_version_actual=True,

            # Auditoría
            creado_por_id=usuario_id,
            fecha_creacion=timezone.now()
        )

        return documento

    # -------------------------------------------------------------------------
    # Métodos privados de validación
    # -------------------------------------------------------------------------

    def _validar_tipo_documento(self, tipo_documento: str) -> bool:
        """Valida que el tipo de documento sea válido"""
        try:
            TipoDocumentoSIA(tipo_documento)
            return True
        except ValueError:
            return False

    # -------------------------------------------------------------------------
    # Métodos privados para obtener entidades
    # -------------------------------------------------------------------------

    def _obtener_proceso_contratacion(
        self,
        proceso_id: Optional[int],
        empresa_id: int
    ) -> Optional[ProcesoContratacionModel]:
        """Obtiene el proceso de contratación si existe"""
        if not proceso_id:
            return None

        try:
            proceso = ProcesoContratacionModel.objects.get(
                id=proceso_id,
                empresa_id=empresa_id
            )
            return proceso
        except ProcesoContratacionModel.DoesNotExist:
            raise ValidationError(f"Proceso de contratación {proceso_id} no encontrado")

    def _obtener_contrato(
        self,
        contrato_id: Optional[int],
        empresa_id: int
    ) -> Optional[ContratoModel]:
        """Obtiene el contrato si existe"""
        if not contrato_id:
            return None

        try:
            contrato = ContratoModel.objects.select_related(
                'contratista',
                'supervisor',
                'registro_presupuestal',
                'proceso_contratacion',
                'empresa'
            ).prefetch_related(
                'garantias',
                'modificaciones'
            ).get(
                id=contrato_id,
                empresa_id=empresa_id
            )
            return contrato
        except ContratoModel.DoesNotExist:
            raise ValidationError(f"Contrato {contrato_id} no encontrado")

    def _obtener_estudio_previo(
        self,
        estudio_id: Optional[int],
        empresa_id: int
    ) -> Optional[EstudioPrevioModel]:
        """Obtiene el estudio previo si existe"""
        if not estudio_id:
            return None

        try:
            estudio = EstudioPrevioModel.objects.select_related(
                'proceso_contratacion',
                'registro_presupuestal',
                'empresa',
                'elaborado_por',
                'aprobado_por'
            ).get(
                id=estudio_id,
                empresa_id=empresa_id
            )
            return estudio
        except EstudioPrevioModel.DoesNotExist:
            raise ValidationError(f"Estudio previo {estudio_id} no encontrado")

    # -------------------------------------------------------------------------
    # Métodos privados para construcción de contexto
    # -------------------------------------------------------------------------

    def _obtener_tipo_contratacion(
        self,
        contrato: Optional[ContratoModel],
        estudio: Optional[EstudioPrevioModel],
        proceso: Optional[ProcesoContratacionModel]
    ) -> Optional[str]:
        """Obtiene el tipo de contratación para seleccionar la plantilla correcta"""
        if contrato:
            return contrato.tipo_contratacion
        elif estudio:
            return estudio.tipo_contratacion
        elif proceso:
            return proceso.tipo_contratacion
        return None

    def _construir_contexto(
        self,
        tipo_documento: str,
        contrato: Optional[ContratoModel],
        estudio: Optional[EstudioPrevioModel],
        proceso: Optional[ProcesoContratacionModel],
        datos_adicionales: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Construye el contexto completo para renderizar la plantilla"""
        contexto = {}

        # Construir contexto según el tipo de documento
        if contrato:
            contexto = self.context_builder.build_context_from_contrato(contrato)
        elif estudio:
            contexto = self.context_builder.build_context_from_estudio_previo(estudio)
        elif proceso:
            # Para documentos del proceso sin contrato/estudio aún
            contexto = {
                'proceso': {
                    'numero': proceso.numero_proceso,
                    'tipo_contratacion': proceso.get_tipo_contratacion_display(),
                    'modalidad_seleccion': proceso.get_modalidad_seleccion_display(),
                },
                'empresa': self.context_builder._build_empresa_context(proceso.empresa),
                'metadata': self.context_builder._build_metadata_context()
            }

        # Agregar información del tipo de documento
        contexto['tipo_documento'] = tipo_documento
        contexto['tipo_documento_display'] = TipoDocumentoSIA(tipo_documento).value

        # Mergear datos adicionales si existen
        if datos_adicionales:
            # Mergear de forma inteligente (no sobrescribir llaves principales)
            contexto.setdefault('adicional', {})
            contexto['adicional'].update(datos_adicionales)

        return contexto

    # -------------------------------------------------------------------------
    # Métodos privados para numeración
    # -------------------------------------------------------------------------

    def _generar_numero_documento(
        self,
        tipo_documento: str,
        empresa_id: int,
        contrato: Optional[ContratoModel]
    ) -> str:
        """
        Genera número automático para el documento

        Formato: {PREFIJO}-{AÑO}-{CONSECUTIVO}
        Ejemplo: EP-2025-001, CON-2025-015, AI-2025-003
        """
        # Prefijos por tipo de documento
        prefijos = {
            TipoDocumentoSIA.ESTUDIO_PREVIO.value: 'EP',
            TipoDocumentoSIA.CONTRATO_FIRMADO.value: 'CON',
            TipoDocumentoSIA.MINUTA_CONTRATO.value: 'MIN',
            TipoDocumentoSIA.ACTA_INICIO.value: 'AI',
            TipoDocumentoSIA.ACTA_LIQUIDACION.value: 'AL',
            TipoDocumentoSIA.ACTA_SUSPENSION.value: 'AS',
            TipoDocumentoSIA.ACTA_REINICIO.value: 'AR',
            # ... agregar más según sea necesario
        }

        prefijo = prefijos.get(tipo_documento, 'DOC')
        
        # Obtener año de la vigencia del contrato/RP si está disponible
        # Si no, usar el año actual como fallback seguro para documentos sin contexto de vigencia
        año_documento = None
        if contrato and contrato.registro_presupuestal:
            año_documento = contrato.registro_presupuestal.vigencia_fiscal
        
        if not año_documento:
            # Fallback: buscar vigencia ABIERTA de la empresa
            from apps.comun.models import VigenciaFiscal
            vig = VigenciaFiscal.objects.filter(
                empresa_id=empresa_id, estado='ABIERTA'
            ).order_by('-anio').first()
            año_documento = vig.anio if vig else timezone.now().year

        # Obtener último consecutivo del año
        ultimo_doc = DocumentoContractualModel.objects.filter(
            empresa_id=empresa_id,
            tipo_documento=tipo_documento,
            numero_documento__startswith=f"{prefijo}-{año_documento}"
        ).order_by('-numero_documento').first()

        if ultimo_doc:
            # Extraer consecutivo del último documento
            try:
                partes = ultimo_doc.numero_documento.split('-')
                consecutivo = int(partes[-1]) + 1
            except (IndexError, ValueError):
                consecutivo = 1
        else:
            consecutivo = 1

        # Si es un documento asociado a un contrato, incluir número de contrato
        if contrato and tipo_documento in [
            TipoDocumentoSIA.ACTA_INICIO.value,
            TipoDocumentoSIA.ACTA_LIQUIDACION.value,
            TipoDocumentoSIA.ACTA_SUSPENSION.value,
            TipoDocumentoSIA.ACTA_REINICIO.value
        ]:
            return f"{prefijo}-{año_documento}-{consecutivo:03d}-{contrato.numero_contrato}"

        return f"{prefijo}-{año_documento}-{consecutivo:03d}"

    def _obtener_nombre_documento(
        self,
        tipo_documento: str,
        contrato: Optional[ContratoModel],
        estudio: Optional[EstudioPrevioModel]
    ) -> str:
        """Genera nombre descriptivo para el documento"""
        tipo_doc_enum = TipoDocumentoSIA(tipo_documento)
        nombre_base = tipo_doc_enum.value.replace('_', ' ').title()

        if contrato:
            return f"{nombre_base} - Contrato {contrato.numero_contrato}"
        elif estudio:
            return f"{nombre_base} - {estudio.numero_estudio}"

        return nombre_base

    # -------------------------------------------------------------------------
    # Utilidades de serialización
    # -------------------------------------------------------------------------

    def _make_json_safe(self, obj: Any) -> Any:
        """
        Convierte recursivamente un objeto a tipos JSON-serializables.
        Maneja Decimal → float, date/datetime → str, sets → lists.
        """
        if isinstance(obj, dict):
            return {k: self._make_json_safe(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return [self._make_json_safe(i) for i in obj]
        if isinstance(obj, Decimal):
            return float(obj)
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        return obj
