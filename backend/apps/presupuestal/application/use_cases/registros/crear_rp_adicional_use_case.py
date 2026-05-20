"""
Use case: Crear Registro Presupuestal Adicional

Generado automáticamente al aprobar una adición contractual.
Ley 80/1993 Art. 40 — las adiciones no pueden exceder el 50% del valor original.
Decreto 111/1996 — toda adición requiere respaldo en CDP.
"""

from decimal import Decimal
from typing import Optional
from django.db import transaction
from django.core.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.rp import (
    RegistroPresupuestal,
    RPDetalleCDP,
    RPDetalleRubro,
)
from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.infrastructure.models.rp.rp_model import EstadoRP


class CrearRPAdicionalUseCase:
    """
    Crea RP adicional vinculado a un RP padre.

    Validaciones:
    - RP padre debe estar EXPEDIDO o EJECUTADO
    - CDP adicional debe estar CERTIFICADO
    - valor_adicion <= disponible del CDP adicional
    - Misma empresa (multi-tenant)
    """

    @staticmethod
    @transaction.atomic
    def ejecutar(
        rp_padre: RegistroPresupuestal,
        cdp_adicional: CertificadoDisponibilidadPresupuestal,
        valor_adicion: Decimal,
        justificacion: str,
        usuario=None,
    ) -> RegistroPresupuestal:
        if rp_padre.empresa_id != cdp_adicional.empresa_id:
            raise ValidationError('RP y CDP deben ser de la misma empresa')

        if rp_padre.estado not in (EstadoRP.EXPEDIDO, EstadoRP.EJECUTADO, EstadoRP.PARCIALMENTE_EJECUTADO):
            raise ValidationError(
                f'RP padre debe estar EXPEDIDO/EJECUTADO. Estado actual: {rp_padre.estado}'
            )

        if cdp_adicional.estado != 'CERTIFICADO':
            raise ValidationError('CDP adicional debe estar CERTIFICADO')

        if valor_adicion <= 0:
            raise ValidationError('Valor adición debe ser mayor a cero')

        if valor_adicion > cdp_adicional.disponible:
            raise ValidationError(
                f'Valor adición (${valor_adicion}) excede disponible del CDP '
                f'(${cdp_adicional.disponible})'
            )

        numero_contrato_adicional = CrearRPAdicionalUseCase._siguiente_numero_adicional(rp_padre)

        rp_adicional = RegistroPresupuestal.objects.create(
            empresa=rp_padre.empresa,
            numero_contrato=numero_contrato_adicional,
            objeto_contrato=f'ADICIÓN — {rp_padre.objeto_contrato or ""}\n{justificacion}',
            tipo_contrato=rp_padre.tipo_contrato,
            modalidad_seleccion=rp_padre.modalidad_seleccion,
            tipo_compromiso=rp_padre.tipo_compromiso,
            valor_cdp_total=valor_adicion,
            valor_contrato=valor_adicion,
            beneficiario=rp_padre.beneficiario,
            tipo_pago=rp_padre.tipo_pago,
            fuente_financiacion=rp_padre.fuente_financiacion,
            fecha_inicio_contrato=rp_padre.fecha_inicio_contrato,
            fecha_fin_contrato=rp_padre.fecha_fin_contrato,
            vigencia_fiscal=rp_padre.vigencia_fiscal,
            es_nomina=rp_padre.es_nomina,
            tiene_cronograma=False,
            observaciones=f'Adición del RP {rp_padre.numero_rp}. {justificacion}',
            estado=EstadoRP.BORRADOR,
            es_adicional=True,
            rp_padre=rp_padre,
            centro_costos=rp_padre.centro_costos,
            created_by=usuario,
        )

        RPDetalleCDP.objects.create(
            rp=rp_adicional,
            cdp=cdp_adicional,
            valor_comprometido=valor_adicion,
            valor_disponible_cdp=cdp_adicional.disponible,
            created_by=usuario,
        )

        _replicar_detalles_rubro(rp_padre, rp_adicional, valor_adicion, usuario)

        return rp_adicional

    @staticmethod
    def _siguiente_numero_adicional(rp_padre: RegistroPresupuestal) -> str:
        base = rp_padre.numero_contrato or rp_padre.numero_rp
        existentes = RegistroPresupuestal.objects.filter(
            empresa=rp_padre.empresa,
            rp_padre=rp_padre,
        ).count()
        return f'{base}-AD{existentes + 1}'


def _replicar_detalles_rubro(rp_padre, rp_adicional, valor_adicion, usuario):
    """Replica distribución de rubros del RP padre proporcionalmente."""
    detalles_padre = list(rp_padre.detalles_rubro.all())
    if not detalles_padre:
        return

    total_padre = sum(d.valor for d in detalles_padre) or rp_padre.valor_contrato or Decimal('1')

    for detalle in detalles_padre:
        proporcion = Decimal(detalle.valor) / Decimal(total_padre)
        valor_nuevo = (valor_adicion * proporcion).quantize(Decimal('0.01'))
        RPDetalleRubro.objects.create(
            rp=rp_adicional,
            rubro_presupuestal=detalle.rubro_presupuestal,
            valor=valor_nuevo,
            porcentaje=(valor_nuevo / valor_adicion * 100) if valor_adicion else Decimal('0'),
            created_by=usuario,
        )
