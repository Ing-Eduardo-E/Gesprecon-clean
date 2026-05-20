"""
Use Case: Registrar Recaudo (RCA-YYYY-NNNN)
Registra el ingreso efectivo de dinero contra un reconocimiento
"""
from decimal import Decimal
from django.db import transaction
from apps.presupuestal.models import (
    IngresoProyectado,
    IngresoReconocido,
    IngresoRecaudado,
)
from apps.beneficiarios.models import Beneficiario
from .ingresos_dto import RegistrarRecaudoDTO, IngresoRecaudadoDTO


class RegistrarRecaudoUseCase:
    """Crea un recaudo de ingreso"""
    
    @transaction.atomic
    def execute(self, dto: RegistrarRecaudoDTO) -> IngresoRecaudadoDTO:
        """
        Ejecuta el caso de uso de registrar recaudo
        
        Args:
            dto: Datos del recaudo a crear
            
        Returns:
            IngresoRecaudadoDTO con los datos del recaudo creado
            
        Raises:
            ValueError: Si las validaciones fallan
        """
        # 1. Validar que existe el reconocimiento
        try:
            reconocimiento = IngresoReconocido.objects.select_for_update().get(
                id=dto.ingreso_reconocido_id,
                empresa_id=dto.empresa_id,
                vigencia__anio=dto.vigencia
            )
        except IngresoReconocido.DoesNotExist:
            raise ValueError("Reconocimiento no encontrado")
        
        # 2. Validar que no está anulado
        if reconocimiento.estado == IngresoReconocido.EstadoReconocimiento.ANULADO:
            raise ValueError("No se puede recaudar contra un reconocimiento anulado")
        
        # 3. Validar que hay saldo disponible
        if reconocimiento.saldo_por_recaudar < dto.valor_recaudado:
            raise ValueError(
                f"Saldo insuficiente. Disponible: ${reconocimiento.saldo_por_recaudar:,.2f}, "
                f"Solicitado: ${dto.valor_recaudado:,.2f}"
            )
        
        # 4. Validar que el tercero existe
        try:
            tercero = Beneficiario.objects.get(id=dto.tercero_id, empresa_id=dto.empresa_id)
        except Beneficiario.DoesNotExist:
            raise ValueError("Tercero no encontrado")
        
        # 5. Validar medio de pago
        medios_validos = [choice[0] for choice in IngresoRecaudado.MedioPago.choices]
        if dto.medio_pago not in medios_validos:
            raise ValueError(f"Medio de pago inválido: {dto.medio_pago}")
        
        # Validar datos requeridos según medio de pago
        if dto.medio_pago in ["TRANSFERENCIA", "CHEQUE", "PSE"]:
            if not dto.numero_transaccion:
                raise ValueError(f"Medio de pago {dto.medio_pago} requiere número de transacción")
        
        if dto.medio_pago == "TRANSFERENCIA":
            if not dto.banco or not dto.cuenta_bancaria:
                raise ValueError("Transferencia requiere banco y cuenta bancaria")
        
        # 6. Generar número de recaudo consecutivo
        ultimo_consecutivo = IngresoRecaudado.objects.filter(
            empresa_id=dto.empresa_id,
            vigencia__anio=dto.vigencia
        ).count()
        
        numero_recaudo = f"RCA-{dto.vigencia}-{(ultimo_consecutivo + 1):04d}"
        
        # 7. Crear el recaudo
        recaudo = IngresoRecaudado.objects.create(
            empresa_id=dto.empresa_id,
            vigencia=reconocimiento.vigencia,
            numero_recaudo=numero_recaudo,
            fecha_recaudo=dto.fecha_recaudo,
            ingreso_reconocido=reconocimiento,
            rubro_ingreso_id=dto.rubro_ingreso_id,
            valor_recaudado=dto.valor_recaudado,
            tercero=tercero,
            medio_pago=dto.medio_pago,
            numero_transaccion=dto.numero_transaccion,
            banco=dto.banco,
            cuenta_bancaria=dto.cuenta_bancaria,
            concepto=dto.concepto,
            estado=IngresoRecaudado.EstadoRecaudo.RECAUDADO,
            observaciones=dto.observaciones,
            created_by_id=dto.created_by_id,
            updated_by_id=dto.created_by_id,
        )
        
        # 8. Actualizar el reconocimiento
        reconocimiento.valor_recaudado += dto.valor_recaudado
        reconocimiento.actualizar_saldo()
        
        # Cambiar estado si está totalmente recaudado
        if reconocimiento.saldo_por_recaudar == Decimal("0.00"):
            reconocimiento.estado = IngresoReconocido.EstadoReconocimiento.RECAUDADO_TOTAL
        else:
            reconocimiento.estado = IngresoReconocido.EstadoReconocimiento.RECAUDADO_PARCIAL
        reconocimiento.save()
        
        # 9. Actualizar el ingreso proyectado
        ingreso_proyectado = reconocimiento.ingreso_proyectado
        ingreso_proyectado.valor_recaudado += dto.valor_recaudado
        ingreso_proyectado.actualizar_saldos()
        
        # 10. Retornar DTO con los datos creados
        return IngresoRecaudadoDTO(
            id=recaudo.id,
            empresa_id=recaudo.empresa_id,
            vigencia=dto.vigencia,
            numero_recaudo=recaudo.numero_recaudo,
            fecha_recaudo=recaudo.fecha_recaudo,
            ingreso_reconocido_id=reconocimiento.id,
            numero_reconocimiento=reconocimiento.numero_reconocimiento,
            rubro_ingreso_id=recaudo.rubro_ingreso_id,
            rubro_codigo=recaudo.rubro_ingreso.codigo,
            rubro_nombre=recaudo.rubro_ingreso.nombre,
            valor_recaudado=recaudo.valor_recaudado,
            tercero_id=tercero.id,
            tercero_nombre=tercero.razon_social,
            tercero_documento=tercero.numero_identificacion,
            medio_pago=recaudo.medio_pago,
            numero_transaccion=recaudo.numero_transaccion,
            banco=recaudo.banco,
            cuenta_bancaria=recaudo.cuenta_bancaria,
            concepto=recaudo.concepto,
            estado=recaudo.estado,
            fecha_conciliacion=None,
            observaciones=recaudo.observaciones,
            fecha_anulacion=None,
            motivo_anulacion=None,
            created_at=recaudo.created_at.isoformat(),
            updated_at=recaudo.updated_at.isoformat(),
        )
