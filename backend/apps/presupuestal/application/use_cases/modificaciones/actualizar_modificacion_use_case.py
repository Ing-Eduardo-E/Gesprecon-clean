"""
Caso de uso: Actualizar Modificación Presupuestal
Maneja la edición de modificaciones existentes, revirtiendo y reaplicando saldos si están ejecutadas
"""
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.solicitud_modificacion_model import SolicitudModificacionPresupuestal
from apps.presupuestal.infrastructure.models.detalle_modificacion_model import DetalleModificacionPresupuestal
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.domain.value_objects.estados_modificacion import EstadoModificacion, TipoMovimiento

import logging
logger = logging.getLogger(__name__)


class ActualizarModificacionUseCase:
    """
    Caso de uso: Actualizar Modificación Presupuestal existente
    
    Si la modificación estaba EJECUTADA:
    1. Revierte los saldos anteriores de todos los rubros
    2. Elimina los detalles antiguos
    3. Crea los nuevos detalles
    4. Aplica los nuevos saldos a los rubros
    
    Si NO estaba ejecutada:
    1. Simplemente elimina detalles antiguos y crea nuevos
    """
    
    @staticmethod
    def execute(solicitud_id, nuevos_detalles, usuario):
        """
        Actualiza una modificación presupuestal
        
        Args:
            solicitud_id: ID de la solicitud a actualizar
            nuevos_detalles: Lista de diccionarios con los nuevos detalles
            usuario: Usuario que realiza la actualización
            
        Returns:
            SolicitudModificacionPresupuestal: Solicitud actualizada
            
        Raises:
            ValidationError: Si los datos son inválidos o el estado no permite edición
        """
        # Obtener solicitud
        try:
            solicitud = SolicitudModificacionPresupuestal.objects.select_related(
                'empresa', 'vigencia_fiscal'
            ).prefetch_related('detalles__rubro').get(id=solicitud_id)
        except SolicitudModificacionPresupuestal.DoesNotExist:
            raise ValidationError(f'Solicitud {solicitud_id} no encontrada')
        
        # Validar que el estado permite edición
        # SOLO se puede editar si está en ELABORACION o EJECUTADO
        if solicitud.estado not in [EstadoModificacion.ELABORACION, EstadoModificacion.EJECUTADO]:
            raise ValidationError(
                f'No se puede editar una modificación en estado {solicitud.estado}. '
                f'Solo se pueden editar modificaciones en ELABORACION o EJECUTADO.'
            )
        
        estaba_ejecutada = solicitud.estado == EstadoModificacion.EJECUTADO
        
        with transaction.atomic():
            # PASO 1: Si estaba ejecutada, REVERTIR saldos antiguos
            if estaba_ejecutada:
                logger.info(f'Modificación {solicitud_id} estaba EJECUTADA - Revirtiendo saldos antiguos...')
                
                for detalle in solicitud.detalles.all():
                    rubro = detalle.rubro
                    saldo_antes = rubro.presupuesto_actual
                    
                    # Invertir la operación que se hizo
                    if detalle.tipo_movimiento in [TipoMovimiento.AUMENTO, TipoMovimiento.CREDITO]:
                        # Se había sumado, ahora restamos
                        rubro.presupuesto_actual -= detalle.monto
                        rubro.disponible -= detalle.monto
                        logger.debug(
                            f'Revirtiendo {detalle.tipo_movimiento}: {rubro.codigo_completo} '
                            f'{saldo_antes} - {detalle.monto} = {rubro.presupuesto_actual}'
                        )
                    
                    elif detalle.tipo_movimiento in [TipoMovimiento.DISMINUCION, TipoMovimiento.CONTRACREDITO]:
                        # Se había restado, ahora sumamos
                        rubro.presupuesto_actual += detalle.monto
                        rubro.disponible += detalle.monto
                        logger.debug(
                            f'Revirtiendo {detalle.tipo_movimiento}: {rubro.codigo_completo} '
                            f'{saldo_antes} + {detalle.monto} = {rubro.presupuesto_actual}'
                        )
                    
                    rubro.save(update_fields=['presupuesto_actual', 'disponible'])
            
            # PASO 2: Eliminar detalles antiguos
            logger.info(f'Eliminando {solicitud.detalles.count()} detalles antiguos...')
            solicitud.detalles.all().delete()
            
            # PASO 3: Crear nuevos detalles
            logger.info(f'Creando {len(nuevos_detalles)} nuevos detalles...')
            from apps.presupuestal.presentation.serializers.detalle_modificacion_serializer import DetalleModificacionSerializer
            from decimal import Decimal
            
            detalles_creados = []
            monto_total_ingresos = Decimal('0.00')
            monto_total_gastos = Decimal('0.00')
            
            for detalle_data in nuevos_detalles:
                detalle_data['solicitud'] = solicitud.id
                detalle_serializer = DetalleModificacionSerializer(data=detalle_data)
                
                if detalle_serializer.is_valid(raise_exception=True):
                    detalle = detalle_serializer.save(solicitud=solicitud, empresa=solicitud.empresa)
                    detalles_creados.append(detalle)
                    
                    # Acumular totales
                    if detalle.presupuesto_afectado == 'INGRESOS':
                        monto_total_ingresos += detalle.monto
                    elif detalle.presupuesto_afectado == 'GASTOS':
                        monto_total_gastos += detalle.monto
            
            # Actualizar totales en la solicitud
            solicitud.monto_total_ingresos = monto_total_ingresos
            solicitud.monto_total_gastos = monto_total_gastos
            solicitud.save(update_fields=['monto_total_ingresos', 'monto_total_gastos', 'updated_at'])
            
            # PASO 4: Si estaba ejecutada, APLICAR nuevos saldos
            if estaba_ejecutada:
                logger.info(f'Aplicando nuevos saldos a los rubros...')
                
                for detalle in detalles_creados:
                    rubro = detalle.rubro
                    saldo_antes = rubro.presupuesto_actual
                    
                    # Aplicar el nuevo movimiento
                    if detalle.tipo_movimiento in [TipoMovimiento.AUMENTO, TipoMovimiento.CREDITO]:
                        rubro.presupuesto_actual += detalle.monto
                        rubro.disponible += detalle.monto
                        logger.debug(
                            f'Aplicando {detalle.tipo_movimiento}: {rubro.codigo_completo} '
                            f'{saldo_antes} + {detalle.monto} = {rubro.presupuesto_actual}'
                        )
                    
                    elif detalle.tipo_movimiento in [TipoMovimiento.DISMINUCION, TipoMovimiento.CONTRACREDITO]:
                        # Validar saldo suficiente
                        if rubro.disponible < detalle.monto:
                            raise ValidationError(
                                f'Saldo insuficiente en rubro {rubro.codigo_completo}. '
                                f'Disponible: {rubro.disponible}, Requerido: {detalle.monto}'
                            )
                        
                        rubro.presupuesto_actual -= detalle.monto
                        rubro.disponible -= detalle.monto
                        logger.debug(
                            f'Aplicando {detalle.tipo_movimiento}: {rubro.codigo_completo} '
                            f'{saldo_antes} - {detalle.monto} = {rubro.presupuesto_actual}'
                        )
                    
                    rubro.save(update_fields=['presupuesto_actual', 'disponible'])
            
            logger.info(f'✅ Modificación {solicitud_id} actualizada exitosamente')
            
            return solicitud
