"""
Use Case para crear contrato desde Registro Presupuestal (RP) - Etapa Contractual

Según SIA OBSERVA (Contraloría General de la República de Colombia):
FLUJO CORRECTO:
1. CDP Certificado → Proceso de Contratación + Estudios Previos (etapa pre-contractual)
2. RP Expedido → Contrato Firmado (etapa contractual) ← ESTE USE CASE

Este Use Case:
- Busca el proceso de contratación existente vinculado al CDP del RP
- Vincula el RP al estudio previo existente
- Crea el contrato formal con datos del RP
- Genera la minuta de contrato
"""
import logging
from typing import Dict, Any, Optional
from decimal import Decimal
from datetime import timedelta
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db import transaction

from apps.presupuestal.infrastructure.models.rp.rp_model import RegistroPresupuestal, EstadoRP
from ...infrastructure.models import (
    ProcesoContratacionModel,
    ContratoModel,
    EstudioPrevioModel,
    DocumentoContractualModel
)
from ...domain.enums import (
    EstadoProceso,
    EstadoContrato,
    EstadoEstudio,
    TipoDocumentoSIA
)
from .generar_documento_use_case import GenerarDocumentoUseCase


# Configurar logger
logger = logging.getLogger(__name__)


# Tipos de contrato válidos para creación de contrato formal
TIPOS_CONTRACTUALES = [
    'OBRA_PUBLICA', 'CONSULTORIA', 'PRESTACION_SERVICIOS',
    'SUMINISTRO', 'CONCESION', 'INTERADMINISTRATIVO',
    'CONVENIO_ASOCIACION', 'ARRENDAMIENTO', 'COMODATO',
    'ENCARGO_FIDUCIARIO', 'FIDUCIA_PUBLICA', 'EMPRESTITO'
]


