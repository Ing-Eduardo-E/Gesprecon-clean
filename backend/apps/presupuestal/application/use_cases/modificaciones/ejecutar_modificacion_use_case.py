"""
Caso de uso: Ejecutar Modificación Presupuestal
Implementa la lógica de negocio para aplicar cambios en rubros presupuestales
"""
from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.solicitud_modificacion_model import SolicitudModificacionPresupuestal
from apps.presupuestal.infrastructure.models.acto_administrativo_model import ActoAdministrativo
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.presupuestal.domain.value_objects.estados_modificacion import EstadoModificacion, TipoMovimiento, TipoActo


class EjecutarModificacionUseCase:
    """
    Caso de uso: Ejecutar Modificación Presupuestal
    
    Actualiza los saldos de los rubros presupuestales afectados y genera acto administrativo
    """
    
    @staticmethod
    def execute(solicitud_id, numero_acto, tipo_acto, descripcion, generado_por, archivo_adjunto=None):
        """
        Ejecuta la modificación presupuestal actualizando saldos
        
        Args:
            solicitud_id: ID de la solicitud aprobada
            numero_acto: Número del acto administrativo
            tipo_acto: Tipo de acto (RESOLUCION, ACUERDO, DECRETO)
            descripcion: Descripción del acto
            generado_por: Usuario que genera el acto
            archivo_adjunto: Archivo PDF del acto (opcional)
            
        Returns:
            SolicitudModificacionPresupuestal: Solicitud ejecutada
            
        Raises:
            ValidationError: Si los datos son inválidos o la solicitud no está aprobada
        """
        # Obtener solicitud
        try:
            solicitud = SolicitudModificacionPresupuestal.objects.select_related(
                'empresa', 'vigencia_fiscal'
            ).prefetch_related('detalles__rubro').get(id=solicitud_id)
        except SolicitudModificacionPresupuestal.DoesNotExist:
            raise ValidationError(f'Solicitud {solicitud_id} no encontrada')
        
        # Validar que esté en estado APROBACION
        if solicitud.estado != EstadoModificacion.APROBACION:
            raise ValidationError(
                f'Solo se pueden ejecutar solicitudes en estado APROBACION. Estado actual: {solicitud.estado}'
            )
        
        # Validar datos del acto
        if not numero_acto or len(numero_acto.strip()) < 3:
            raise ValidationError('El número del acto administrativo debe tener al menos 3 caracteres')
        
        if not descripcion or len(descripcion.strip()) < 10:
            raise ValidationError('La descripción del acto administrativo debe tener al menos 10 caracteres')
        
        if tipo_acto not in [choice[0] for choice in TipoActo.choices]:
            raise ValidationError(f'Tipo de acto inválido: {tipo_acto}')
        
        # Validar que no exista otro acto con el mismo número
        if ActoAdministrativo.objects.filter(numero_acto=numero_acto).exists():
            raise ValidationError(f'Ya existe un acto administrativo con el número {numero_acto}')
        
        # Ejecutar con transacción
        with transaction.atomic():
            # Crear acto administrativo
            acto = ActoAdministrativo.objects.create(
                numero_acto=numero_acto,
                tipo_acto=tipo_acto,
                descripcion=descripcion,
                generado_por=generado_por,
                archivo_adjunto=archivo_adjunto
            )
            
            # Vincular acto a solicitud
            solicitud.acto_administrativo = acto
            
            # Actualizar saldos de rubros según detalles.
            #
            # Delegamos a `modificaciones_rubro_service.aplicar_movimiento`,
            # que centraliza el mapeo de TipoMovimiento y el recalculo de
            # `disponible` con la invariante completa
            # (presupuesto_actual - ejecutado - cdps_certificados).
            #
            # CONCURRENCIA: cargamos cada rubro con select_for_update() para
            # evitar lost-updates con otras transacciones (CDP/RP en paralelo).
            from apps.presupuestal.domain.services import modificaciones_rubro_service

            for detalle in solicitud.detalles.select_related('rubro'):
                rubro = (
                    RubroPresupuestal.objects
                    .select_for_update()
                    .get(pk=detalle.rubro_id)
                )
                muto = modificaciones_rubro_service.aplicar_movimiento(
                    rubro,
                    detalle.tipo_movimiento,
                    detalle.monto,
                    validar_saldo_para_disminucion=True,
                )
                if muto:
                    rubro.save(
                        update_fields=modificaciones_rubro_service.UPDATE_FIELDS_MODIFICACION,
                    )
            
            # Cambiar estado de solicitud a EJECUTADO
            solicitud.estado = EstadoModificacion.EJECUTADO
            solicitud.save()
            
            return solicitud
