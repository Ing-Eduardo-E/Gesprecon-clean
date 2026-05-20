"""
Caso de uso: Aprobar Solicitud de Modificación Presupuestal
Implementa la lógica de negocio para cambiar el estado de una solicitud

NOTA 2025-11-25: Flujo simplificado
- AprobacionModificacion eliminado - ya no se registran aprobaciones por etapa
- CertificacionModificacion eliminado - validación simplificada via ActoAdministrativo
- La aprobación se valida comprobando que existe el ActoAdministrativo con documento
"""
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.solicitud_modificacion_model import SolicitudModificacionPresupuestal
from apps.presupuestal.domain.value_objects.estados_modificacion import (
    EstadoModificacion, EtapaAprobacion, ConceptoAprobacion, TipoModificacion
)
from apps.comun.models.empresa import TipoEmpresa


class AprobarSolicitudModificacionUseCase:
    """
    Caso de uso: Aprobar Solicitud de Modificación Presupuestal
    
    FLUJO SIMPLIFICADO (2025-11-25):
    - Solo se valida que exista ActoAdministrativo con documento PDF
    - Sin modelos de aprobación multi-etapa
    - Sin certificaciones separadas
    """
    
    @staticmethod
    def _validar_documentacion_requerida(solicitud):
        """
        Valida que exista la documentación obligatoria:
        - Acto administrativo con documento PDF adjunto
        """
        if not solicitud.acto_administrativo:
            raise ValidationError(
                'Se requiere un acto administrativo para aprobar la modificación'
            )
        
        if not solicitud.acto_administrativo.documento_pdf:
            raise ValidationError(
                'El acto administrativo debe tener un documento PDF adjunto'
            )

    @staticmethod
    def execute(solicitud_id, etapa_aprobacion, concepto, aprobado_por, observaciones=''):
        """
        Ejecuta la aprobación/rechazo de una solicitud
        
        NOTA: El flujo de aprobación multi-etapa fue simplificado.
        Ahora solo se valida documentación y se cambia el estado.
        
        Args:
            solicitud_id: ID de la solicitud
            etapa_aprobacion: Etapa del proceso (mantenido por compatibilidad)
            concepto: Concepto de la aprobación (APROBADO, RECHAZADO, DEVUELTO)
            aprobado_por: Usuario que aprueba
            observaciones: Observaciones (obligatorias si concepto es RECHAZADO o DEVUELTO)
            
        Returns:
            SolicitudModificacionPresupuestal: Solicitud actualizada
            
        Raises:
            ValidationError: Si los datos son inválidos o el estado no permite la operación
        """
        # Obtener solicitud
        try:
            solicitud = SolicitudModificacionPresupuestal.objects.select_related(
                'empresa', 'acto_administrativo'
            ).prefetch_related(
                'detalles__rubro'
            ).get(id=solicitud_id)
        except SolicitudModificacionPresupuestal.DoesNotExist:
            raise ValidationError(f'Solicitud {solicitud_id} no encontrada')
        
        # Validar etapa (por compatibilidad)
        if etapa_aprobacion not in [choice[0] for choice in EtapaAprobacion.choices]:
            raise ValidationError(f'Etapa de aprobación inválida: {etapa_aprobacion}')
        
        # Validar concepto
        if concepto not in [choice[0] for choice in ConceptoAprobacion.choices]:
            raise ValidationError(f'Concepto inválido: {concepto}')
        
        # Validar observaciones obligatorias para rechazo/devolución
        if concepto in [ConceptoAprobacion.RECHAZADO, ConceptoAprobacion.DEVUELTO]:
            if not observaciones or len(observaciones.strip()) < 10:
                raise ValidationError(
                    'Las observaciones son obligatorias y deben tener al menos 10 caracteres para rechazar o devolver'
                )
        
        # Validar transición de estado
        estado_actual = solicitud.estado
        
        # Lógica de transición según concepto
        if concepto == ConceptoAprobacion.APROBADO:
            # Validar documentación antes de aprobar
            if estado_actual == EstadoModificacion.REVISION_TECNICA:
                AprobarSolicitudModificacionUseCase._validar_documentacion_requerida(solicitud)
                nuevo_estado = EstadoModificacion.APROBACION
                
            elif estado_actual == EstadoModificacion.ELABORACION:
                nuevo_estado = EstadoModificacion.REVISION_TECNICA
                
            elif estado_actual == EstadoModificacion.APROBACION:
                # Ya está aprobada
                nuevo_estado = EstadoModificacion.APROBACION
            else:
                raise ValidationError(
                    f'No se puede aprobar una solicitud en estado {estado_actual}'
                )
        
        elif concepto == ConceptoAprobacion.RECHAZADO:
            nuevo_estado = EstadoModificacion.RECHAZADO
        
        elif concepto == ConceptoAprobacion.DEVUELTO:
            nuevo_estado = EstadoModificacion.ELABORACION
        
        else:
            raise ValidationError(f'Concepto no implementado: {concepto}')
        
        # Actualizar con transacción
        with transaction.atomic():
            # Actualizar estado de solicitud
            solicitud.estado = nuevo_estado
            solicitud.save()
            
            # NOTA: Ya no se crea AprobacionModificacion (modelo eliminado)
            # La trazabilidad se mantiene via el campo updated_at y el acto administrativo
            
            return solicitud
