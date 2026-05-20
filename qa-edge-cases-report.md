# QA Edge Cases Report — Flujo Post-Aprobación Nómina

**Fecha:** 2025-03-16  
**Branch:** `nomina`  
**Archivos revisados:**
- `backend/apps/nomina/application/services/integracion_presupuestal_service.py`
- `backend/apps/contabilidad/domain/services/generador_comprobante_pila.py`

---

## 1. Empleado sin beneficiario

### `_generar_comprobante_egreso()`
- ✅ Usa `getattr(nom.empleado, 'beneficiario', None)` + `if not beneficiario: continue`
- ⚠️ **Fix aplicado:** Faltaba `logger.warning` al omitir (PILA sí lo tenía). Agregado.

### `GeneradorComprobantePILA.generar()`
- ✅ Usa `getattr(nom.empleado, 'beneficiario', None)` + `if not beneficiario: continue`
- ✅ Incluye `logger.warning('Empleado %s sin beneficiario, omitiendo en PILA', ...)`

**Resultado:** Ambos omiten al empleado sin beneficiario sin crashear el flujo. ✅

---

## 2. Doble aprobación / Idempotencia

### `generar_op_y_pp()`
- ✅ Verifica OPs previas activas: `ObligacionPresupuestal.objects.filter(rp__in=rps).exclude(estado=EstadoOP.ANULADA)`
- ✅ Si existen → `raise ValueError` (impide duplicados)

### `_generar_comprobante_egreso()`
- ✅ Verifica existente: `ComprobanteEgresoNomina.objects.filter(periodo_nomina=periodo).exclude(estado=EstadoEgresoNomina.ANULADO).first()`
- ✅ Si existe → retorna existente con log info

### `GeneradorComprobantePILA.generar()`
- ✅ Verifica existente: `ComprobantePagoPILA.objects.filter(periodo_nomina=periodo).exclude(estado=EstadoPILA.ANULADO).first()`
- ✅ Si existe → retorna existente con log info

**Resultado:** Los 3 componentes son idempotentes. En caso de doble llamada a `orquestar_post_aprobacion()`, `generar_op_y_pp()` lanza ValueError (correcto — el caller debe manejar este caso). ✅

---

## 3. Período con 0 empleados

### `generar_op_y_pp()`
- ✅ Sin RPs → `raise ValueError('El período no tiene RPs asociados...')`
- Si hay RPs pero 0 nóminas: las OPs/PPs se generan desde los RPs (tienen valores de la fase CDP/RP). Correcto.

### `_generar_comprobante_egreso()` y `GeneradorComprobantePILA.generar()`
- ⚠️ **Fix aplicado:** Ambos creaban cabecera con totales 0 sin advertir. Agregado `logger.warning` cuando `detalles` queda vacío (0 empleados con beneficiario).
- La cabecera se crea de todas formas (comportamiento intencional — registra el evento).

**Resultado:** Se genera cabecera vacía pero ahora se advierte. ✅ con warning.

---

## 4. Try/except demasiado amplios en `orquestar_post_aprobacion()`

### Paso 1 — `generar_op_y_pp()`
- ✅ Sin try/except — ValueError y otros errores propagan correctamente. Correcto: este paso es crítico.

### Paso 2 — `_generar_comprobante_egreso()`
- Catch `Exception` (amplio) → agrega a advertencias + `logger.warning`
- ⚠️ **Fix aplicado:** Agregado `exc_info=True` al logger para conservar stack trace
- El catch amplio es intencional: fallar aquí no debe impedir PILA

### Paso 3 — `GeneradorComprobantePILA.generar()`
- Catch `Exception` (amplio) → agrega a advertencias + `logger.warning`
- ⚠️ **Fix aplicado:** Agregado `exc_info=True` al logger para conservar stack trace
- El catch amplio es intencional: este paso es accesorio

### ¿Advertencias llegan al caller?
- ✅ Sí. Se retornan en `dict['advertencias']`. Los 3 pasos acumulan en la misma lista.

---

## 5. `confirmar_pago()` lanza ValidationError

En `generar_op_y_pp()`, después de crear PP:
- ✅ `pp.confirmar_pago(usuario)` está en try/except `(ValidationError, Exception)`
- ✅ Si falla → advertencia + logger.warning
- ✅ PP se agrega a `pps_creados` **después** del try/except, independientemente del resultado
- ✅ El PP queda creado (ELABORADO) aunque no se confirme (PAGADO). Correcto.

Mismo patrón para `op.causar(usuario)`:
- ✅ En try/except → advertencia si falla, OP se agrega siempre

---

## Resumen de Fixes Aplicados

| # | Archivo | Fix | Líneas |
|---|---------|-----|--------|
| 1 | `integracion_presupuestal_service.py` | `logger.warning` para empleado sin beneficiario en `_generar_comprobante_egreso` | ~813 |
| 2 | `integracion_presupuestal_service.py` | `logger.warning` cuando egreso tiene 0 detalles | ~854 |
| 3 | `integracion_presupuestal_service.py` | `exc_info=True` en logging de egreso (paso 2 orquestación) | ~728 |
| 4 | `integracion_presupuestal_service.py` | `exc_info=True` en logging de PILA (paso 3 orquestación) | ~748 |
| 5 | `generador_comprobante_pila.py` | `logger.warning` cuando PILA comprobante tiene 0 detalles | ~126 |

**Todos los fixes son defensivos mínimos (logging/warnings). No se modificó lógica de negocio.**

---

## Edge Cases No Encontrados (OK)

- ✅ `ops_creados[0]` / `pps_creados[0]` al vincular al período: seguro porque `rps` se valida no vacío antes del loop
- ✅ `pps[0] if pps else None` en egreso: maneja lista vacía
- ✅ `pago_presupuestal` es opcional en PILA generator
- ✅ `@transaction.atomic` en `orquestar_post_aprobacion` y `GeneradorComprobantePILA.generar`: rollback correcto si falla
