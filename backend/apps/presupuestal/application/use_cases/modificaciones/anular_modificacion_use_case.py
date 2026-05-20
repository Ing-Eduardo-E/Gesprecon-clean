"""
Caso de uso: Anular/Eliminar Modificación Presupuestal
Implementa la lógica de negocio para revertir cambios en rubros presupuestales
"""
import logging
from django.db import transaction, connection
from rest_framework.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.solicitud_modificacion_model import SolicitudModificacionPresupuestal
from apps.presupuestal.domain.value_objects.estados_modificacion import EstadoModificacion, TipoMovimiento

logger = logging.getLogger(__name__)


class AnularModificacionUseCase:
    """
    Caso de uso: Anular/Eliminar Modificación Presupuestal
    
    - Si está en ELABORACION o REVISION: eliminar sin revertir saldos (no se ha ejecutado aún)
    - Si está en EJECUTADO: revertir los cambios aplicados a los rubros y luego eliminar
    - Si está ANULADO o RECHAZADO: no se permite eliminar
    """
    
    @staticmethod
    def execute(solicitud_id, anulado_por):
        """
        Anula/elimina la modificación presupuestal
        
        Args:
            solicitud_id: ID de la solicitud
            anulado_por: Usuario que anula/elimina la modificación
            
        Returns:
            bool: True si se anuló/eliminó correctamente
            
        Raises:
            ValidationError: Si la modificación no puede ser anulada
        """
        # Obtener solicitud
        try:
            solicitud = SolicitudModificacionPresupuestal.objects.select_related(
                'empresa', 'acto_administrativo'
            ).prefetch_related('detalles__rubro').get(id=solicitud_id)
        except SolicitudModificacionPresupuestal.DoesNotExist:
            raise ValidationError(f'Solicitud {solicitud_id} no encontrada')
        
        logger.info(f"Intentando eliminar modificación {solicitud_id} en estado {solicitud.estado}")
        
        # No permitir eliminar modificaciones ya anuladas o rechazadas
        estados_no_eliminables = [EstadoModificacion.ANULADO, EstadoModificacion.RECHAZADO]
        if solicitud.estado in estados_no_eliminables:
            raise ValidationError(
                f'No se pueden eliminar solicitudes en estado {solicitud.estado}. '
                f'Solo se pueden eliminar solicitudes en estado ELABORACION, REVISION_TECNICA, APROBACION o EJECUTADO.'
            )
        
        # Ejecutar con transacción para garantizar atomicidad
        with transaction.atomic():
            # Solo revertir saldos si la modificación fue EJECUTADA
            if solicitud.estado == EstadoModificacion.EJECUTADO:
                logger.info(f"Revirtiendo saldos para modificación ejecutada {solicitud_id}")
                
                # Revertir saldos de rubros según detalles
                for detalle in solicitud.detalles.all():
                    rubro = detalle.rubro
                    
                    # IMPORTANTE: Invertir la operación que se hizo durante la ejecución
                    # Si fue AUMENTO/CREDITO (que aumentó), ahora restamos
                    if detalle.tipo_movimiento in [TipoMovimiento.AUMENTO, TipoMovimiento.CREDITO]:
                        # Revertir: disminuir presupuesto_actual y disponible
                        rubro.presupuesto_actual -= detalle.monto
                        rubro.disponible -= detalle.monto
                        logger.debug(f"Revirtiendo AUMENTO/CREDITO: rubro {rubro.codigo_completo}, monto -{detalle.monto}")
                    
                    # Si fue DISMINUCION/CONTRACREDITO (que restó), ahora sumamos
                    elif detalle.tipo_movimiento in [TipoMovimiento.DISMINUCION, TipoMovimiento.CONTRACREDITO]:
                        # Revertir: incrementar presupuesto_actual y disponible
                        rubro.presupuesto_actual += detalle.monto
                        rubro.disponible += detalle.monto
                        logger.debug(f"Revirtiendo DISMINUCION/CONTRACREDITO: rubro {rubro.codigo_completo}, monto +{detalle.monto}")
                    
                    else:
                        logger.warning(f"Tipo de movimiento no reconocido: {detalle.tipo_movimiento}")
                        raise ValidationError(
                            f'Tipo de movimiento no reconocido: {detalle.tipo_movimiento}'
                        )
                    
                    # Guardar rubro con saldo revertido
                    rubro.save()
            else:
                logger.info(f"Modificación {solicitud_id} no estaba ejecutada, eliminando sin revertir saldos")
            
            # Eliminar el acto administrativo asociado (si existe)
            acto_id = solicitud.acto_administrativo_id
            if acto_id:
                logger.info(f"Eliminando acto administrativo asociado ID={acto_id}")
                # Primero desvinculamos para evitar problemas de FK
                solicitud.acto_administrativo = None
                solicitud.save(update_fields=['acto_administrativo'])
                # Luego eliminamos el acto
                from apps.presupuestal.infrastructure.models import ActoAdministrativo
                ActoAdministrativo.objects.filter(id=acto_id).delete()
            
            # Eliminar todos los detalles primero (relación real que sí existe en BD)
            detalles_count = solicitud.detalles.all().count()
            solicitud.detalles.all().delete()
            logger.info(f"Eliminados {detalles_count} detalles de la modificación")
            
            # SOLUCIÓN: Eliminar la solicitud directamente con SQL raw
            # Esto evita el CASCADE de Django hacia modelos huérfanos
            # (CertificacionModificacion, AprobacionModificacion - tablas que no existen)
            solicitud_id_to_delete = solicitud.id
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM presupuestal_modificacion_solicitud WHERE id = %s",
                    [solicitud_id_to_delete]
                )
            
            logger.info(f"Modificación {solicitud_id} eliminada correctamente via SQL directo")
            return True
