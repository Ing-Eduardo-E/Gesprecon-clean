# Spec: Retroactivo con Aportes Patronales, Deducciones Empleado y Documentos Separados

**Fecha:** 2026-03-28
**Módulo:** Nómina — Retroactivos
**Estado:** Aprobado por usuario

---

## Problema

El cálculo actual del retroactivo tiene tres deficiencias:

1. **Deducciones del empleado incompletas**: solo calcula 8% plano (`diferencia_seguridad_social`), sin desglosar 4% salud + 4% pensión, y no calcula FSP (Fondo de Solidaridad Pensional: 1% si salario > 4 SMLMV, escalonado 0.2%-1% si > 16 SMLMV).

2. **Aportes patronales no calculados**: `aporte_salud`, `aporte_pension`, `aporte_arl` existen en el modelo pero siempre quedan en 0. Faltan `aporte_caja`, `aporte_icbf`, `aporte_sena`, `aporte_esap`, `aporte_men`. El campo `total_aportes` de `SimulacionRetroactivo` nunca se popula.

3. **Un solo par de documentos presupuestales**: la nómina regular genera dos pares CDP+RP+OP+PP separados (TP1 para servicios personales, TP2 para aportes patronales/parafiscales), pero el retroactivo solo genera uno que mezcla todo. Esto no refleja correctamente la estructura presupuestal de entidades públicas colombianas.

---

## Solución

### A. Deducciones del empleado (nuevos campos en `DetalleRetroactivo`)

Calcular durante la simulación con la lógica:
- `deduccion_salud` = `diferencia_mensual × 0.04 × meses`
- `deduccion_pension` = `diferencia_mensual × 0.04 × meses`
- `fsp_solidaridad` = `diferencia_mensual × 0.01 × meses` **solo si** `salario_nuevo > 4 × SMLMV`
- `fsp_subsistencia` = `diferencia_mensual × tasa_escalonada × meses` **solo si** `salario_nuevo > 16 × SMLMV`

**Regla FSP (aprobada por el usuario):** el umbral de elegibilidad se verifica con `salario_nuevo` (el nuevo salario del empleado tras el aumento), pero la tasa se aplica sobre `diferencia_mensual × meses` (el IBC retroactivo). Esto porque si un empleado gana 5 SMLMV el FSP es obligatorio aunque el incremento retroactivo sea pequeño.

**Tasa escalonada FSP subsistencia** (igual que nómina regular):
- 16 ≤ salario/SMLMV < 17 → 0.2%
- 17 ≤ salario/SMLMV < 18 → 0.4%
- 18 ≤ salario/SMLMV < 19 → 0.6%
- 19 ≤ salario/SMLMV < 20 → 0.8%
- salario/SMLMV ≥ 20 → 1.0%

**Corrección de campos existentes:**
- `aporte_salud` y `aporte_pension` se renombran a `aporte_salud_patronal` / `aporte_pension_patronal` (eran 0, son para aportes del empleador, no del empleado).
- `diferencia_seguridad_social` pasa a calcularse como `deduccion_salud + deduccion_pension` (backward compat).
- `total_bruto` = `total_retroactivo` (diferencia salarial + auxilios).
- `total_deducciones` = `deduccion_salud + deduccion_pension + fsp_solidaridad + fsp_subsistencia`.
- `total_neto` = `total_bruto - total_deducciones`.

### B. Aportes patronales (nuevos campos en `DetalleRetroactivo`)

Usar `calcular_aportes_patronales(ibc=diferencia_mensual, clase_riesgo_arl, salario_base=salario_nuevo, smlmv)` de `calculos_nomina_service.py`. Esta función ya implementa correctamente las reglas del sector público (sin exoneración de ICBF/SENA, incluye ESAP y MEN).

Nuevos campos:
- `aporte_salud_patronal` (8.5% — antes `aporte_salud`)
- `aporte_pension_patronal` (12% — antes `aporte_pension`)
- `aporte_arl` (tasa por clase de riesgo — existía pero estaba en 0)
- `aporte_caja` (4% — nuevo)
- `aporte_icbf` (3% — nuevo)
- `aporte_sena` (0.5% sector público — nuevo)
- `aporte_esap` (0.5% — nuevo)
- `aporte_men` (1% — nuevo)
- `total_aportes_patronales` (suma de todos — nuevo)

En `SimulacionRetroactivo`:
- Poblar `total_aportes` = suma de `total_aportes_patronales` de todos los detalles.
- Agregar campo `total_deducciones_empleado` = suma de `total_deducciones` de todos los detalles.

### C. Dos pares de documentos presupuestales

