"""
Servicio de Integración Contable Automática
Sistema de Gestión Presupuestal - GESPRECON

Genera automáticamente comprobantes contables cuando:
- Una OP es causada (débito gasto clase 5, crédito pasivo clase 2)
- Un PP es pagado (débito pasivo clase 2, crédito bancos clase 1)

Normativa: CGN T-CON-007, T-CON-008, T-CON-009
"""
import logging
from decimal import Decimal
from typing import Optional

from django.db import transaction

from apps.comun.models.empresa import Empresa
from apps.contabilidad.infrastructure.models.comprobante_model import (
    AsientoContable,
    ComprobanteContable,
    EstadoComprobante,
    TipoComprobante,
)
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable
from apps.presupuestal.infrastructure.models.op.op_model import ObligacionPresupuestal
from apps.presupuestal.infrastructure.models.pagos.pago_model import PagoPresupuestal

logger = logging.getLogger(__name__)


class IntegracionContableService:
    """
    Genera comprobantes contables automáticos desde documentos presupuestales.
    """

    @staticmethod
    def _get_or_create_tipo(empresa: Empresa, codigo: str, nombre: str) -> TipoComprobante:
        """Obtiene o crea un tipo de comprobante."""
        tipo, _ = TipoComprobante.objects.get_or_create(
            empresa=empresa,
            codigo=codigo,
            defaults={'nombre': nombre},
        )
        return tipo

    @staticmethod
    def _next_numero(empresa: Empresa, tipo: TipoComprobante) -> int:
        """Obtiene el siguiente número de comprobante."""
        tipo.consecutivo_actual += 1
        tipo.save(update_fields=['consecutivo_actual'])
        return tipo.consecutivo_actual

    @staticmethod
    def _find_cuenta(empresa: Empresa, clase: str, keyword: str = '') -> Optional[CatalogoContable]:
        """
        Busca una cuenta contable por clase (primer dígito del código).
        clase: '1' bancos, '2' pasivos, '5' gastos
        """
        qs = CatalogoContable.objects.filter(
            empresa=empresa,
            codigo__startswith=clase,
            es_auxiliar=True,
        )
        if keyword:
            qs = qs.filter(nombre__icontains=keyword)
        return qs.first()

    # ------------------------------------------------------------------
    # OP → Comprobante de Causación
    # ------------------------------------------------------------------
    @classmethod
    @transaction.atomic
    def generar_comprobante_causacion_op(
        cls,
        op: ObligacionPresupuestal,
        usuario=None,
    ) -> Optional[ComprobanteContable]:
        """
        Al causar una OP genera comprobante:
        - Débito: Cuenta de Gasto (clase 5)
        - Crédito: Cuenta por Pagar / Pasivo (clase 2)
        """
        empresa = op.empresa

        # Verificar si ya existe comprobante para esta OP
        existing = ComprobanteContable.objects.filter(
            empresa=empresa,
            referencia_modulo='OBLIGACION',
            referencia_id=op.pk,
        ).first()
        if existing:
            logger.info(f"Comprobante ya existe para OP {op.numero_op}: {existing}")
            return existing

        tipo = cls._get_or_create_tipo(empresa, 'CAU', 'Comprobante de Causación')
        numero = cls._next_numero(empresa, tipo)

        cuenta_gasto = cls._find_cuenta(empresa, '5', 'gasto')
        cuenta_pasivo = cls._find_cuenta(empresa, '2', 'cuenta')

        if not cuenta_gasto or not cuenta_pasivo:
            logger.warning(
                f"No se encontraron cuentas contables para OP {op.numero_op}. "
                f"Gasto(5): {cuenta_gasto}, Pasivo(2): {cuenta_pasivo}"
            )
            return None

        beneficiario = op.rp.beneficiario if op.rp else None

        comprobante = ComprobanteContable.objects.create(
            empresa=empresa,
            tipo=tipo,
            numero=numero,
            fecha=op.fecha_expedicion or op.created_at.date() if hasattr(op, 'created_at') else None,
            concepto=f"Causación OP {op.numero_op} - {op.objeto_obligacion[:200]}",
            estado=EstadoComprobante.BORRADOR,
            vigencia=op.vigencia_fiscal,
            referencia_modulo='OBLIGACION',
            referencia_id=op.pk,
            creado_por=usuario,
        )

        # Débito: Gasto (clase 5)
        AsientoContable.objects.create(
            comprobante=comprobante,
            cuenta=cuenta_gasto,
            tercero=beneficiario,
            debito=op.valor_total,
            credito=Decimal('0.00'),
            detalle=f"Causación OP {op.numero_op}",
        )

        # Crédito: Pasivo (clase 2)
        AsientoContable.objects.create(
            comprobante=comprobante,
            cuenta=cuenta_pasivo,
            tercero=beneficiario,
            debito=Decimal('0.00'),
            credito=op.valor_total,
            detalle=f"CxP OP {op.numero_op}",
        )

        logger.info(f"Comprobante causación generado: {comprobante} para OP {op.numero_op}")
        return comprobante

    # ------------------------------------------------------------------
    # PP → Comprobante de Pago
    # ------------------------------------------------------------------
    @classmethod
    @transaction.atomic
    def generar_comprobante_pago_pp(
        cls,
        pp: PagoPresupuestal,
        usuario=None,
    ) -> Optional[ComprobanteContable]:
        """
        Al pagar un PP genera comprobante:
        - Débito: Pasivo / Cuenta por Pagar (clase 2)
        - Crédito: Bancos (clase 1)
        """
        empresa = pp.empresa

        existing = ComprobanteContable.objects.filter(
            empresa=empresa,
            referencia_modulo='PAGO',
            referencia_id=pp.pk,
        ).first()
        if existing:
            logger.info(f"Comprobante ya existe para PP {pp.numero_pp}: {existing}")
            return existing

        tipo = cls._get_or_create_tipo(empresa, 'EGR', 'Comprobante de Egreso')
        numero = cls._next_numero(empresa, tipo)

        cuenta_pasivo = cls._find_cuenta(empresa, '2', 'cuenta')
        cuenta_bancos = cls._find_cuenta(empresa, '1', 'banco')

        if not cuenta_pasivo or not cuenta_bancos:
            logger.warning(
                f"No se encontraron cuentas contables para PP {pp.numero_pp}. "
                f"Pasivo(2): {cuenta_pasivo}, Bancos(1): {cuenta_bancos}"
            )
            return None

        beneficiario = None
        if pp.op and pp.op.rp:
            beneficiario = pp.op.rp.beneficiario

        comprobante = ComprobanteContable.objects.create(
            empresa=empresa,
            tipo=tipo,
            numero=numero,
            fecha=pp.fecha_pago,
            concepto=f"Pago PP {pp.numero_pp} - {pp.concepto_pago[:200]}",
            estado=EstadoComprobante.BORRADOR,
            vigencia=pp.vigencia_fiscal,
            referencia_modulo='PAGO',
            referencia_id=pp.pk,
            creado_por=usuario,
        )

        # Débito: Pasivo (clase 2)
        AsientoContable.objects.create(
            comprobante=comprobante,
            cuenta=cuenta_pasivo,
            tercero=beneficiario,
            debito=pp.valor_pago,
            credito=Decimal('0.00'),
            detalle=f"Pago PP {pp.numero_pp}",
        )

        # Crédito: Bancos (clase 1)
        AsientoContable.objects.create(
            comprobante=comprobante,
            cuenta=cuenta_bancos,
            tercero=beneficiario,
            debito=Decimal('0.00'),
            credito=pp.valor_pago,
            detalle=f"Egreso PP {pp.numero_pp}",
        )

        logger.info(f"Comprobante pago generado: {comprobante} para PP {pp.numero_pp}")
        return comprobante