class CrearContratoDesdeRPUseCase:
    """
    Use Case para crear contrato formal desde RP expedido (Etapa Contractual)
    
    FLUJO SIA OBSERVA:
    
    ETAPA PRE-CONTRACTUAL (con CDP) - Ya debe existir:
    1. CDP Certificado
    2. Proceso de Contratación
    3. Estudio Previo
    4. Invitación / Evaluación / Adjudicación
    
    ETAPA CONTRACTUAL (con RP) - Este Use Case:
    5. RP Expedido → Perfecciona el compromiso
    6. Vincular RP al Estudio Previo existente
    7. Crear Contrato Formal
    8. Generar Minuta de Contrato
    
    CAMBIO IMPORTANTE:
    - Ya NO crea proceso ni estudio previo
    - BUSCA el proceso existente vinculado al CDP del RP
    - VINCULA el RP al estudio previo
    - Solo CREA el contrato y genera la minuta
    """

    def __init__(self):
        self.generar_documento_use_case = GenerarDocumentoUseCase()

    @transaction.atomic
    def execute(
        self,
        rp_id: int,
        empresa_id: int,
        usuario_id: int,
        supervisor_id: Optional[int] = None,
        datos_adicionales: Optional[Dict[str, Any]] = None,
        generar_documentos: bool = True
    ) -> Dict[str, Any]:
        """
        Crea contrato formal desde RP expedido.

        Requisitos PREVIOS (etapa pre-contractual):
        - Debe existir un proceso de contratación vinculado al CDP
        - Debe existir un estudio previo aprobado

        Args:
            rp_id: ID del Registro Presupuestal expedido
            empresa_id: ID de la empresa (multi-tenant)
            usuario_id: ID del usuario que crea el contrato
            supervisor_id: ID del supervisor del contrato (opcional)
            datos_adicionales: Datos adicionales para el contrato
            generar_documentos: Si True, genera minuta de contrato

        Returns:
            Dict con proceso, estudio, contrato y documentos

        Raises:
            ValidationError: Si validaciones fallan o no existe proceso previo
        """
        logger.info(
            f"Iniciando creación de contrato desde RP {rp_id} "
            f"(empresa: {empresa_id}, usuario: {usuario_id})"
        )

        try:
            # 1. Obtener y validar RP
            rp = self._obtener_rp(rp_id, empresa_id)
            logger.debug(f"RP obtenido: {rp.numero_rp} (estado: {rp.estado})")
            self._validar_rp(rp)

            # 2. Obtener CDPs del RP y buscar proceso de contratación existente
            proceso, estudio = self._obtener_proceso_y_estudio_existente(rp)
            logger.debug(
                f"Proceso encontrado: {proceso.numero_proceso} (id: {proceso.id}), "
                f"Estudio: {estudio.numero_estudio} (id: {estudio.id})"
            )

            # 3. Vincular RP al estudio previo (etapa contractual)
            self._vincular_rp_a_estudio(estudio, rp)
            logger.debug("RP vinculado al estudio previo")

            # 4. Actualizar estado del proceso a ADJUDICADO
            self._actualizar_estado_proceso(proceso)
            logger.debug(f"Estado del proceso actualizado a {EstadoProceso.ADJUDICADO.value}")

            # 5. Crear contrato formal
            contrato = self._crear_contrato(
                rp=rp,
                proceso=proceso,
                usuario_id=usuario_id,
                supervisor_id=supervisor_id,
                datos_adicionales=datos_adicionales
            )
            logger.info(
                f"Contrato creado exitosamente: {contrato.numero_contrato} (id: {contrato.id})"
            )

            # 6. Generar minuta de contrato (opcional) - FUERA de transacción principal
            documentos = []
            if generar_documentos:
                # Generar documentos en una transacción separada
                # Esto permite que el contrato se guarde aunque falle la generación
                with transaction.atomic():
                    documentos = self._generar_minuta_contrato(
                        contrato=contrato,
                        proceso=proceso,
                        empresa_id=empresa_id,
                        usuario_id=usuario_id
                    )

            logger.info(
                f"Contrato creado exitosamente: {contrato.numero_contrato} "
                f"con {len(documentos)} documento(s)"
            )

            return {
                'proceso': proceso,
                'estudio': estudio,
                'contrato': contrato,
                'documentos': documentos,
                'rp': rp
            }

        except ValidationError as e:
            logger.error(f"ValidationError al crear contrato desde RP {rp_id}: {e}")
            raise
        except Exception as e:
            logger.exception(f"Error inesperado al crear contrato desde RP {rp_id}")
            raise ValidationError(
                f"Error al crear el contrato: {str(e)}. "
                "Contacte al administrador del sistema."
            )

    # -------------------------------------------------------------------------
    # Métodos privados: Validación
    # -------------------------------------------------------------------------

    def _obtener_rp(self, rp_id: int, empresa_id: int) -> RegistroPresupuestal:
        """Obtiene el RP con validación multi-tenant"""
        try:
            rp = RegistroPresupuestal.objects.select_for_update(of=('self',)).select_related(
                'beneficiario',
                'empresa'
            ).prefetch_related(
                'cdps',  # RPDetalleCDP
                'cdps__cdp',  # CDPs asociados
                'cronograma_pagos',
                'detalles_rubro'
            ).get(
                id=rp_id,
                empresa_id=empresa_id
            )
            return rp
        except RegistroPresupuestal.DoesNotExist:
            raise ValidationError(f"RP {rp_id} no encontrado o no pertenece a la empresa")

    def _validar_rp(self, rp: RegistroPresupuestal):
        """Valida que el RP esté en condiciones de crear contrato"""
        # Validar estado (debe estar EXPEDIDO)
        if rp.estado != EstadoRP.EXPEDIDO:
            raise ValidationError(
                f"El RP debe estar en estado EXPEDIDO para crear un contrato. "
                f"Estado actual: {rp.estado}"
            )
        
        # Validar que esté activo
        if not rp.activo:
            raise ValidationError(
                "El RP no está activo. No se puede crear contrato."
            )
        
        # Validar tipo contractual
        if rp.tipo_contrato not in TIPOS_CONTRACTUALES:
            raise ValidationError(
                f"El RP tiene tipo '{rp.tipo_contrato}' que no es contractual. "
                f"Solo se pueden crear contratos para tipos: {', '.join(TIPOS_CONTRACTUALES)}"
            )
        
        # Validar beneficiario
        if not rp.beneficiario:
            raise ValidationError("El RP debe tener un beneficiario asignado")
        
        # Validar objeto contractual
        if not rp.objeto_contrato or len(rp.objeto_contrato.strip()) < 10:
            raise ValidationError("El RP debe tener un objeto contractual válido")
        
        # Validar que tenga CDPs
        if not rp.cdps.exists():
            raise ValidationError(
                "El RP no tiene CDPs asociados. No se puede crear contrato."
            )

    # -------------------------------------------------------------------------
    # Métodos privados: Búsqueda de entidades existentes
    # -------------------------------------------------------------------------

    def _obtener_proceso_y_estudio_existente(
        self,
        rp: RegistroPresupuestal
    ) -> tuple:
        """
        Busca el proceso de contratación y estudio previo existentes vinculados
        a los CDPs del RP.

        Según SIA OBSERVA, el proceso y estudio previo deben crearse en la
        etapa pre-contractual (con CDP), ANTES de expedir el RP.
        """
        # Obtener CDPs del RP
        cdp_ids = list(rp.cdps.values_list('cdp_id', flat=True))

        if not cdp_ids:
            raise ValidationError(
                "El RP no tiene CDPs asociados. "
                "No se puede identificar el proceso de contratación."
            )

        logger.debug(f"Buscando proceso para CDPs: {cdp_ids}")

        # Buscar proceso existente vinculado a los CDPs
        proceso = ProcesoContratacionModel.objects.filter(
            cdp_id__in=cdp_ids,
            empresa=rp.empresa
        ).first()

        if not proceso:
            # Intentar buscar por número de proceso (compatibilidad con datos anteriores)
            logger.debug("Proceso no encontrado por cdp_id, intentando por número de proceso")
            for cdp_detalle in rp.cdps.select_related('cdp').all():
                cdp = cdp_detalle.cdp
                proceso = ProcesoContratacionModel.objects.filter(
                    empresa=rp.empresa,
                    numero_proceso__contains=cdp.numero_cdp
                ).first()
                if proceso:
                    # Vincular el CDP al proceso
                    logger.warning(
                        f"Vinculando CDP {cdp.numero_cdp} al proceso {proceso.numero_proceso} "
                        f"para compatibilidad con datos existentes"
                    )
                    proceso.cdp_id = cdp.id
                    proceso.save(update_fields=['cdp_id'])
                    break

        if not proceso:
            raise ValidationError(
                f"No se encontró un proceso de contratación para los CDPs del RP {rp.numero_rp}. "
                f"Según SIA OBSERVA, el proceso de contratación debe crearse desde el CDP "
                f"ANTES de expedir el RP. Por favor, cree primero el proceso de contratación "
                f"desde el módulo de CDPs."
            )

        # Buscar estudio previo del proceso
        estudio = EstudioPrevioModel.objects.filter(
            proceso_contratacion=proceso,
            empresa=rp.empresa
        ).first()

        if not estudio:
            raise ValidationError(
                f"No se encontró un estudio previo para el proceso {proceso.numero_proceso}. "
                f"El estudio previo debe elaborarse en la etapa pre-contractual (con CDP). "
                f"Por favor, cree el estudio previo antes de crear el contrato."
            )

        return proceso, estudio

    def _vincular_rp_a_estudio(
        self, 
        estudio: EstudioPrevioModel, 
        rp: RegistroPresupuestal
    ):
        """Vincula el RP al estudio previo (etapa contractual)"""
        if estudio.registro_presupuestal != rp:
            estudio.registro_presupuestal = rp
            estudio.save(update_fields=['registro_presupuestal'])

    def _actualizar_estado_proceso(self, proceso: ProcesoContratacionModel):
        """Actualiza el estado del proceso a ADJUDICADO"""
        if proceso.estado != EstadoProceso.ADJUDICADO.value:
            proceso.estado = EstadoProceso.ADJUDICADO.value
            proceso.fecha_adjudicacion = timezone.now()
            proceso.save(update_fields=['estado', 'fecha_adjudicacion', 'fecha_actualizacion'])

    # -------------------------------------------------------------------------
    # Métodos privados: Creación de contrato
    # -------------------------------------------------------------------------

    def _crear_contrato(
        self,
        rp: RegistroPresupuestal,
        proceso: ProcesoContratacionModel,
        usuario_id: int,
        supervisor_id: Optional[int],
        datos_adicionales: Optional[Dict[str, Any]]
    ) -> ContratoModel:
        """Crea contrato formal pre-poblado desde RP"""
        adicionales = datos_adicionales or {}
        
        # Verificar que no exista un contrato para este RP
        contrato_existente = ContratoModel.objects.filter(
            registro_presupuestal=rp
        ).first()
        
        if contrato_existente:
            raise ValidationError(
                f"Ya existe un contrato para este RP: {contrato_existente.numero_contrato}. "
                f"No se puede crear otro contrato."
            )
        
        # Generar número de contrato
        numero_contrato = self._generar_numero_contrato(rp)
        
        # Calcular fechas
        fecha_suscripcion = adicionales.get('fecha_suscripcion', timezone.now().date())
        fecha_inicio = adicionales.get(
            'fecha_inicio', 
            fecha_suscripcion + timedelta(days=5)
        )
        plazo_dias = adicionales.get('plazo_dias', 180)
        fecha_terminacion = adicionales.get(
            'fecha_terminacion',
            fecha_inicio + timedelta(days=plazo_dias)
        )
        
        contrato = ContratoModel.objects.create(
            # Identificación
            numero_contrato=numero_contrato,
            empresa=rp.empresa,
            proceso_contratacion=proceso,
            registro_presupuestal=rp,
            
            # Información básica
            tipo_contratacion=rp.tipo_contrato,
            objeto_contractual=rp.objeto_contrato,
            
            # Partes
            contratista=rp.beneficiario,
            supervisor_id=supervisor_id,
            
            # Valores
            valor_total=rp.valor_contrato or rp.valor_cdp_total,
            valor_adiciones=Decimal('0'),
            
            # Plazos
            plazo_dias=plazo_dias,
            fecha_suscripcion=fecha_suscripcion,
            fecha_inicio=fecha_inicio,
            fecha_terminacion=fecha_terminacion,
            
            # Estado
            estado=EstadoContrato.BORRADOR.value,
            creado_por_id=usuario_id
        )
        
        return contrato

    def _generar_minuta_contrato(
        self,
        contrato: ContratoModel,
        proceso: ProcesoContratacionModel,
        empresa_id: int,
        usuario_id: int
    ) -> list:
        """Genera la minuta de contrato en una transacción separada"""
        documentos = []

        logger.info(
            f"Generando minuta de contrato para contrato {contrato.numero_contrato} (id: {contrato.id})"
        )

        try:
            # Generar Minuta de Contrato
            doc_minuta = self.generar_documento_use_case.execute(
                tipo_documento=TipoDocumentoSIA.MINUTA_CONTRATO.value,
                empresa_id=empresa_id,
                usuario_id=usuario_id,
                contrato_id=contrato.id,
                proceso_contratacion_id=proceso.id
            )
            documentos.append(doc_minuta)
            logger.info(
                f"Minuta de contrato generada: {doc_minuta.numero_documento} (id: {doc_minuta.id})"
            )

        except ValidationError as e:
            # Error de validación - no generamos el documento pero el contrato ya existe
            logger.warning(
                f"No se pudo generar la minuta de contrato por validación: {e}. "
                f"El contrato {contrato.numero_contrato} se guardó correctamente. "
                f"La minuta puede generarse manualmente después."
            )
        except Exception as e:
            # Error inesperado - logging detallado para debugging
            logger.exception(
                f"Error inesperado al generar minuta de contrato {contrato.numero_contrato}. "
                f"El contrato se guardó correctamente. La minuta puede generarse manualmente después."
            )

        return documentos

    # -------------------------------------------------------------------------
    # Métodos privados: Numeración
    # -------------------------------------------------------------------------

    def _generar_numero_contrato(self, rp: RegistroPresupuestal) -> str:
        """Genera número de contrato basado en RP"""
        year = rp.vigencia_fiscal  # Usar vigencia del RP, no del sistema
        
        # Obtener el consecutivo de contratos de la empresa en el año
        ultimo_contrato = ContratoModel.objects.filter(
            empresa=rp.empresa,
            numero_contrato__startswith=f"CON-{year}-"
        ).order_by('-id').first()
        
        if ultimo_contrato:
            try:
                ultimo_numero = int(ultimo_contrato.numero_contrato.split('-')[-1])
                consecutivo = ultimo_numero + 1
            except (ValueError, IndexError):
                consecutivo = 1
        else:
            consecutivo = 1
        
        return f"CON-{year}-{consecutivo:04d}"