**TP1 – Servicios Personales** (CDP+RP+OP+PP):
Rubros: `SALARIOS`, `AUX_TRANSPORTE`, `SUB_ALIMENTACION`
Valor: suma de `total_bruto` de todos los detalles (salario retroactivo + auxilios)

**TP2 – Aportes Patronales y Parafiscales** (CDP+RP+OP+PP):
Rubros: `SS_SALUD`, `SS_PENSION`, `SS_ARL`, `PARA_CAJA`, `PARA_ICBF`, `PARA_SENA`, `PARA_ESAP`, `PARA_MEN`
Valor: suma de `total_aportes_patronales` de todos los detalles

En `SimulacionRetroactivo` se añaden FKs para TP2:
- `cdp_patronal`, `rp_patronal`, `op_patronal`, `pp_patronal`

El comprobante de egreso (CE) se mantiene vinculado al PP del TP1 (servicios personales), con desglose de deducciones por empleado.

---

## Archivos a modificar

| Archivo | Cambio |
|---------|--------|
| `backend/apps/nomina/infrastructure/models/retroactivos.py` | Renombrar `aporte_salud`→`aporte_salud_patronal`, `aporte_pension`→`aporte_pension_patronal`; agregar 9 nuevos campos en `DetalleRetroactivo`; agregar `total_deducciones_empleado` y 4 FKs patronales en `SimulacionRetroactivo` |
| `backend/apps/nomina/migrations/0044_retroactivo_aportes_patronales.py` | Migración con RenameField + AddField |
| `backend/apps/nomina/application/use_cases/retroactivos_use_cases.py` | Agregar `_calcular_fsp_retroactivo()`; refactorizar `EjecutarSimulacionRetroactivoUseCase.ejecutar()` para calcular y guardar todos los nuevos campos |
| `backend/apps/nomina/application/services/integracion_presupuestal_retroactivo_service.py` | Refactorizar para generar TP1 + TP2 como ciclos independientes |
| `backend/apps/nomina/presentation/serializers/retroactivo_serializers.py` | Actualizar `DetalleSimulacionRetroactivoSerializer` y `SimulacionRetroactivoDetailSerializer` |
| `backend/apps/nomina/presentation/api/nomina_views.py` | Incluir `cdp_patronal`, `rp_patronal`, `op_patronal`, `pp_patronal` en respuesta de `/liquidar/` |
| `backend/apps/nomina/tests/unit/test_retroactivo_aportes_patronales.py` | Tests de la lógica de cálculo (nuevo archivo) |
| `backend/apps/nomina/tests/unit/test_retroactivo_documentos_tp2.py` | Tests del servicio de integración presupuestal TP2 (nuevo archivo) |
| `frontend/src/modules/nomina/types/prestaciones.types.ts` | Agregar campos nuevos a `DetalleSimulacionRetroactivo` y `LiquidarRetroactivoResponse` |
| `frontend/src/modules/nomina/pages/RetroactivosPage.tsx` | Step 2: columna aportes patronales; Step 3: tabla costo total; Step 4: dos grids de documentos |

**Sin cambios en:** serializer de creación, endpoints de lista, wizard Steps 1 y contrato de API de simulación.

---

## Reglas de negocio

### Clase de riesgo ARL
Si `empleado.clase_riesgo_arl` está vacío o null, usar `'I'` como defecto (igual que nómina regular en `_obtener_clase_riesgo_arl()`).

### FSP: umbral en salario_nuevo, base en diferencia_mensual
```
smlmv = ParametrosAnuales.smlmv del año de simulacion.fecha_desde
ratio = salario_nuevo / smlmv
ibc_retro = diferencia_mensual × meses_retroactivo

si ratio > 4:  fsp_solidaridad = redondear(ibc_retro × 0.01)
si ratio > 16: fsp_subsistencia = redondear(ibc_retro × tasa_escalonada)
```

### TP1: rubros de servicios personales
Cargar `ConfiguracionRubroNomina` para grupos `SALARIOS`, `AUX_TRANSPORTE` (si hay diferencia_auxilio_transporte > 0), `SUB_ALIMENTACION` (si hay diferencia_subsidio_alimentacion > 0). Si un rubro no está configurado para la vigencia, omitir ese grupo y agregar advertencia (no falla).

### TP2: rubros de aportes patronales
Cargar `ConfiguracionRubroNomina` para grupos `SS_SALUD`, `SS_PENSION`, `SS_ARL`, `PARA_CAJA`, `PARA_ICBF`, `PARA_SENA`, `PARA_ESAP`, `PARA_MEN`. Si `total_aportes_patronales == 0` (ningún empleado procesado), omitir el ciclo TP2 y agregar advertencia.

