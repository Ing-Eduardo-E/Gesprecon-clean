from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from apps.contabilidad.infrastructure.models import (
    ComprobanteContable, 
    AsientoContable, 
    TipoComprobante,
    EstadoComprobante,
    ConfiguracionContable,
)
from apps.presupuestal.infrastructure.models.catalogos_contables import CatalogoContable

class MotorContabilidad:
    """
    Servicio encargado de generar asientos contables automáticos basados en eventos de negocio.
    """

    @staticmethod
    def generar_asiento_presupuestal(empresa, documento_presupuestal, tipo_evento):
        """
        Genera un comprobante contable a partir de un documento presupuestal (OP, Ingreso, etc.)
        """
        with transaction.atomic():
            if hasattr(documento_presupuestal, 'rp'):
                # Caso de Gasto (OP)
                return MotorContabilidad._generar_asiento_gasto(empresa, documento_presupuestal)
            # Otros casos (Ingreso) se pueden añadir aquí
            return None

    @staticmethod
    def _generar_asiento_gasto(empresa, op):
        """
        Genera el asiento de causación para una Obligación Presupuestal.

        Contabilidad financiera (patrimonial):
          DB: contabilidad_2 (Gasto clase 5/6) del Rubro
          CR: contabilidad_1 (Pasivo clase 2 - CxP) del Rubro

        Normativa: NICSP/CGN vigente desde 2018. El control presupuestal CDP→RP→OP→PP
        se gestiona exclusivamente en el módulo presupuestal (CICP). No se registran
        cuentas de orden presupuestal (Clase 0 PGCP) derogadas desde 31-dic-2017.
        """
        # 1. Tipo Comprobante
        tipo_op, _ = TipoComprobante.objects.get_or_create(
            empresa=empresa,
            codigo='OP',
            defaults={'nombre': 'Obligación Presupuestal'}
        )
        tipo_op.consecutivo_actual += 1
        tipo_op.save()

        # 2. Cabecera del Comprobante
        fecha_op = op.fecha_causacion or op.fecha_elaboracion
        comprobante = ComprobanteContable.objects.create(
            empresa=empresa,
            tipo=tipo_op,
            numero=tipo_op.consecutivo_actual,
            fecha=fecha_op,
            vigencia=fecha_op.year if fecha_op else None,
            concepto=f"Causación Obligación Presupuestal No. {op.numero_op} - RP {op.rp.numero_rp}",
            referencia_modulo='PRESUPUESTO_OP',
            referencia_id=op.id,
            estado=EstadoComprobante.CONTABILIZADO
        )

        tipo_ent = empresa.tipo
        detalles_rubro = op.rp.detalles_rubro.all()
        beneficiario = op.rp.beneficiario if hasattr(op.rp, 'beneficiario') else None

        for detalle in detalles_rubro:
            rubro = detalle.rubro_presupuestal
            valor_asiento = detalle.valor

            # === CONTABILIDAD FINANCIERA ===

            # CR: Pasivo (clase 2) - contabilidad_1
            if rubro.contabilidad_1:
                try:
                    cuenta_pasivo = CatalogoContable.objects.get(
                        codigo=rubro.contabilidad_1, tipo_entidad=tipo_ent
                    )
                    AsientoContable.objects.create(
                        comprobante=comprobante,
                        cuenta=cuenta_pasivo,
                        tercero=beneficiario,
                        credito=valor_asiento,
                        detalle=f"Pasivo OP {op.numero_op}"
                    )
                except CatalogoContable.DoesNotExist:
                    pass

            # DB: Gasto (clase 5/6) - contabilidad_2
            if rubro.contabilidad_2:
                try:
                    cuenta_gasto = CatalogoContable.objects.get(
                        codigo=rubro.contabilidad_2, tipo_entidad=tipo_ent
                    )
                    AsientoContable.objects.create(
                        comprobante=comprobante,
                        cuenta=cuenta_gasto,
                        tercero=beneficiario,
                        debito=valor_asiento,
                        detalle=f"Gasto OP {op.numero_op}"
                    )
                except CatalogoContable.DoesNotExist:
                    pass

        return comprobante

    @staticmethod
    def _calcular_descuentos_pago(empresa, valor_bruto):
        """
        Calcula el total de descuentos activos (retenciones + estampillas) para un pago.
        Devuelve lista de (cuenta, valor, detalle) y el neto a pagar al banco.
        Solo aplica descuentos con base VALOR_PAGO (VALOR_CONTRATO requiere lógica adicional).
        """
        from apps.configuracion.models import ConfigEstampilla, ConfigRetencionTributaria

        descuentos = []  # [(cuenta_contable, valor_decimal, detalle_str)]

        # 1. Retenciones tributarias activas (renta, ICA, IVA, timbre)
        retenciones = ConfigRetencionTributaria.objects.filter(
            empresa=empresa,
            activa=True,
            base_aplicacion='VALOR_PAGO',
        ).select_related('cuenta_contable')

        for ret in retenciones:
            if not ret.cuenta_contable:
                continue
            valor = (valor_bruto * ret.tasa / Decimal('100')).quantize(Decimal('0.01'))
            if valor > 0:
                descuentos.append((ret.cuenta_contable, valor, f"{ret.nombre} ({ret.tasa}%)"))

        # 2. Estampillas activas
        estampillas = ConfigEstampilla.objects.filter(
            empresa=empresa,
            activa=True,
            base_aplicacion='VALOR_PAGO',
        ).select_related('cuenta_contable')

        for est in estampillas:
            if not est.cuenta_contable:
                continue
            valor = (valor_bruto * est.tasa / Decimal('100')).quantize(Decimal('0.01'))
            if valor > 0:
                descuentos.append((est.cuenta_contable, valor, f"Estampilla {est.nombre} ({est.tasa}%)"))

        total_descuentos = sum(v for _, v, _ in descuentos)
        neto = valor_bruto - total_descuentos
        return descuentos, neto

    @staticmethod
    def generar_asiento_pago(empresa, pago):
        """
        Genera el asiento de egreso para un Pago Presupuestal con retenciones y estampillas.

        Estructura contable:
          DB: Pasivo rubro (2xxx) = valor_pago bruto  ← cancela CxP creada en OP
          CR: Cuenta retención X  = valor_ret_X        ← por cada retención/estampilla activa
          CR: Banco (1110xx)      = neto a desembolsar ← valor_pago - suma retenciones
        """
        with transaction.atomic():
            tipo_ent = empresa.tipo

            # 1. Tipo Comprobante Egreso
            tipo_ce, _ = TipoComprobante.objects.get_or_create(
                empresa=empresa,
                codigo='CE',
                defaults={'nombre': 'Comprobante de Egreso'}
            )
            tipo_ce.consecutivo_actual += 1
            tipo_ce.save()

            # 2. Cabecera
            fecha_pago = pago.fecha_expedicion or pago.fecha_elaboracion
            comprobante = ComprobanteContable.objects.create(
                empresa=empresa,
                tipo=tipo_ce,
                numero=tipo_ce.consecutivo_actual,
                fecha=fecha_pago,
                vigencia=fecha_pago.year if fecha_pago else None,
                concepto=f"Pago Presupuestal No. {pago.numero_pp} - OP {pago.op.numero_op}",
                referencia_modulo='PRESUPUESTO_PAGO',
                referencia_id=pago.id,
                estado=EstadoComprobante.CONTABILIZADO
            )

            # 3. Calcular retenciones y neto
            descuentos, neto_banco = MotorContabilidad._calcular_descuentos_pago(
                empresa, pago.valor_pago
            )

            # 4. Débito — cancelación del pasivo por rubro (proporcional al pago bruto)
            detalles_rubro = list(pago.op.rp.detalles_rubro.all())
            total_rp = sum(d.valor for d in detalles_rubro)
            acumulado = Decimal('0')

            for i, detalle in enumerate(detalles_rubro):
                rubro = detalle.rubro_presupuestal
                if not rubro.contabilidad_1:
                    continue

                if i == len(detalles_rubro) - 1:
                    valor_asiento = pago.valor_pago - acumulado
                elif total_rp:
                    valor_asiento = (pago.valor_pago * detalle.valor / total_rp).quantize(Decimal('0.01'))
                else:
                    valor_asiento = Decimal('0')
                acumulado += valor_asiento

                if valor_asiento <= 0:
                    continue

                try:
                    cuenta_pasivo = CatalogoContable.objects.get(
                        codigo=rubro.contabilidad_1, tipo_entidad=tipo_ent
                    )
                    AsientoContable.objects.create(
                        comprobante=comprobante,
                        cuenta=cuenta_pasivo,
                        tercero=pago.op.rp.beneficiario,
                        debito=valor_asiento,
                        detalle=f"Cancelación Pasivo Pago {pago.numero_pp}"
                    )
                except CatalogoContable.DoesNotExist:
                    pass

            # 5. Créditos — retenciones y estampillas
            for cuenta_ret, valor_ret, detalle_ret in descuentos:
                AsientoContable.objects.create(
                    comprobante=comprobante,
                    cuenta=cuenta_ret,
                    tercero=pago.op.rp.beneficiario,
                    credito=valor_ret,
                    detalle=detalle_ret
                )

            # 6. Crédito — salida neta al banco
            config = ConfiguracionContable.objects.filter(
                empresa=empresa
            ).select_related('cuenta_banco_defecto').first()
            cuenta_banco = getattr(config, 'cuenta_banco_defecto', None) if config else None
            if not cuenta_banco:
                cuenta_banco = CatalogoContable.objects.filter(
                    codigo='111005', tipo_entidad=tipo_ent
                ).first()

            if cuenta_banco and neto_banco > 0:
                AsientoContable.objects.create(
                    comprobante=comprobante,
                    cuenta=cuenta_banco,
                    tercero=pago.op.rp.beneficiario,
                    credito=neto_banco,
                    detalle=f"Desembolso neto Pago {pago.numero_pp}"
                )

            return comprobante

    @staticmethod
    def generar_asiento_ingreso_reconocido(empresa, reconocimiento):
        """
        Genera el asiento de causación para un Reconocimiento de Ingreso.
        Regla:
        DEBITO: Cuentas por Cobrar (Clase 1.3) -> contabilidad_1 del Rubro
        CREDITO: Ingresos (Clase 4) -> contabilidad_2 del Rubro
        """
        with transaction.atomic():
            tipo_cr, _ = TipoComprobante.objects.get_or_create(
                empresa=empresa,
                codigo='CR',
                defaults={'nombre': 'Causación de Ingresos'}
            )
            
            tipo_cr.consecutivo_actual += 1
            tipo_cr.save()

            fecha_rec = reconocimiento.fecha_reconocimiento
            comprobante = ComprobanteContable.objects.create(
                empresa=empresa,
                tipo=tipo_cr,
                numero=tipo_cr.consecutivo_actual,
                fecha=fecha_rec,
                vigencia=fecha_rec.year if fecha_rec else None,
                concepto=f"Causación Ingreso No. {reconocimiento.numero_reconocimiento}",
                referencia_modulo='PRESUPUESTO_INGRESO_REC',
                referencia_id=reconocimiento.id,
                estado=EstadoComprobante.CONTABILIZADO
            )

            rubro = reconocimiento.rubro_ingreso
            tipo_ent = empresa.tipo
            
            # 1. Débito (Cuenta por Cobrar)
            if rubro.contabilidad_1:
                try:
                    cuenta_cxc = CatalogoContable.objects.get(codigo=rubro.contabilidad_1, tipo_entidad=tipo_ent)
                    AsientoContable.objects.create(
                        comprobante=comprobante,
                        cuenta=cuenta_cxc,
                        tercero=reconocimiento.tercero, # O deudor
                        debito=reconocimiento.valor_reconocido,
                        detalle=f"Reconocimiento Ingreso {reconocimiento.numero_reconocimiento}"
                    )
                except CatalogoContable.DoesNotExist:
                    pass

            # 2. Crédito (Ingreso)
            if rubro.contabilidad_2:
                try:
                    cuenta_ingreso = CatalogoContable.objects.get(codigo=rubro.contabilidad_2, tipo_entidad=tipo_ent)
                    AsientoContable.objects.create(
                        comprobante=comprobante,
                        cuenta=cuenta_ingreso,
                        tercero=reconocimiento.tercero,
                        credito=reconocimiento.valor_reconocido,
                        detalle=f"Ingreso Presupuestal {reconocimiento.numero_reconocimiento}"
                    )
                except CatalogoContable.DoesNotExist:
                    pass

            return comprobante

    @staticmethod
    def generar_asiento_recaudo(empresa, recaudo):
        """
        Genera el asiento de ingreso a banco para un Recaudo.
        Regla:
        DEBITO: Caja/Bancos (Clase 1.1)
        CREDITO: Cuentas por Cobrar (Clase 1.3) -> contabilidad_1 del Rubro
        """
        with transaction.atomic():
            tipo_ci, _ = TipoComprobante.objects.get_or_create(
                empresa=empresa,
                codigo='CI',
                defaults={'nombre': 'Comprobante de Ingreso'}
            )
            
            tipo_ci.consecutivo_actual += 1
            tipo_ci.save()

            fecha_rca = recaudo.fecha_recaudo
            comprobante = ComprobanteContable.objects.create(
                empresa=empresa,
                tipo=tipo_ci,
                numero=tipo_ci.consecutivo_actual,
                fecha=fecha_rca,
                vigencia=fecha_rca.year if fecha_rca else None,
                concepto=f"Recaudo Ingreso No. {recaudo.numero_recaudo}",
                referencia_modulo='PRESUPUESTO_INGRESO_RCA',
                referencia_id=recaudo.id,
                estado=EstadoComprobante.CONTABILIZADO
            )

            rubro = recaudo.rubro_ingreso
            tipo_ent = empresa.tipo

            # 1. Débito (Banco)
            config = ConfiguracionContable.objects.filter(
                empresa=empresa
            ).select_related('cuenta_banco_defecto').first()
            cuenta_banco = getattr(config, 'cuenta_banco_defecto', None) if config else None
            if not cuenta_banco:
                cuenta_banco = CatalogoContable.objects.filter(
                    codigo='111005', tipo_entidad=tipo_ent
                ).first()

            if cuenta_banco:
                AsientoContable.objects.create(
                    comprobante=comprobante,
                    cuenta=cuenta_banco,
                    tercero=recaudo.tercero,
                    debito=recaudo.valor_recaudado,
                    detalle=f"Ingreso Banco Recaudo {recaudo.numero_recaudo}"
                )

            # 2. Crédito (Cancelación CxC)
            if rubro.contabilidad_1:
                try:
                    cuenta_cxc = CatalogoContable.objects.get(codigo=rubro.contabilidad_1, tipo_entidad=tipo_ent)
                    AsientoContable.objects.create(
                        comprobante=comprobante,
                        cuenta=cuenta_cxc,
                        tercero=recaudo.tercero,
                        credito=recaudo.valor_recaudado,
                        detalle=f"Cancelación CxC Recaudo {recaudo.numero_recaudo}"
                    )
                except CatalogoContable.DoesNotExist:
                    pass

            return comprobante

    @staticmethod
    def generar_asiento_nomina(empresa, periodo, liquidaciones):
        """
        Genera el asiento consolidado de nómina para un periodo.
        Agrupa los valores de todas las liquidaciones por cuenta contable.
        Usa ConfiguracionContable; cae a códigos por defecto si no hay config.
        """
        with transaction.atomic():
            tipo_no, _ = TipoComprobante.objects.get_or_create(
                empresa=empresa,
                codigo='NO',
                defaults={'nombre': 'Nómina'}
            )
            
            tipo_no.consecutivo_actual += 1
            tipo_no.save()

            # Fecha = misma que las OPs/PPs del período
            # Prioridad: fecha_expedicion_documentos > fecha_fin (cierre del período)
            fecha_comprobante = (
                periodo.fecha_expedicion_documentos
                or periodo.fecha_fin
            )

            comprobante = ComprobanteContable.objects.create(
                empresa=empresa,
                tipo=tipo_no,
                numero=tipo_no.consecutivo_actual,
                fecha=fecha_comprobante,
                vigencia=fecha_comprobante.year if fecha_comprobante else None,
                concepto=f"Causación de Nómina - Periodo {periodo}",
                referencia_modulo='NOMINA_PERIODO',
                referencia_id=periodo.id,
                estado=EstadoComprobante.CONTABILIZADO
            )

            # ── Resolver cuentas desde ConfiguracionContable ──
            config = ConfiguracionContable.objects.filter(
                empresa=empresa
            ).select_related(
                'cuenta_gasto_salarios',
                'cuenta_gasto_auxilio_transporte',
                'cuenta_pasivo_salud',
                'cuenta_pasivo_pension',
                'cuenta_pasivo_salarios',
            ).first()

            tipo_ent = empresa.tipo

            def _resolver(campo_config, codigo_defecto):
                """Devuelve la cuenta configurada o la del catálogo por código."""
                cuenta = getattr(config, campo_config, None) if config else None
                if cuenta:
                    return cuenta
                return CatalogoContable.objects.filter(
                    codigo=codigo_defecto, tipo_entidad=tipo_ent,
                ).first()

            # Códigos EICE correctos del catálogo contable público
            cuenta_sueldos = _resolver('cuenta_gasto_salarios', '510101')
            cuenta_salud   = _resolver('cuenta_pasivo_salud', '242402')
            cuenta_pension = _resolver('cuenta_pasivo_pension', '242401')
            cuenta_nomina  = _resolver('cuenta_pasivo_salarios', '251101')

            # ── Totales garantizados desde NominaEmpleado ──
            # total_devengados = total_deducciones + neto_pagar (identidad contable)
            total_devengados   = sum(l.total_devengados for l in liquidaciones)
            total_salud_emp    = sum(l.deduccion_salud for l in liquidaciones)
            total_pension_emp  = sum(l.deduccion_pension for l in liquidaciones)
            total_deducciones  = sum(l.total_deducciones for l in liquidaciones)
            total_neto         = sum(l.neto_pagar for l in liquidaciones)

            # Otras deducciones = FSP, retención fuente, libranzas, etc.
            total_otras_deducciones = total_deducciones - total_salud_emp - total_pension_emp

            # ── Crear asientos contables ──
            asientos_data = [
                (cuenta_sueldos, total_devengados, 'debito', "Gastos de Personal - Nómina"),
                (cuenta_salud, total_salud_emp, 'credito', "Retenciones Salud Empleados"),
                (cuenta_pension, total_pension_emp, 'credito', "Retenciones Pensión Empleados"),
            ]

            # Otras deducciones consolidadas (si existen)
            if total_otras_deducciones > 0:
                cuenta_otras = CatalogoContable.objects.filter(
                    codigo='242490', tipo_entidad=tipo_ent
                ).first()
                if cuenta_otras:
                    asientos_data.append(
                        (cuenta_otras, total_otras_deducciones, 'credito', "Otras Deducciones de Nómina")
                    )

            asientos_data.append(
                (cuenta_nomina, total_neto, 'credito', "Sueldos y Salarios por Pagar")
            )

            for cuenta, valor, lado, detalle in asientos_data:
                if not cuenta or not valor:
                    continue
                kwargs = {
                    'comprobante': comprobante,
                    'cuenta': cuenta,
                    'detalle': detalle,
                }
                if lado == 'debito':
                    kwargs['debito'] = valor
                else:
                    kwargs['credito'] = valor
                AsientoContable.objects.create(**kwargs)

            return comprobante

    # ══════════════════════════════════════════════════════════════
    # REVERSIONES CONTABLES (Anulación OP / PP)
    # ══════════════════════════════════════════════════════════════

    @staticmethod
    def revertir_comprobante(empresa, referencia_modulo, referencia_id, motivo='Anulación'):
        """
        Genera un comprobante de reversión (contra-asiento) para anular
        el efecto contable de un documento previamente contabilizado.

        Invierte débitos ↔ créditos del comprobante original.
        """
        with transaction.atomic():
            comprobante_original = ComprobanteContable.objects.filter(
                referencia_modulo=referencia_modulo,
                referencia_id=referencia_id,
                estado=EstadoComprobante.CONTABILIZADO,
            ).first()

            if not comprobante_original:
                return None

            # Anular el comprobante original
            comprobante_original.estado = EstadoComprobante.ANULADO
            comprobante_original.save()

            # Crear comprobante de reversión
            tipo = comprobante_original.tipo
            tipo.consecutivo_actual += 1
            tipo.save()

            comprobante_reverso = ComprobanteContable.objects.create(
                empresa=empresa,
                tipo=tipo,
                numero=tipo.consecutivo_actual,
                fecha=timezone.localdate(),
                vigencia=comprobante_original.vigencia,
                concepto=f"REVERSIÓN: {comprobante_original.concepto} — {motivo}",
                referencia_modulo=f'{referencia_modulo}_REV',
                referencia_id=referencia_id,
                estado=EstadoComprobante.CONTABILIZADO,
            )

            # Invertir cada asiento: débito → crédito y viceversa
            for asiento in comprobante_original.asientos.all():
                AsientoContable.objects.create(
                    comprobante=comprobante_reverso,
                    cuenta=asiento.cuenta,
                    tercero=asiento.tercero,
                    centro_costo=asiento.centro_costo,
                    debito=asiento.credito,
                    credito=asiento.debito,
                    detalle=f"REV: {asiento.detalle or ''}",
                )

            return comprobante_reverso

    @staticmethod
    def revertir_asiento_op(empresa, op):
        """Revierte el asiento contable de una OP anulada."""
        return MotorContabilidad.revertir_comprobante(
            empresa=empresa,
            referencia_modulo='PRESUPUESTO_OP',
            referencia_id=op.id,
            motivo=f'Anulación OP {op.numero_op}',
        )

    @staticmethod
    def revertir_asiento_pago(empresa, pago):
        """Revierte el asiento contable de un PP anulado."""
        return MotorContabilidad.revertir_comprobante(
            empresa=empresa,
            referencia_modulo='PRESUPUESTO_PAGO',
            referencia_id=pago.id,
            motivo=f'Anulación PP {pago.numero_pp}',
        )

    @staticmethod
    def revertir_ingreso_reconocido(empresa, reconocimiento):
        """Revierte el asiento contable de un IngresoReconocido anulado."""
        return MotorContabilidad.revertir_comprobante(
            empresa=empresa,
            referencia_modulo='PRESUPUESTO_INGRESO_REC',
            referencia_id=reconocimiento.id,
            motivo=f'Anulación Reconocimiento {reconocimiento.numero_reconocimiento}',
        )

    @staticmethod
    def revertir_ingreso_recaudado(empresa, recaudo):
        """Revierte el asiento contable de un IngresoRecaudado anulado."""
        return MotorContabilidad.revertir_comprobante(
            empresa=empresa,
            referencia_modulo='PRESUPUESTO_INGRESO_RCA',
            referencia_id=recaudo.id,
            motivo=f'Anulación Recaudo {recaudo.numero_recaudo}',
        )

    @staticmethod
    def revertir_contingencia_contrato(empresa, contrato, liquidacion):
        """
        Revierte las cuentas de orden (contingencia) al liquidar un contrato.
        Cierra 9105/9305 registradas al perfeccionar el contrato.
        """
        return MotorContabilidad.revertir_comprobante(
            empresa=empresa,
            referencia_modulo='CONTRATACION_CONTRATO',
            referencia_id=contrato.id,
            motivo=f'Liquidación {liquidacion.numero_liquidacion} del Contrato {contrato.numero_contrato}',
        )

    # ══════════════════════════════════════════════════════════════
    # APORTES PATRONALES (Nómina)
    # ══════════════════════════════════════════════════════════════

    @staticmethod
    def generar_asiento_aportes_patronales(empresa, periodo, liquidaciones):
        """
        Genera el asiento contable de aportes patronales (salud, pensión,
        ARL, SENA, ICBF, caja compensación) para un periodo de nómina.

        DB: Gasto Aportes Patronales (51xx)
        CR: Pasivo por Aportes por Pagar (23xx/24xx)
        """
        with transaction.atomic():
            tipo_ap, _ = TipoComprobante.objects.get_or_create(
                empresa=empresa,
                codigo='AP',
                defaults={'nombre': 'Aportes Patronales'},
            )
            tipo_ap.consecutivo_actual += 1
            tipo_ap.save()

            fecha_comprobante = periodo.fecha_expedicion_documentos or periodo.fecha_fin

            comprobante = ComprobanteContable.objects.create(
                empresa=empresa,
                tipo=tipo_ap,
                numero=tipo_ap.consecutivo_actual,
                fecha=fecha_comprobante,
                vigencia=fecha_comprobante.year if fecha_comprobante else None,
                concepto=f"Aportes Patronales - Periodo {periodo}",
                referencia_modulo='NOMINA_APORTES',
                referencia_id=periodo.id,
                estado=EstadoComprobante.CONTABILIZADO,
            )

            # Obtener configuración contable de nómina
            from apps.nomina.infrastructure.models.configuracion import ConfiguracionContable as ConfigContNomina
            config_nom = ConfigContNomina.objects.filter(empresa=empresa).first()
            tipo_ent = empresa.tipo

            def _resolver_cuenta(campo_config, codigo_defecto):
                codigo = getattr(config_nom, campo_config, None) if config_nom else None
                if codigo:
                    return CatalogoContable.objects.filter(
                        codigo=codigo, tipo_entidad=tipo_ent
                    ).first()
                return CatalogoContable.objects.filter(
                    codigo=codigo_defecto, tipo_entidad=tipo_ent
                ).first()

            # Acumular totales de aportes patronales
            total_salud_patron = Decimal('0')
            total_pension_patron = Decimal('0')
            total_arl = Decimal('0')
            total_sena = Decimal('0')
            total_icbf = Decimal('0')
            total_caja = Decimal('0')

            for liq in liquidaciones:
                total_salud_patron += getattr(liq, 'aporte_salud_empleador', Decimal('0'))
                total_pension_patron += getattr(liq, 'aporte_pension_empleador', Decimal('0'))
                total_arl += getattr(liq, 'aporte_arl', Decimal('0'))
                total_sena += getattr(liq, 'aporte_sena', Decimal('0'))
                total_icbf += getattr(liq, 'aporte_icbf', Decimal('0'))
                total_caja += getattr(liq, 'aporte_caja_compensacion', Decimal('0'))

            total_aportes = (
                total_salud_patron + total_pension_patron + total_arl
                + total_sena + total_icbf + total_caja
            )

            if total_aportes <= 0:
                return None

            # Gasto patronal (débito)
            cuenta_gasto = _resolver_cuenta('cuenta_salud_empleador', '511501')
            if cuenta_gasto:
                AsientoContable.objects.create(
                    comprobante=comprobante,
                    cuenta=cuenta_gasto,
                    debito=total_aportes,
                    detalle="Gasto Aportes Patronales",
                )

            # Pasivos individuales (crédito)
            partidas = [
                ('cuenta_salud_empleador', '237005', total_salud_patron, "Salud Empleador"),
                ('cuenta_pension_empleador', '237006', total_pension_patron, "Pensión Empleador"),
                ('cuenta_arl', '237010', total_arl, "ARL"),
                ('cuenta_sena', '237015', total_sena, "SENA"),
                ('cuenta_icbf', '237020', total_icbf, "ICBF"),
                ('cuenta_caja', '237025', total_caja, "Caja Compensación"),
            ]

            for campo, codigo_def, valor, detalle in partidas:
                if valor <= 0:
                    continue
                cuenta = _resolver_cuenta(campo, codigo_def)
                if cuenta:
                    AsientoContable.objects.create(
                        comprobante=comprobante,
                        cuenta=cuenta,
                        credito=valor,
                        detalle=detalle,
                    )

            return comprobante

    # ══════════════════════════════════════════════════════════════
    # PROVISIONES DE NÓMINA
    # ══════════════════════════════════════════════════════════════

    @staticmethod
    def generar_asiento_provisiones(empresa, periodo, liquidaciones):
        """
        Genera asientos de provisiones mensuales de prestaciones sociales:
        cesantías, intereses cesantías, prima, vacaciones.

        DB: Gasto Provisión (51xx)
        CR: Pasivo Provisión (25xx/26xx)
        """
        with transaction.atomic():
            tipo_pv, _ = TipoComprobante.objects.get_or_create(
                empresa=empresa,
                codigo='PV',
                defaults={'nombre': 'Provisiones de Nómina'},
            )
            tipo_pv.consecutivo_actual += 1
            tipo_pv.save()

            fecha_comprobante = periodo.fecha_expedicion_documentos or periodo.fecha_fin

            comprobante = ComprobanteContable.objects.create(
                empresa=empresa,
                tipo=tipo_pv,
                numero=tipo_pv.consecutivo_actual,
                fecha=fecha_comprobante,
                vigencia=fecha_comprobante.year if fecha_comprobante else None,
                concepto=f"Provisiones Prestaciones Sociales - Periodo {periodo}",
                referencia_modulo='NOMINA_PROVISIONES',
                referencia_id=periodo.id,
                estado=EstadoComprobante.CONTABILIZADO,
            )

            from apps.nomina.infrastructure.models.configuracion import ConfiguracionContable as ConfigContNomina
            config_nom = ConfigContNomina.objects.filter(empresa=empresa).first()
            tipo_ent = empresa.tipo

            def _resolver_cuenta(campo_config, codigo_defecto):
                codigo = getattr(config_nom, campo_config, None) if config_nom else None
                if codigo:
                    return CatalogoContable.objects.filter(
                        codigo=codigo, tipo_entidad=tipo_ent
                    ).first()
                return CatalogoContable.objects.filter(
                    codigo=codigo_defecto, tipo_entidad=tipo_ent
                ).first()

            # Acumular provisiones
            total_cesantias = Decimal('0')
            total_int_cesantias = Decimal('0')
            total_prima = Decimal('0')
            total_vacaciones = Decimal('0')

            for liq in liquidaciones:
                total_cesantias += getattr(liq, 'provision_cesantias', Decimal('0'))
                total_int_cesantias += getattr(liq, 'provision_intereses_cesantias', Decimal('0'))
                total_prima += getattr(liq, 'provision_prima', Decimal('0'))
                total_vacaciones += getattr(liq, 'provision_vacaciones', Decimal('0'))

            total_provisiones = total_cesantias + total_int_cesantias + total_prima + total_vacaciones
            if total_provisiones <= 0:
                return None

            provisiones = [
                ('cuenta_provision_cesantias', '261005', total_cesantias, "Provisión Cesantías"),
                ('cuenta_provision_intereses', '261010', total_int_cesantias, "Provisión Int. Cesantías"),
                ('cuenta_provision_prima', '261505', total_prima, "Provisión Prima Servicios"),
                ('cuenta_provision_vacaciones', '261015', total_vacaciones, "Provisión Vacaciones"),
            ]

            for campo, codigo_def, valor, detalle in provisiones:
                if valor <= 0:
                    continue
                cuenta_pasivo = _resolver_cuenta(campo, codigo_def)
                # Gasto provisión (débito)
                codigo_gasto = '5115' + codigo_def[-2:]  # Derivar gasto del código de pasivo
                cuenta_gasto = CatalogoContable.objects.filter(
                    codigo__startswith=codigo_gasto[:4], tipo_entidad=tipo_ent
                ).first()

                if cuenta_gasto:
                    AsientoContable.objects.create(
                        comprobante=comprobante,
                        cuenta=cuenta_gasto,
                        debito=valor,
                        detalle=f"Gasto {detalle}",
                    )
                if cuenta_pasivo:
                    AsientoContable.objects.create(
                        comprobante=comprobante,
                        cuenta=cuenta_pasivo,
                        credito=valor,
                        detalle=detalle,
                    )

            return comprobante

    # ══════════════════════════════════════════════════════════════
    # INTEGRACIÓN COMERCIAL
    # ══════════════════════════════════════════════════════════════

    @staticmethod
    def generar_asiento_factura_comercial(empresa, factura):
        """
        Genera asiento contable al liquidar una factura comercial de servicios públicos.

        DB: Cuentas por Cobrar (13xx) — se reconoce la deuda del suscriptor
        CR: Ingresos por Servicios (4xxx) — se reconoce el ingreso
        """
        with transaction.atomic():
            tipo_fc, _ = TipoComprobante.objects.get_or_create(
                empresa=empresa,
                codigo='FC',
                defaults={'nombre': 'Factura Comercial'},
            )
            tipo_fc.consecutivo_actual += 1
            tipo_fc.save()

            comprobante = ComprobanteContable.objects.create(
                empresa=empresa,
                tipo=tipo_fc,
                numero=tipo_fc.consecutivo_actual,
                fecha=factura.fecha_emision,
                vigencia=factura.fecha_emision.year if factura.fecha_emision else None,
                concepto=f"Factura Comercial {factura.numero_factura} - {factura.suscriptor}",
                referencia_modulo='COMERCIAL_FACTURA',
                referencia_id=factura.id,
                estado=EstadoComprobante.CONTABILIZADO,
            )

            tipo_ent = empresa.tipo

            # CxC por defecto (clase 13)
            config = ConfiguracionContable.objects.filter(empresa=empresa).first()
            cuenta_cxc = None
            if config and config.cuenta_provision_cartera:
                # Usar cuenta de CxC del catálogo
                cuenta_cxc = CatalogoContable.objects.filter(
                    codigo='130505', tipo_entidad=tipo_ent
                ).first()
            if not cuenta_cxc:
                cuenta_cxc = CatalogoContable.objects.filter(
                    codigo__startswith='1305', tipo_entidad=tipo_ent
                ).first()

            # Débito: CxC por el total facturado
            if cuenta_cxc:
                AsientoContable.objects.create(
                    comprobante=comprobante,
                    cuenta=cuenta_cxc,
                    debito=factura.total_facturado,
                    detalle=f"CxC Factura {factura.numero_factura}",
                )

            # Crédito: Ingreso por cada detalle con cuenta contable del concepto
            for detalle in factura.detalles.select_related('concepto').all():
                if detalle.es_informativo:
                    continue
                concepto = detalle.concepto
                cuenta_ingreso = None
                # Usar cuenta_contable del concepto si existe
                if hasattr(concepto, 'cuenta_contable') and concepto.cuenta_contable:
                    cuenta_ingreso = CatalogoContable.objects.filter(
                        codigo=concepto.cuenta_contable, tipo_entidad=tipo_ent
                    ).first()
                if not cuenta_ingreso:
                    # Fallback: cuenta genérica de ingresos 4xxx
                    cuenta_ingreso = CatalogoContable.objects.filter(
                        codigo__startswith='4315', tipo_entidad=tipo_ent
                    ).first()

                if cuenta_ingreso and detalle.subtotal > 0:
                    AsientoContable.objects.create(
                        comprobante=comprobante,
                        cuenta=cuenta_ingreso,
                        credito=detalle.subtotal,
                        detalle=f"Ingreso {concepto.nombre}",
                    )

            return comprobante

    @staticmethod
    def generar_asiento_recaudo_comercial(empresa, recaudo):
        """
        Genera asiento contable al registrar un recaudo comercial.

        DB: Banco/Caja (11xx) — ingresa dinero
        CR: Cuentas por Cobrar (13xx) — se cancela la deuda
        """
        with transaction.atomic():
            tipo_rc, _ = TipoComprobante.objects.get_or_create(
                empresa=empresa,
                codigo='RC',
                defaults={'nombre': 'Recaudo Comercial'},
            )
            tipo_rc.consecutivo_actual += 1
            tipo_rc.save()

            fecha_recaudo = recaudo.fecha_pago
            comprobante = ComprobanteContable.objects.create(
                empresa=empresa,
                tipo=tipo_rc,
                numero=tipo_rc.consecutivo_actual,
                fecha=fecha_recaudo,
                vigencia=fecha_recaudo.year if fecha_recaudo else None,
                concepto=f"Recaudo Comercial - {recaudo}",
                referencia_modulo='COMERCIAL_RECAUDO',
                referencia_id=recaudo.id,
                estado=EstadoComprobante.CONTABILIZADO,
            )

            tipo_ent = empresa.tipo

            # Débito: Banco
            config = ConfiguracionContable.objects.filter(
                empresa=empresa
            ).select_related('cuenta_banco_defecto').first()
            cuenta_banco = getattr(config, 'cuenta_banco_defecto', None) if config else None
            if not cuenta_banco:
                cuenta_banco = CatalogoContable.objects.filter(
                    codigo='111005', tipo_entidad=tipo_ent
                ).first()

            if cuenta_banco:
                AsientoContable.objects.create(
                    comprobante=comprobante,
                    cuenta=cuenta_banco,
                    debito=recaudo.valor_pagado,
                    detalle=f"Recaudo Banco {recaudo.referencia or ''}",
                )

            # Crédito: CxC
            cuenta_cxc = CatalogoContable.objects.filter(
                codigo__startswith='1305', tipo_entidad=tipo_ent
            ).first()
            if cuenta_cxc:
                AsientoContable.objects.create(
                    comprobante=comprobante,
                    cuenta=cuenta_cxc,
                    credito=recaudo.valor_pagado,
                    detalle=f"Cancelación CxC Recaudo Comercial",
                )

            return comprobante

    # ══════════════════════════════════════════════════════════════
    # CONTRATACIÓN — Contingencias NICSP
    # ══════════════════════════════════════════════════════════════

    @staticmethod
    def registrar_contingencia_contrato(empresa, contrato):
        """
        Registra una nota contable de contingencia según NICSP 19 / NIC 37
        al perfeccionar un contrato (estado → EN_EJECUCION).

        Genera un comprobante de orden (cuentas de orden clase 9)
        para reflejar el compromiso contractual.

        DB: Derechos Contingentes (91xx)
        CR: Acreedoras de Control (93xx)
        """
        with transaction.atomic():
            tipo_co, _ = TipoComprobante.objects.get_or_create(
                empresa=empresa,
                codigo='CO',
                defaults={'nombre': 'Cuentas de Orden Contractual'},
            )
            tipo_co.consecutivo_actual += 1
            tipo_co.save()

            comprobante = ComprobanteContable.objects.create(
                empresa=empresa,
                tipo=tipo_co,
                numero=tipo_co.consecutivo_actual,
                fecha=contrato.fecha_suscripcion,
                vigencia=contrato.fecha_suscripcion.year,
                concepto=f"Contingencia Contrato {contrato.numero_contrato} - {contrato.contratista}",
                referencia_modulo='CONTRATACION_CONTRATO',
                referencia_id=contrato.id,
                estado=EstadoComprobante.CONTABILIZADO,
            )

            tipo_ent = empresa.tipo

            # Cuenta de orden deudora (clase 9)
            cuenta_deudora = CatalogoContable.objects.filter(
                codigo__startswith='9105', tipo_entidad=tipo_ent
            ).first()
            cuenta_acreedora = CatalogoContable.objects.filter(
                codigo__startswith='9305', tipo_entidad=tipo_ent
            ).first()

            valor = contrato.valor_final

            if cuenta_deudora:
                AsientoContable.objects.create(
                    comprobante=comprobante,
                    cuenta=cuenta_deudora,
                    tercero=contrato.contratista,
                    debito=valor,
                    detalle=f"Contrato {contrato.numero_contrato}",
                )
            if cuenta_acreedora:
                AsientoContable.objects.create(
                    comprobante=comprobante,
                    cuenta=cuenta_acreedora,
                    tercero=contrato.contratista,
                    credito=valor,
                    detalle=f"Control Contrato {contrato.numero_contrato}",
                )

            return comprobante
