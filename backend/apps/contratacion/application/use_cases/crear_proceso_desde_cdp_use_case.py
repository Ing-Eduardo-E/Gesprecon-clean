"""
Use Case para crear proceso de contratación desde CDP (Etapa Pre-Contractual)

Según SIA OBSERVA (Contraloría General de la República de Colombia):
- Los documentos pre-contractuales se elaboran CON el CDP ANTES de expedir el RP
- El flujo correcto es: CDP Certificado → Proceso → Estudios Previos → Invitación → RP → Contrato
"""
from typing import Dict, Any, Optional
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db import transaction

from apps.presupuestal.infrastructure.models.cdp.cdp_model import (
    CertificadoDisponibilidadPresupuestal,
)
from apps.presupuestal.domain.value_objects.estados_cdp import EstadoCDP, TipoOperacionCDP
from ...infrastructure.models import (
    ProcesoContratacionModel,
    EstudioPrevioModel,
    DocumentoContractualModel
)
from ...domain.enums import (
    EstadoProceso,
    EstadoEstudio,
    TipoDocumentoSIA,
    TipoContratacion,
    ModalidadSeleccion,
)
from .generar_documento_use_case import GenerarDocumentoUseCase


# Tipos de operación del CDP que corresponden a contratación (C1-C12)
TIPOS_OPERACION_CONTRACTUALES = [
    'C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8', 'C9', 'C10', 'C11', 'C12'
]