### Valor por rubro (TP1 y TP2)
Agregar todos los detalles por el campo correspondiente:
- `SALARIOS` → `sum(diferencia_mensual × meses_retroactivo)`
- `AUX_TRANSPORTE` → `sum(diferencia_auxilio_transporte)`
- `SUB_ALIMENTACION` → `sum(diferencia_subsidio_alimentacion)`
- `SS_SALUD` → `sum(aporte_salud_patronal)`
- `SS_PENSION` → `sum(aporte_pension_patronal)`
- `SS_ARL` → `sum(aporte_arl)`
- `PARA_CAJA` → `sum(aporte_caja)`
- `PARA_ICBF` → `sum(aporte_icbf)`
- `PARA_SENA` → `sum(aporte_sena)`
- `PARA_ESAP` → `sum(aporte_esap)`
- `PARA_MEN` → `sum(aporte_men)`

---

## Tests requeridos

### `test_retroactivo_aportes_patronales.py`
1. `test_deduccion_salud_pension_se_desglozan` — empleado con diferencia $500k, 3 meses → `deduccion_salud=$60k`, `deduccion_pension=$60k`, `diferencia_seguridad_social=$120k`
2. `test_fsp_no_aplica_bajo_4_smlmv` — salario_nuevo < 4 SMLMV → `fsp_solidaridad=0`, `fsp_subsistencia=0`
3. `test_fsp_solidaridad_aplica_sobre_4_smlmv` — salario_nuevo = 6 SMLMV → `fsp_solidaridad = diferencia_mensual × meses × 0.01`
4. `test_fsp_subsistencia_escalonado` — salario_nuevo = 17 SMLMV → `fsp_subsistencia = diferencia_mensual × meses × 0.004`
5. `test_aportes_patronales_correctos_sector_publico` — verifica que `aporte_icbf=3%`, `aporte_sena=0.5%`, `aporte_esap=0.5%`, `aporte_men=1%` del IBC
6. `test_total_bruto_neto_son_correctos` — `total_bruto = total_retroactivo`, `total_neto = total_bruto - total_deducciones`
7. `test_clase_riesgo_defecto_I` — empleado sin `clase_riesgo_arl` → ARL se calcula con tasa I (0.522%)

### `test_retroactivo_documentos_tp2.py`
1. `test_genera_dos_pares_cdp_rp` — servicio retorna `cdp_numero`, `cdp_patronal_numero` distintos
2. `test_tp2_usa_rubro_ss_salud` — el rubro del CDP-TP2 corresponde a `GrupoGasto.SS_SALUD`
3. `test_sin_config_tp2_agrega_advertencia` — si no hay `ConfiguracionRubroNomina` para `SS_SALUD` → resultado incluye advertencia, no lanza excepción

---

## Cambios de frontend

### `DetalleSimulacionRetroactivo` (TypeScript)
Agregar campos:
```typescript
deduccion_salud: number;
deduccion_pension: number;
fsp_solidaridad: number;
fsp_subsistencia: number;
aporte_salud_patronal: number;
aporte_pension_patronal: number;
aporte_arl: number;
aporte_caja: number;
aporte_icbf: number;
aporte_sena: number;
aporte_esap: number;
aporte_men: number;
total_aportes_patronales: number;
// total_bruto, total_deducciones, total_neto ya existen (estaban en 0, ahora se poblan)
```

### `LiquidarRetroactivoResponse` (TypeScript)
```typescript
cdp_patronal_numero?: string | null;
rp_patronal_numero?: string | null;
op_patronal_numero?: string | null;
pp_patronal_numero?: string | null;
```

### Step 2 — tabla de detalles por empleado
Agregar columna "Aportes Patronales" que muestre `total_aportes_patronales` y tooltip con desglose (ARL, ICBF, SENA…).

### Step 3 — resumen de costos
Agregar fila "Total Aportes Patronales" con suma de `total_aportes_patronales` de todos los detalles.

### Step 4 — documentos generados
Mostrar dos grids separados:
- **Servicios Personales**: CDP TP1, RP TP1, OP TP1, PP TP1, CE
- **Aportes Patronales**: CDP TP2, RP TP2, OP TP2, PP TP2

---

## Fuera de alcance

- Retención en la fuente sobre el retroactivo
- Libranzas y descuentos de nómina sobre el retroactivo
- Comprobante contable para TP2 (el CE ya existente solo cubre servicios personales)
- Historial de versiones de `DetalleRetroactivo`
