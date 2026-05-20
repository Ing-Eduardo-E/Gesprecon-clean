# Resumen de Corrección CDP-RP
**Fecha:** 2026-01-12
**Rama:** develop

## Problema Identificado
CDP y RP estaban **duplicando** el valor ejecutado en los rubros presupuestales:
- CDP.certificar() afectaba ubro.ejecutado ❌
- RP.expedir() también afectaba ubro.ejecutado ❌
- **Resultado:** Ejecutado = CDP + RP (DUPLICADO)

## Solución Implementada (Opción A)
- **CDP:** Solo certifica disponibilidad, NO afecta saldos
- **RP:** Compromete recursos, SÍ afecta saldos cuando se expide

## Cambios Realizados

### 1. Código Modificado
- **cdp_model.py**
  - certificar(): Eliminada afectación de saldos
  - nular(): Eliminada liberación + validación de RPs activos
  
- **rp_model.py**
  - nular(): Agregada liberación de saldos cuando estado=EXPEDIDO

### 2. Script de Corrección
- Archivo: corregir_saldos_rubros_cdp_rp.py
- **Rubros procesados:** 26
- **Rubros corregidos:** 25
- **Total liberado:** \,168,542.94

### 3. Pruebas Realizadas
- ✅ TEST 1: CDP NO afecta ejecutado al certificar
- ✅ TEST 2: RP SÍ afecta ejecutado al expedir
- ✅ TEST 3: Anular RP libera saldos correctamente

## Estado Actual
- [x] Código corregido y committed
- [x] Datos corregidos con script
- [x] Pruebas ejecutadas exitosamente
- [x] Documentación generada
- [ ] Pendiente: Push a remoto

## Archivos Generados
- corregir_saldos_rubros_cdp_rp.py - Script de corrección
- 	est_flujo_cdp_rp.py - Script de pruebas
- CORRECCION_CDP_RP_FLUJO_PRESUPUESTAL.md - Documentación completa
- eporte_correccion_saldos_20260112_091459.txt - Reporte detallado

## Conclusión
✅ El bug crítico ha sido corregido exitosamente
✅ Los saldos están ahora consistentes con la realidad presupuestal
✅ El flujo CDP → RP funciona correctamente según Decreto 111/1996
