"""Event type constants para contabilidad-service.

Los nombres siguen el patrón ``contabilidad.<recurso>.<accion>.v1``.
La emisión real al outbox se realiza desde ``cont_core.event_emitter``.
"""

from __future__ import annotations

# Núcleo contable
EVENT_COMPROBANTE_CREADO = "contabilidad.comprobante.creado.v1"
EVENT_COMPROBANTE_CONTABILIZADO = "contabilidad.comprobante.contabilizado.v1"
EVENT_COMPROBANTE_ANULADO = "contabilidad.comprobante.anulado.v1"

# Libros
EVENT_LIBRO_ACTUALIZADO = "contabilidad.libro.actualizado.v1"

# Estados financieros
EVENT_ESTADO_FINANCIERO_GENERADO = "contabilidad.estado_financiero.generado.v1"

# Activos fijos
EVENT_ACTIVO_DEPRECIADO = "contabilidad.activo.depreciado.v1"

# Nómina
EVENT_NOMINA_EGRESO_CREADO = "contabilidad.nomina.egreso_creado.v1"
EVENT_NOMINA_PILA_CREADA = "contabilidad.nomina.pila_creada.v1"

# Presupuesto
EVENT_PRES_OP_CONTABILIZADA = "contabilidad.presupuesto.op_contabilizada.v1"
EVENT_PRES_PP_CONTABILIZADA = "contabilidad.presupuesto.pp_contabilizada.v1"
EVENT_PRES_INGRESO_RECONOCIDO = "contabilidad.presupuesto.ingreso_reconocido.v1"
EVENT_PRES_INGRESO_RECAUDADO = "contabilidad.presupuesto.ingreso_recaudado.v1"

# CHIP
EVENT_CHIP_BDME_GENERADO = "contabilidad.chip.bdme_generado.v1"
EVENT_CHIP_ECIC_GENERADO = "contabilidad.chip.ecic_generado.v1"
EVENT_CHIP_CAMBIOS_GENERADO = "contabilidad.chip.cambios_generado.v1"

# SIA
EVENT_SIA_F01_GENERADO = "contabilidad.sia.f01_generado.v1"
EVENT_SIA_F03_GENERADO = "contabilidad.sia.f03_generado.v1"
EVENT_SIA_F06A_GENERADO = "contabilidad.sia.f06a_generado.v1"

# SUI
EVENT_SUI_FC01_GENERADO = "contabilidad.sui.fc01_generado.v1"
EVENT_SUI_FC03_GENERADO = "contabilidad.sui.fc03_generado.v1"
EVENT_SUI_FC04_GENERADO = "contabilidad.sui.fc04_generado.v1"
EVENT_SUI_FC09_GENERADO = "contabilidad.sui.fc09_generado.v1"
EVENT_SUI_FC15_GENERADO = "contabilidad.sui.fc15_generado.v1"

# XBRL / IFE
EVENT_XBRL_R414_GENERADO = "contabilidad.xbrl.r414_generado.v1"
EVENT_IFE_GENERADO = "contabilidad.ife.generado.v1"

# Cierre anual
EVENT_CIERRE_ANUAL_EJECUTADO = "contabilidad.cierre_anual.ejecutado.v1"
EVENT_APERTURA_EJECUTADA = "contabilidad.apertura.ejecutada.v1"

ALL_EVENTS = (
    EVENT_COMPROBANTE_CREADO,
    EVENT_COMPROBANTE_CONTABILIZADO,
    EVENT_COMPROBANTE_ANULADO,
    EVENT_LIBRO_ACTUALIZADO,
    EVENT_ESTADO_FINANCIERO_GENERADO,
    EVENT_ACTIVO_DEPRECIADO,
    EVENT_NOMINA_EGRESO_CREADO,
    EVENT_NOMINA_PILA_CREADA,
    EVENT_PRES_OP_CONTABILIZADA,
    EVENT_PRES_PP_CONTABILIZADA,
    EVENT_PRES_INGRESO_RECONOCIDO,
    EVENT_PRES_INGRESO_RECAUDADO,
    EVENT_CHIP_BDME_GENERADO,
    EVENT_CHIP_ECIC_GENERADO,
    EVENT_CHIP_CAMBIOS_GENERADO,
    EVENT_SIA_F01_GENERADO,
    EVENT_SIA_F03_GENERADO,
    EVENT_SIA_F06A_GENERADO,
    EVENT_SUI_FC01_GENERADO,
    EVENT_SUI_FC03_GENERADO,
    EVENT_SUI_FC04_GENERADO,
    EVENT_SUI_FC09_GENERADO,
    EVENT_SUI_FC15_GENERADO,
    EVENT_XBRL_R414_GENERADO,
    EVENT_IFE_GENERADO,
    EVENT_CIERRE_ANUAL_EJECUTADO,
    EVENT_APERTURA_EJECUTADA,
)