class CrearProcesoDesdeCDPUseCase:
    """
    Use Case para crear proceso de contratación desde CDP (Etapa Pre-Contractual)
    
    Según SIA OBSERVA, el flujo correcto es:
    
    ETAPA PRE-CONTRACTUAL (con CDP):
    1. CDP Certificado → Garantiza disponibilidad presupuestal
    2. Proceso de Contratación → Se crea con el CDP
    3. Estudio Previo → Se elabora con respaldo del CDP
    4. Invitación Pública / Pliegos → Según modalidad de selección
    5. Evaluación y Adjudicación
    
    ETAPA CONTRACTUAL (con RP):
    6. RP Expedido → Perfecciona el compromiso presupuestal
    7. Contrato Firmado → Se crea desde el RP
    
    Este Use Case cubre la ETAPA PRE-CONTRACTUAL (pasos 1-3).
    """

    def __init__(self):
        self.generar_documento_use_case = GenerarDocumentoUseCase()

    @transaction.atomic
    def execute(
        self,
        cdp_id: int,
        empresa_id: int,
        usuario_id: int,
        datos_proceso: Optional[Dict[str, Any]] = None,
        datos_estudio: Optional[Dict[str, Any]] = None,
        generar_documentos: bool = True
    ) -> Dict[str, Any]:
        """
        Crea proceso de contratación y estudio previo desde CDP certificado.
        
        Args:
            cdp_id: ID del Certificado de Disponibilidad Presupuestal
            empresa_id: ID de la empresa (multi-tenant)
            usuario_id: ID del usuario que crea el proceso
            datos_proceso: Datos adicionales para el proceso
            datos_estudio: Datos adicionales para el estudio previo
            generar_documentos: Si True, genera documento de estudio previo
            
        Returns:
            Dict con proceso, estudio y documentos creados
            
        Raises:
            ValidationError: Si validaciones fallan
        """
        # 1. Obtener y validar CDP
        cdp = self._obtener_cdp(cdp_id, empresa_id)
        self._validar_cdp(cdp)
        
        # 2. Verificar que no exista un proceso para este CDP
        self._verificar_proceso_no_existe(cdp)
        
        # 3. Crear proceso de contratación
        proceso = self._crear_proceso(
            cdp=cdp,
            usuario_id=usuario_id,
            datos_adicionales=datos_proceso
        )
        
        # 4. Crear estudio previo
        estudio = self._crear_estudio_previo(
            cdp=cdp,
            proceso=proceso,
            usuario_id=usuario_id,
            datos_adicionales=datos_estudio
        )
        
        # 5. Generar documentos iniciales (opcional)
        documentos = []
        if generar_documentos:
            documentos = self._generar_documentos_iniciales(
                estudio=estudio,
                proceso=proceso,
                empresa_id=empresa_id,
                usuario_id=usuario_id
            )
        
        return {
            'proceso': proceso,
            'estudio': estudio,
            'documentos': documentos,
            'cdp': cdp
        }

    # -------------------------------------------------------------------------
    # Métodos privados: Validación
    # -------------------------------------------------------------------------

    def _obtener_cdp(
        self, 
        cdp_id: int, 
        empresa_id: int
    ) -> CertificadoDisponibilidadPresupuestal:
        """Obtiene el CDP con validación multi-tenant"""
        try:
            cdp = CertificadoDisponibilidadPresupuestal.objects.select_for_update(of=('self',)).select_related(
                'empresa',
                'elaborado_por',
                'responsable_presupuesto'
            ).prefetch_related(
                'detalles',
                'detalles__rubro_presupuestal'
            ).get(
                id=cdp_id,
                empresa_id=empresa_id
            )
            return cdp
        except CertificadoDisponibilidadPresupuestal.DoesNotExist:
            raise ValidationError(
                f"CDP {cdp_id} no encontrado o no pertenece a la empresa"
            )

    def _validar_cdp(self, cdp: CertificadoDisponibilidadPresupuestal):
        """Valida que el CDP esté en condiciones de iniciar proceso de contratación"""
        # Validar estado (debe estar CERTIFICADO)
        if cdp.estado != EstadoCDP.CERTIFICADO:
            raise ValidationError(
                f"El CDP debe estar en estado CERTIFICADO para iniciar un proceso de contratación. "
                f"Estado actual: {cdp.estado}"
            )
        
        # Validar que esté activo (no anulado ni expirado)
        if not cdp.activo:
            raise ValidationError(
                "El CDP no está activo. No se puede iniciar proceso de contratación."
            )
        
        # Validar tipo de operación (debe ser contractual: C1-C12)
        if cdp.tipo_operacion not in TIPOS_OPERACION_CONTRACTUALES:
            raise ValidationError(
                f"El CDP tiene tipo de operación '{cdp.tipo_operacion}' que no es contractual. "
                f"Solo se pueden crear procesos de contratación para CDPs con tipo de operación "
                f"contractual: {', '.join(TIPOS_OPERACION_CONTRACTUALES)}"
            )
        
        # Validar que tenga saldo disponible
        if cdp.disponible <= Decimal('0.00'):
            raise ValidationError(
                "El CDP no tiene saldo disponible. No se puede iniciar proceso de contratación."
            )
        
        # Validar que tenga objeto del gasto
        if not cdp.objeto_gasto or len(cdp.objeto_gasto.strip()) < 10:
            raise ValidationError(
                "El CDP debe tener un objeto del gasto válido (mínimo 10 caracteres)."
            )

    def _verificar_proceso_no_existe(self, cdp: CertificadoDisponibilidadPresupuestal):
        """Verifica que no exista ya un proceso para este CDP"""
        proceso_existente = ProcesoContratacionModel.objects.filter(
            cdp=cdp
        ).first()
        
        if proceso_existente:
            raise ValidationError(
                f"Ya existe un proceso de contratación para este CDP: {proceso_existente.numero_proceso}. "
                f"No se puede crear otro proceso."
            )

    # -------------------------------------------------------------------------
    # Métodos privados: Creación de entidades
    # -------------------------------------------------------------------------

    def _crear_proceso(
        self,
        cdp: CertificadoDisponibilidadPresupuestal,
        usuario_id: int,
        datos_adicionales: Optional[Dict[str, Any]]
    ) -> ProcesoContratacionModel:
        """Crea proceso de contratación desde CDP"""
        adicionales = datos_adicionales or {}
        
        # Generar número de proceso
        numero_proceso = self._generar_numero_proceso(cdp)
        
        # Determinar tipo de contratación desde tipo_operacion del CDP
        tipo_contratacion = self._mapear_tipo_operacion_a_contratacion(
            cdp.tipo_operacion,
            adicionales.get('tipo_contratacion')
        )
        
        # Determinar modalidad de selección (opcional, se puede especificar después)
        modalidad_seleccion = adicionales.get(
            'modalidad_seleccion',
            ModalidadSeleccion.CONTRATACION_DIRECTA.value  # Por defecto para PSP
        )
        
        proceso = ProcesoContratacionModel.objects.create(
            # Multi-tenant
            empresa=cdp.empresa,
            
            # Identificación
            numero_proceso=numero_proceso,
            objeto_contrato=cdp.objeto_gasto,
            descripcion=adicionales.get('descripcion', ''),
            
            # Relación con CDP (etapa pre-contractual)
            cdp=cdp,
            
            # Clasificación
            tipo_contratacion=tipo_contratacion,
            modalidad_seleccion=modalidad_seleccion,
            
            # Estado inicial
            estado=EstadoProceso.BORRADOR.value,
            
            # Valores
            valor_presupuesto=cdp.valor_total,
            
            # Metadatos
            creado_por_id=usuario_id
        )
        
        return proceso

    def _crear_estudio_previo(
        self,
        cdp: CertificadoDisponibilidadPresupuestal,
        proceso: ProcesoContratacionModel,
        usuario_id: int,
        datos_adicionales: Optional[Dict[str, Any]]
    ) -> EstudioPrevioModel:
        """Crea estudio previo pre-poblado desde CDP"""
        adicionales = datos_adicionales or {}
        
        # Generar número de estudio
        numero_estudio = self._generar_numero_estudio(cdp)
        
        estudio = EstudioPrevioModel.objects.create(
            # Multi-tenant
            empresa=cdp.empresa,
            
            # Identificación
            numero_estudio=numero_estudio,
            proceso_contratacion=proceso,
            
            # Relación con CDP (etapa pre-contractual)
            cdp=cdp,
            # registro_presupuestal se asigna después cuando se expida el RP
            
            # Información básica (desde CDP)
            objeto_estudio=cdp.objeto_gasto,
            justificacion=adicionales.get(
                'justificacion',
                self._generar_justificacion_default(cdp)
            ),
            tipo_contratacion=proceso.tipo_contratacion,
            modalidad_seleccion=proceso.modalidad_seleccion,
            
            # Estado inicial
            estado=EstadoEstudio.BORRADOR.value,
            
            # Valor (desde CDP)
            valor_estimado=cdp.valor_total,
            
            # Especificaciones técnicas (opcionales)
            especificaciones_tecnicas=adicionales.get('especificaciones_tecnicas', ''),
            criterios_evaluacion=adicionales.get('criterios_evaluacion', ''),
            
            # Análisis (opcionales)
            analisis_sector=adicionales.get('analisis_sector', {}),
            cronograma_proceso=adicionales.get('cronograma_proceso', {}),
            matriz_riesgos=adicionales.get('matriz_riesgos', {}),
            
            # Metadatos
            fecha_elaboracion=timezone.now().date(),
            elaborado_por_id=usuario_id
        )
        
        return estudio

    def _generar_documentos_iniciales(
        self,
        estudio: EstudioPrevioModel,
        proceso: ProcesoContratacionModel,
        empresa_id: int,
        usuario_id: int
    ) -> list:
        """Genera documento de estudio previo"""
        documentos = []
        
        try:
            # Generar documento de Estudio Previo
            doc_estudio = self.generar_documento_use_case.execute(
                tipo_documento=TipoDocumentoSIA.ESTUDIO_PREVIO.value,
                empresa_id=empresa_id,
                usuario_id=usuario_id,
                estudio_previo_id=estudio.id,
                proceso_contratacion_id=proceso.id
            )
            documentos.append(doc_estudio)
            
        except Exception as e:
            # Log error pero no fallar (documentos se pueden generar después)
            print(f"Advertencia: No se pudo generar documento de estudio previo: {str(e)}")
        
        return documentos

    # -------------------------------------------------------------------------
    # Métodos privados: Utilidades
    # -------------------------------------------------------------------------

    def _generar_numero_proceso(self, cdp: CertificadoDisponibilidadPresupuestal) -> str:
        """Genera número de proceso basado en CDP"""
        year = cdp.vigencia_fiscal  # Usar vigencia del CDP, no del sistema
        # Formato: PROC-YYYY-CDP-NNNN
        return f"PROC-{year}-{cdp.numero_cdp}"

    def _generar_numero_estudio(self, cdp: CertificadoDisponibilidadPresupuestal) -> str:
        """Genera número de estudio previo"""
        year = cdp.vigencia_fiscal  # Usar vigencia del CDP, no del sistema
        # Formato: EP-YYYY-CDP-NNNN
        return f"EP-{year}-{cdp.numero_cdp}"

    def _mapear_tipo_operacion_a_contratacion(
        self,
        tipo_operacion: str,
        tipo_especificado: Optional[str]
    ) -> str:
        """
        Mapea el tipo de operación del CDP (C1-C12) al tipo de contratación.
        Si se especifica un tipo, lo usa; si no, mapea automáticamente.
        """
        if tipo_especificado:
            return tipo_especificado
        
        # Mapeo de tipos de operación CDP a tipos de contratación
        mapeo = {
            'C1': TipoContratacion.OBRA_PUBLICA.value,
            'C2': TipoContratacion.CONSULTORIA.value,
            'C3': TipoContratacion.PRESTACION_SERVICIOS.value,
            'C4': TipoContratacion.SUMINISTRO.value,
            'C5': TipoContratacion.COMPRAVENTA.value,
            'C6': TipoContratacion.ARRENDAMIENTO.value,
            'C7': TipoContratacion.SEGUROS.value,
            'C8': TipoContratacion.COMODATO.value,
            'C9': TipoContratacion.ENCARGO_FIDUCIARIO.value,
            'C10': TipoContratacion.INTERADMINISTRATIVO.value,
            'C11': TipoContratacion.CONCESION.value,
            'C12': TipoContratacion.CONVENIO_ASOCIACION.value,
        }
        
        return mapeo.get(tipo_operacion, TipoContratacion.PRESTACION_SERVICIOS.value)

    def _generar_justificacion_default(
        self, 
        cdp: CertificadoDisponibilidadPresupuestal
    ) -> str:
        """Genera una justificación por defecto basada en el CDP"""
        return (
            f"Se requiere contratar {cdp.objeto_gasto}, "
            f"conforme a lo establecido en el CDP {cdp.numero_cdp} "
            f"de la vigencia fiscal {cdp.vigencia_fiscal}, "
            f"por un valor de ${cdp.valor_total:,.2f}."
        )
