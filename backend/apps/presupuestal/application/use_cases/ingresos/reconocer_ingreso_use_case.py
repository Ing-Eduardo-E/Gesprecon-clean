"""
Use Case: Reconocer Ingreso (REC-YYYY-NNNN)
Causa el derecho a cobro contra un rubro de ingresos
"""
from datetime import date
from decimal import Decimal
from django.db import transaction
from apps.presupuestal.models import (
    IngresoProyectado,
    IngresoReconocido,
)
from apps.beneficiarios.models import Beneficiario
from .ingresos_dto import ReconocerIngresoDTO, IngresoReconocidoDTO


class ReconocerIngresoUseCase:
    """Crea un reconocimiento de ingreso"""
    
    @transaction.atomic
    def execute(self, dto: ReconocerIngresoDTO) -> IngresoReconocidoDTO:
        """
        Ejecuta el caso de uso de reconocer ingreso
        
        Args:
            dto: Datos del reconocimiento a crear
            
        Returns:
            IngresoReconocidoDTO con los datos del reconocimiento creado
            
        Raises:
            ValueError: Si las validaciones fallan
        """
        # 1. Validar que existe el ingreso proyectado
        try:
            ingreso_proyectado = IngresoProyectado.objects.select_for_update().get(
                id=dto.ingreso_proyectado_id,
                empresa_id=dto.empresa_id,
                vigencia__anio=dto.vigencia
            )
        except IngresoProyectado.DoesNotExist:
            raise ValueError("Ingreso proyectado no encontrado")
        
        # 2. Validar que hay disponibilidad presupuestal
        if ingreso_proyectado.saldo_por_reconocer < dto.valor_reconocido:
            raise ValueError(
                f"Saldo insuficiente. Disponible: ${ingreso_proyectado.saldo_por_reconocer:,.2f}, "
                f"Solicitado: ${dto.valor_reconocido:,.2f}"
            )
        
        # 3. Validar que el tercero existe
        try:
            tercero = Beneficiario.objects.get(id=dto.tercero_id, empresa_id=dto.empresa_id)
        except Beneficiario.DoesNotExist:
            raise ValueError("Tercero no encontrado")
        
        # 4. Generar número de reconocimiento consecutivo
        ultimo_consecutivo = IngresoReconocido.objects.filter(
            empresa_id=dto.empresa_id,
            vigencia__anio=dto.vigencia
        ).count()
        
        numero_reconocimiento = f"REC-{dto.vigencia}-{(ultimo_consecutivo + 1):04d}"
        
        # 5. Calcular saldo por recaudar (inicialmente igual al valor reconocido)
        saldo_por_recaudar = dto.valor_reconocido
        
        # 6. Crear el reconocimiento
        reconocimiento = IngresoReconocido.objects.create(
            empresa_id=dto.empresa_id,
            vigencia=ingreso_proyectado.vigencia,
            numero_reconocimiento=numero_reconocimiento,
            fecha_reconocimiento=dto.fecha_reconocimiento,
            ingreso_proyectado=ingreso_proyectado,
            rubro_ingreso_id=dto.rubro_ingreso_id,
            valor_reconocido=dto.valor_reconocido,
            valor_recaudado=Decimal("0.00"),
            saldo_por_recaudar=saldo_por_recaudar,
            tercero=tercero,
            concepto=dto.concepto,
            numero_factura=dto.numero_factura,
            fecha_vencimiento=dto.fecha_vencimiento,
            dias_vencidos=0,
            estado=IngresoReconocido.EstadoReconocimiento.RECONOCIDO,
            observaciones=dto.observaciones,
            created_by_id=dto.created_by_id,
            updated_by_id=dto.created_by_id,
        )
        
        # 7. Actualizar el ingreso proyectado
        ingreso_proyectado.valor_reconocido += dto.valor_reconocido
        ingreso_proyectado.actualizar_saldos()
        
        # 8. Retornar DTO con los datos creados
        return IngresoReconocidoDTO(
            id=reconocimiento.id,
            empresa_id=reconocimiento.empresa_id,
            vigencia=dto.vigencia,
            numero_reconocimiento=reconocimiento.numero_reconocimiento,
            fecha_reconocimiento=reconocimiento.fecha_reconocimiento,
            ingreso_proyectado_id=ingreso_proyectado.id,
            rubro_ingreso_id=reconocimiento.rubro_ingreso_id,
            rubro_codigo=reconocimiento.rubro_ingreso.codigo,
            rubro_nombre=reconocimiento.rubro_ingreso.nombre,
            valor_reconocido=reconocimiento.valor_reconocido,
            valor_recaudado=reconocimiento.valor_recaudado,
            saldo_por_recaudar=reconocimiento.saldo_por_recaudar,
            tercero_id=tercero.id,
            tercero_nombre=tercero.razon_social,
            tercero_documento=tercero.numero_identificacion,
            concepto=reconocimiento.concepto,
            numero_factura=reconocimiento.numero_factura,
            fecha_vencimiento=reconocimiento.fecha_vencimiento,
            dias_vencidos=reconocimiento.dias_vencidos,
            estado=reconocimiento.estado,
            observaciones=reconocimiento.observaciones,
            fecha_anulacion=None,
            motivo_anulacion=None,
            created_at=reconocimiento.created_at.isoformat(),
            updated_at=reconocimiento.updated_at.isoformat(),
        )
