"""
Use case: Crear Registro Presupuestal

Encapsula la lógica de negocio para crear un nuevo RP.
"""

from decimal import Decimal
from typing import List, Dict, Any, Optional
from django.db import transaction
from django.core.exceptions import ValidationError

from apps.presupuestal.infrastructure.models.rp import (
    RegistroPresupuestal,
    RPDetalleCDP,
    RPDetalleRubro,
)
from apps.presupuestal.infrastructure.models.cdp import CertificadoDisponibilidadPresupuestal
from apps.presupuestal.infrastructure.models.rubro import RubroPresupuestal
from apps.beneficiarios.models import Beneficiario
from apps.autenticacion.models import Usuario


class CrearRPUseCase:
    """
    Use case para crear un Registro Presupuestal

    Validaciones:
    - CDPs deben estar certificados
    - Valor contrato <= suma CDPs
    - Beneficiario debe estar activo
    - Fechas deben ser válidas
    - Multi-tenant: empresa del usuario
    """

    @staticmethod
    @transaction.atomic
    def ejecutar(
        usuario: Usuario,
        numero_contrato: str,
        objeto_contrato: str,
        tipo_contrato: str,
        modalidad_seleccion: str,
        valor_contrato: Decimal,
        cdp_ids: List[int],
        beneficiario_id: int,
        tipo_pago: str,
        fuente_financiacion: str,
        fecha_inicio_contrato: Any,
        fecha_fin_contrato: Any,
        vigencia_fiscal: Optional[int] = None,
        es_nomina: bool = False,
        tiene_cronograma: bool = False,
        observaciones: Optional[str] = None,
        detalles_rubro: Optional[List[Dict]] = None,
    ) -> RegistroPresupuestal:
        """
        Crear un nuevo RP

        Args:
            usuario: Usuario que crea el RP
            numero_contrato: Número único del contrato
            objeto_contrato: Descripción del objeto
            tipo_contrato: Tipo según Ley 80
            modalidad_seleccion: Modalidad según Ley 1150
            valor_contrato: Valor del contrato
            cdp_ids: Lista de IDs de CDPs
            beneficiario_id: ID del beneficiario
            tipo_pago: Tipo de pago (TP1-TP5, C1-C12)
            fuente_financiacion: Fuente (FF1-FF11)
            fecha_inicio_contrato: Fecha de inicio
            fecha_fin_contrato: Fecha de fin
            vigencia_fiscal: Año fiscal (default: actual)
            es_nomina: Si es para nómina
            tiene_cronograma: Si tiene cronograma
            observaciones: Observaciones adicionales
            detalles_rubro: Distribución de rubros

        Returns:
            RegistroPresupuestal: El RP creado

        Raises:
            ValidationError: Si hay error en validaciones
        """

        # Obtener empresa del usuario
        empresa = usuario.empresa
        if not empresa:
            raise ValidationError('Usuario no tiene empresa asignada')

        # Validar CDPs
        cdps = CertificadoDisponibilidadPresupuestal.objects.filter(
            pk__in=cdp_ids,
            empresa=empresa
        )

        if cdps.count() != len(cdp_ids):
            raise ValidationError('Uno o más CDPs no existen o no pertenecen a tu empresa')

        # Validar que todos estén certificados
        cdps_no_certificados = cdps.exclude(estado='CERTIFICADO')
        if cdps_no_certificados.exists():
            raise ValidationError('Todos los CDPs deben estar certificados')

        # Calcular valor total de CDPs
        valor_cdp_total = sum(cdp.disponible for cdp in cdps)

        # Validar que valor contrato no exceda CDPs
        if valor_contrato > valor_cdp_total:
            raise ValidationError(
                f'Valor contrato (${valor_contrato}) excede suma de CDPs (${valor_cdp_total})'
            )

        # Validar beneficiario
        try:
            beneficiario = Beneficiario.objects.get(
                pk=beneficiario_id,
                empresa=empresa
            )
            if not beneficiario.activo:
                raise ValidationError('Beneficiario debe estar activo')
        except Beneficiario.DoesNotExist:
            raise ValidationError('Beneficiario no existe')

        # Usar vigencia actual si no se especifica
        if not vigencia_fiscal:
            from apps.comun.models import VigenciaFiscal
            vigencia = VigenciaFiscal.objects.filter(es_actual=True).first()
            vigencia_fiscal = vigencia.anio if vigencia else 2025

        # Crear RP
        rp = RegistroPresupuestal.objects.create(
            empresa=empresa,
            numero_contrato=numero_contrato,
            objeto_contrato=objeto_contrato,
            tipo_contrato=tipo_contrato,
            modalidad_seleccion=modalidad_seleccion,
            valor_cdp_total=valor_cdp_total,
            valor_contrato=valor_contrato,
            beneficiario=beneficiario,
            tipo_pago=tipo_pago,
            fuente_financiacion=fuente_financiacion,
            fecha_inicio_contrato=fecha_inicio_contrato,
            fecha_fin_contrato=fecha_fin_contrato,
            vigencia_fiscal=vigencia_fiscal,
            es_nomina=es_nomina,
            tiene_cronograma=tiene_cronograma,
            observaciones=observaciones or '',
            created_by=usuario
        )

        # Crear detalles de CDPs
        for cdp in cdps:
            RPDetalleCDP.objects.create(
                rp=rp,
                cdp=cdp,
                valor_comprometido=cdp.disponible,
                valor_disponible_cdp=cdp.disponible,
                created_by=usuario
            )

        # Crear detalles de rubros si se proporcionan
        if detalles_rubro:
            for detalle in detalles_rubro:
                rubro_id = detalle.get('rubro_id')
                valor = Decimal(str(detalle.get('valor', 0)))

                try:
                    rubro = RubroPresupuestal.objects.get(
                        pk=rubro_id,
                        empresa=empresa
                    )
                    porcentaje = (valor / rp.valor_contrato * 100) if rp.valor_contrato > 0 else Decimal('0')

                    RPDetalleRubro.objects.create(
                        rp=rp,
                        rubro_presupuestal=rubro,
                        valor=valor,
                        porcentaje=porcentaje,
                        created_by=usuario
                    )
                except RubroPresupuestal.DoesNotExist:
                    raise ValidationError(f'Rubro {rubro_id} no existe')

        return rp
