# Team Report: TypeScript Type Enforcement

**Date:** 2026-03-16
**Scope:** `frontend/src/` (excluding `node_modules`, `.d.ts` files)
**Branch:** `nomina`

## Summary

| Metric | Count |
|--------|-------|
| Total `any` occurrences | **393** |
| Files with `any` | **123** |
| `enum` declarations (violating CLAUDE.md) | **3** |
| Nomina types files with duplication | **2 systems coexist** |

---

## 1. `any` Type Usages

### By File (sorted by count, highest first)

#### EmpleadoForm.tsx (nomina/components/forms) — 40 occurrences [CRITICAL]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 39 | `resolver: zodResolver(empleadoSchema) as any` | `Resolver<EmpleadoFormValues>` (fix Zod v4 resolver compat) | High |
| 80 | `(empleado as any).tipo_contrato` | Create union type `EmpleadoInput = Empleado \| EmpleadoListItem` with all accessed fields | High |
| 81 | `((empleado as any).tipo_salario \|\| 'ordinario')` | Same union type | High |
| 83-116 | 34 occurrences of `(empleado as any).field` | Same — the `empleado` prop needs a proper union/adapter type covering both API shapes | High |
| 103 | `salarioValor as any` | `TipoSalario` (after validation) | High |
| 159 | `payload as any` | `EmpleadoCreateData \| Partial<EmpleadoCreateData>` | High |
| 161 | `payload as any` | `EmpleadoCreateData` | High |
| 177 | `catalogos as any` | Define `CatalogosNomina` interface with EPS[], FondoPension[], etc. | High |
| 207 | `onSubmit as any` | Fix `SubmitHandler<EmpleadoFormValues>` type | High |

**Root cause:** The `empleado` prop accepts two different API shapes (list item vs detail). Fix by creating a normalized adapter type or union type.

---

#### setup.tsx (nomina/components/__tests__) — 32 occurrences [LOW]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 32-210 | `({ children, ...props }: any)` for 32 mock components (Button, Input, Label, Select, Card, Dialog, Table, Tabs, etc.) | `React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>` | Low |

**Root cause:** Test mocks for UI components. Low priority since it's test infrastructure, but should use `React.ComponentProps<typeof OriginalComponent>`.

---

#### useModificacionPresupuestal.ts — 20 occurrences [HIGH]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 83 | `zodResolver(modificacionSchema) as any` | `Resolver<ModificacionFormValues>` | High |
| 302 | `(rubro: any) => ({...})` | `RubroIngresoAfectado` (from modificaciones.types) | High |
| 314 | `(modificacion as any).detalles` | Add `detalles` to `ModificacionPresupuestal` type | High |
| 314, 318, 331, 344 | `(d: any) => d.presupuesto_afectado` | `DetalleModificacion` interface | High |
| 319, 332, 345 | `(detalle: any) => ({...})` | `DetalleModificacion` | High |
| 368 | `(modificacion as any).es_modificacion_compuesta` | Add field to type | High |
| 629 | `const dto: any = {...}` | `ModificacionDTO` or `CrearModificacionData` | High |
| 682 | `formData as any` | `ActualizarModificacionData` | High |
| 684 | `formData as any` | `CrearModificacionData` | High |
| 696 | `error: any` | `AxiosError \| Error` | Medium |
| 715 | `form as any` | Fix `UseFormReturn<ModificacionFormValues>` | High |
| 735-749 | `agregarIngreso as any` (6x) | Fix `UseFieldArrayAppend<ModificacionFormValues>` types | High |

---

#### useDocumentos.ts (contratacion) — 10 occurrences [MEDIUM]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 109, 138, 167, 189, 213, 237, 276, 308, 339 | `onError: (error: any) => {` | `AxiosError<{ detail?: string }>` | Medium |
| 252 | `contenido_json?: any` | `Record<string, unknown>` or specific document schema | Medium |

---

#### useRPs.ts — 10 occurrences [MEDIUM]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 118, 183 | `const axiosError = error as any` | `AxiosError<{ detail?: string; error?: string }>` | Medium |
| 215, 246, 274, 326, 380, 405 | `(error as any)?.response?.data?.detail` | `AxiosError<{ detail?: string }>` | Medium |
| 360 | `const result = resultado as any` | Type the mutation result properly | Medium |
| 369 | `const err = error as any` | `AxiosError` | Medium |

---

#### usuarios.service.ts — 9 occurrences [MEDIUM]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 105-106 | `ApiResponseWithData<any>` (asignarPermiso) | `ApiResponseWithData<PermisoUsuario>` | Medium |
| 120-121 | `ApiResponseWithData<any>` (removerPermiso) | `ApiResponseWithData<void>` | Medium |
| 156 | `ApiResponseWithData<any>` (obtenerPermisos) | `ApiResponseWithData<PermisoUsuario[]>` | Medium |
| 198-199 | `ApiResponseWithData<any>` (asignarRol) | `ApiResponseWithData<RolUsuario>` | Medium |
| 212-213 | `ApiResponseWithData<any>` (removerTodosPermisos) | `ApiResponseWithData<void>` | Medium |

---

#### EmpleadoDetailView.tsx — 8 occurrences [MEDIUM]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 18 | `useState<any[]>([])` (historicoSalarios) | `HistoricoSalario[]` (from types/empleado.types) | Medium |
| 19 | `useState<any[]>([])` (historicoCargos) | `HistoricoCargo[]` | Medium |
| 20 | `useState<any[]>([])` (nominas) | `NominaEmpleadoListItem[]` | Medium |
| 93, 95 | `(empleado as any).email`, `.telefono` | Add to `Empleado` interface or use correct field path | Medium |
| 142 | `(h: any)` | `HistoricoSalario` | Medium |
| 183 | `(h: any)` | `HistoricoCargo` | Medium |
| 222 | `(n: any)` | `NominaEmpleadoListItem` | Medium |

---

#### EmpleadoManagementPage.tsx — 7 occurrences [MEDIUM]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 100 | `(e: any) => [...]` | `EmpleadoListItem` | Medium |
| 104 | `(c: any) => ...` | `string \| number \| null` | Low |
| 266-293 | `(empleadosData as any)?.activos` (5x) | Extend `EmpleadoListResponse` with `activos`, `nomina_total`, `costo_total` | Medium |

---

#### EditarRPForm.tsx — 7 occurrences [MEDIUM]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 108 | `(rp as any).beneficiario_info` | Add `beneficiario_info` to `RP` type | Medium |
| 111 | `return beneficiarioInfo as any` | `BeneficiarioInfo` interface | Medium |
| 124 | `{} as any` | Proper default `BeneficiarioInfo` | Medium |
| 523-526 | `control as any`, `watch as any`, `setValue as any`, `errors as any` | Fix form generic types `UseFormReturn<RPFormValues>` | Medium |

---

#### useCrearRPForm.ts — 7 occurrences [MEDIUM]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 57-63 | `(diasLaboralesRaw as any).lunes` (7x) | Define `DiasLaborales` interface: `{ lunes: boolean; martes: boolean; ... }` | Medium |

---

#### SelectorRubro.tsx — 7 occurrences [MEDIUM]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 40, 72, 79, 130, 148, 171, 189 | `` `${basePath}.${index}.field` as any `` | Fix with `Path<FormValues>` from react-hook-form or widen form type | Medium |

---

#### PlanCuentasPage.tsx — 10 occurrences [MEDIUM]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 44 | `async (datos: any)` | `CuentaContableFormData` | Medium |
| 55 | `catch (err: any)` | `AxiosError \| Error` | Medium |
| 140-162 | `(c as any).codigo_completo` (8x) | Define `CuentaContable` interface with all fields | Medium |

---

#### performance.ts (nomina/utils) — 6 occurrences [LOW]

| Line | Code | Proposed Type | Priority |
|------|------|---------------|----------|
| 10 | `<T extends (...args: any[]) => any>` | `<T extends (...args: unknown[]) => unknown>` | Low |
| 26 | `<T extends (...args: any[]) => any>` | Same | Low |
| 46 | `<T extends (...args: any[]) => any>` | Same | Low |
| 237 | `<T extends (...args: any[]) => any>` | Same | Low |
| 261 | `useRef<any>(null)` | `useRef<EChartsType>(null)` (from echarts) | Low |
| 277 | `(chartInstance: any)` | `EChartsType` | Low |

---

#### Remaining Files (5 or fewer `any` each)

| File | Count | Primary Pattern | Proposed Fix |
|------|-------|-----------------|-------------|
| `contratacion/contratos/hooks/useContratos.ts` | 6 | `(error: any)` | `AxiosError` |
| `contratacion/procesos/services/procesoService.ts` | 6 | `(error as any)` | `AxiosError` |
| `presupuestal/modificaciones/hooks/useModificaciones.ts` | 5 | `catch (error: any)`, `as any` | `AxiosError`, proper types |
| `nomina/components/forms/EmpleadoFormTabs.tsx` | 5 | `(props as any).field` | Fix component props interface |
| `presupuestal/presupuesto/pages/RubrosPresupuestalesPage.tsx` | 5 | `(rubro as any).field` | Define `RubroPresupuestal` properly |
| `ImportarDeudoresModal.tsx` | 5 | `any[]`, `as any` | Define import row types |
| `presupuestal/presupuesto/components/forms/FormularioReportesPresupuestales.tsx` | 4 | `data as any` | Proper report data types |
| `contabilidad/components/plan-cuentas/PlanCuentasForm.tsx` | 4 | `as any` | `CuentaContable` type |
| `contabilidad/components/asientos-contables/AsientoContableForm.tsx` | 4 | `as any` | `AsientoContable` form type |
| `presupuestal/obligaciones/components/ObligacionesModule.tsx` | 4 | `as any` | Fix component props |
| `nomina/pages/PlanillasPage.tsx` | 4 | `as any` | Planilla types |
| `IACompletarEstudioModal.tsx` | 3 | `error: any`, `as any` | `AxiosError`, response type |
| `presupuestal/obligaciones/hooks/useObligaciones.ts` | 6 | `error as any` | `AxiosError` |
| `presupuestal/obligaciones/hooks/useCronogramaOP.ts` | 3 | `error as any` | `AxiosError` |
| `useCertificaciones.ts` | 3 | `error as any` | `AxiosError` |
| `LiquidacionesDetallePage.tsx` | 3 | `as any` | Nomina types |
| `MatrizPilaPage.tsx` | 3 | `as any` | PILA types |
| `PeriodoNominaPage.tsx` | 3 | `as any` | PeriodoNomina types |
| `PrestacionesPage.tsx` | 3 | `as any` | Prestaciones types |
| `presupuesto.types.ts` | 3 | `any` in type defs | Define concrete types |
| `disponibilidades/utils/listaCdpUtils.ts` | 3 | `as any` | CDP types |
| `authService.ts` | 3 | `catch (error: any)` | `AxiosError` |
| `beneficiarios/hooks/useBeneficiarios.ts` | 3 | `error as any` | `AxiosError` |
| `RetroactivosPage.tsx` | 6 | `as any` | Retroactivo types |
| `cronogramaService.ts` | 3 | `as any` | Cronograma types |
| All remaining 63 files | 1-2 each | Mixed | Various |

### Statistics

- **Total `any` occurrences:** 393
- **Files affected:** 123
- **Top 5 offenders:**
  1. `nomina/components/forms/EmpleadoForm.tsx` — 40
  2. `nomina/components/__tests__/setup.tsx` — 32
  3. `presupuestal/modificaciones/hooks/useModificacionPresupuestal.ts` — 20
  4. `contratacion/documentos/hooks/useDocumentos.ts` — 10
  5. `presupuestal/registros/hooks/useRPs.ts` — 10

### Common `any` Patterns

| Pattern | Count (approx.) | Fix Strategy |
|---------|---------|--------------|
| `catch (error: any)` / `(error as any)` | ~80 | Use `AxiosError<ApiErrorPayload>` or `unknown` + type guard |
| `(obj as any).field` (accessing untyped fields) | ~120 | Create proper union/intersection types for API responses |
| `zodResolver(...) as any` | ~5 | Fix Zod v4 / react-hook-form resolver compatibility types |
| `formField as any` (react-hook-form) | ~30 | Properly type `UseFormReturn<T>` generics |
| `ApiResponseWithData<any>` | ~10 | Replace with concrete response payload types |
| `useState<any[]>` | ~10 | Use proper array item types |
| Test mock props `(...props: any)` | ~32 | Use `React.ComponentProps<typeof X>` |

---

## 2. `enum` Violations

CLAUDE.md states: **"Never use `enum` - use string literal unions"**

| File | Line | Enum Name | Values | Proposed Replacement | Priority |
|------|------|-----------|--------|---------------------|----------|
| `src/modules/superadmin/types/superadmin.types.ts` | 219 | `SuperAdminErrorCode` | `EMPRESA_NO_ENCONTRADA`, `EMPRESA_YA_EXISTE`, `ADMIN_YA_EXISTE`, `SIN_PERMISOS_SUPERADMIN`, `ERROR_CREAR_VIGENCIA`, `ERROR_CREAR_ADMIN` | `type SuperAdminErrorCode = 'EMPRESA_NO_ENCONTRADA' \| 'EMPRESA_YA_EXISTE' \| 'ADMIN_YA_EXISTE' \| 'SIN_PERMISOS_SUPERADMIN' \| 'ERROR_CREAR_VIGENCIA' \| 'ERROR_CREAR_ADMIN';` | Medium |
| `src/types/index.ts` | 23 | `CentroCostos` | `ACU = 'ACU'`, `ALC = 'ALC'`, `ASE = 'ASE'`, `ADM = 'ADM'`, `GEN = 'GEN'` | `type CentroCostos = 'ACU' \| 'ALC' \| 'ASE' \| 'ADM' \| 'GEN';` | Medium |
| `src/modules/presupuestal/pagos/types/pac.types.ts` | 1 | `FuenteFinanciacionPAC` | `FF01` through `FF11` | `type FuenteFinanciacionPAC = 'FF01' \| 'FF02' \| 'FF03' \| 'FF04' \| 'FF05' \| 'FF06' \| 'FF07' \| 'FF08' \| 'FF09' \| 'FF10' \| 'FF11';` | Medium |

**Note:** All 3 enums are string enums, making the migration to union types straightforward since runtime values are the same.

For `CentroCostos`, also update the `CentroCostosInfo` interface that references it:
```typescript
interface CentroCostosInfo {
  codigo: CentroCostos  // still works after migration
  nombre: string
  descripcion?: string
}
```

---

## 3. Nomina Types Duplication

### Monolithic `types.ts` Analysis

**File:** `frontend/src/modules/nomina/types.ts`
**Lines:** 479
**Types defined:** 18 interfaces, 1 generic type

| Type | Lines | Description |
|------|-------|-------------|
| `EPS` | 7-13 | Basic EPS entity |
| `FondoPension` | 15-22 | Basic pension fund |
| `FondoCesantias` | 24-30 | Basic severance fund |
| `CajaCompensacion` | 32-38 | Basic compensation fund |
| `ARL` | 40-46 | Basic ARL entity |
| `BancoNomina` | 48-53 | Basic bank entity |
| `ConfiguracionNomina` | 55-64 | Simple config (7 fields) |
| `Empleado` | 66-148 | Full employee (83 fields, many deprecated) |
| `PeriodoNomina` | 150-188 | Period with presupuestal integration fields |
| `DetalleNomina` | 190-259 | Employee payroll detail (flat structure) |
| `Novedad` | 261-284 | Simple novedad (24 fields) |
| `Concepto` | 286-295 | Payroll concept |
| `HistorialSalario` | 297-307 | Salary history |
| `HistorialCargo` | 309-319 | Position history |
| `EmpleadoFormData` | 322-368 | Employee form DTO |
| `PeriodoNominaFormData` | 370-377 | Period form DTO |
| `ParametrosAnuales` | 385-450 | Annual parameters (detailed with JSDoc) |
| `NovedadFormData` | 452-464 | Novedad form DTO |
| `PaginatedResponse<T>` | 467-472 | Generic pagination |
| `EmpleadosListResponse` | 474-478 | Extended paginated response |

### `types/` Directory Analysis

**Directory:** `frontend/src/modules/nomina/types/`
**Files:** 12
**Total types:** ~120+ interfaces/types

| File | Lines | Types Defined |
|------|-------|---------------|
| `index.ts` | 250 | Re-exports from all other files |
| `empleado.types.ts` | 405 | 19 interfaces + 3 type aliases + 5 const arrays |
| `nomina.types.ts` | 532 | 16 interfaces + 2 type aliases + 4 const arrays |
| `novedad.types.ts` | 472 | 12 interfaces + 8 type aliases + 8 const arrays |
| `prestaciones.types.ts` | 348 | 15 interfaces + 6 type aliases + 5 const arrays |
| `reportes.types.ts` | 458 | 17 interfaces + 3 const arrays |
| `preparacion.types.ts` | 339 | 22 interfaces + 6 type aliases |
| `nominaElectronica.types.ts` | 328 | 12 interfaces + 4 type aliases + 6 const arrays + 2 helpers |
| `integration.types.ts` | 393 | 12 interfaces + 1 const object + 1 type alias |
| `aportes.types.ts` | 150 | 7 interfaces + 3 type aliases + 1 const |
| `aportesPILA.types.ts` | 109 | 5 interfaces + 4 type aliases + 1 const |
| `entidadesSeguridadSocial.types.ts` | 205 | 12 interfaces + 3 type aliases + 5 mapper functions |

### Duplication Matrix

| Type Name | In `types.ts`? | In `types/` dir? | Which is newer/better? | Action |
|-----------|---------------|-----------------|----------------------|--------|
| **EPS** | Yes (7 fields, `activa?: boolean`) | Yes, `empleado.types.ts` (5 fields, `activo: boolean`) | `types/` — stricter typing | DELETE from `types.ts` |
| **FondoPension** | Yes (6 fields, `tipo?: string`) | Yes, `empleado.types.ts` (6 fields, `tipo: 'privado' \| 'publico'`) | `types/` — discriminated type | DELETE from `types.ts` |
| **FondoCesantias** | Yes (5 fields) | Yes, `empleado.types.ts` (5 fields) | `types/` — `activo: boolean` (not optional) | DELETE from `types.ts` |
| **CajaCompensacion** | Yes (5 fields) | Yes, `empleado.types.ts` (6 fields, +`porcentaje`) | `types/` — more complete | DELETE from `types.ts` |
| **ARL** | Yes (5 fields) | Yes, `empleado.types.ts` (5 fields) | `types/` — stricter | DELETE from `types.ts` |
| **BancoNomina** | Yes (4 fields) | Yes, `empleado.types.ts` (5 fields, +`codigo_ach`) | `types/` — more complete | DELETE from `types.ts` |
| **ConfiguracionNomina** | Yes (7 fields, minimal) | Yes, `nomina.types.ts` (32 fields, comprehensive) | `types/` — vastly more complete | DELETE from `types.ts` |
| **Empleado** | Yes (83 fields, deprecated aliases) | Yes, `empleado.types.ts` (45 fields, clean with nested types) | `types/` — modern DDD structure with `DatosPersonales`, `InformacionContractual`, etc. | DELETE from `types.ts` |
| **PeriodoNomina** | Yes (37 fields, flat) | Yes, `nomina.types.ts` (54 fields, with `TipoNomina` union) | `types/` — stricter with literal unions | DELETE from `types.ts` |
| **DetalleNomina** | Yes (flat structure) | No direct equivalent; replaced by `NominaEmpleado` in `nomina.types.ts` with nested `DevengadosDetalle`, `DeduccionesDetalle` etc. | `types/` — richer decomposed structure | DELETE from `types.ts` |
| **Novedad** | Yes (24 fields, loose `tipo: string`) | Yes, `novedad.types.ts` (40 fields, strict `tipo: TipoNovedadType`) | `types/` — significantly more complete | DELETE from `types.ts` |
| **Concepto** | Yes (6 fields) | No equivalent | Unique to `types.ts` | MIGRATE to `types/nomina.types.ts` |
| **HistorialSalario** | Yes (7 fields) | Similar: `HistoricoSalario` in `empleado.types.ts` (7 fields, different field names) | `types/` — uses `fecha_desde`/`fecha_hasta` vs `fecha_cambio` | CONSOLIDATE (names differ) |
| **HistorialCargo** | Yes (7 fields) | Similar: `HistoricoCargo` in `empleado.types.ts` (7 fields, different field names) | `types/` — same pattern as salario | CONSOLIDATE |
| **EmpleadoFormData** | Yes (30 fields) | Equivalent: `EmpleadoCreateData` in `empleado.types.ts` (30 fields) | `types/` — uses nested types | DELETE from `types.ts` |
| **PeriodoNominaFormData** | Yes (6 fields) | Yes, `PeriodoNominaCreateData` in `nomina.types.ts` (10 fields) | `types/` — more complete | DELETE from `types.ts` |
| **ParametrosAnuales** | Yes (28 fields, detailed JSDoc) | Yes, `nomina.types.ts` (23 fields, different schema) | **CONFLICT** — different field sets entirely. `types.ts` has SS rates (tasa_salud_empleado, etc.), `types/` has FSP thresholds. Likely represent different backend serializers. | INVESTIGATE backend, keep both or merge |
| **NovedadFormData** | Yes (11 fields) | Yes, `NovedadCreateData` in `novedad.types.ts` (19 fields) | `types/` — more complete | DELETE from `types.ts` |
| **PaginatedResponse\<T\>** | Yes | Yes, `empleado.types.ts` | Both equivalent | DELETE from `types.ts` |
| **EmpleadosListResponse** | Yes (extends with 3 extra fields) | Yes, `empleado.types.ts` (simple alias) | `types.ts` has extra fields `activos`, `nomina_total`, `costo_total` | MERGE: add fields to `types/` version |

### Types Unique to `types/` Directory (NOT in monolithic file)

These are all newer, well-structured types that only exist in the `types/` directory:

- **empleado.types.ts:** `PersonaACargo`, `DatosPersonales`, `InformacionContractual`, `InformacionSeguridadSocial`, `InformacionBancaria`, `TiempoServicio`, `EmpleadoListItem`, `EmpleadoFilters`, `CambioSalarioData`, `CambioCargoData`, `RetiroEmpleadoData`, `PaginationInfo`, `TipoContrato`, `CategoriaEmpleado`, `EstadoEmpleado`, + 5 const arrays
- **nomina.types.ts:** `PeriodoNominaListItem`, `PeriodoNominaFilters`, `ResumenPeriodo`, `DetalleDevengado`, `DetalleDeduccion`, `ProvisionPrestacion`, `DevengadosDetalle`, `DeduccionesDetalle`, `AportesPatronalesDetalle`, `ProvisionesDetalle`, `NominaEmpleado`, `NominaEmpleadoListItem`, `ResumenNominaEmpleado`, `CalcularNominaData`, `DashboardNomina`, + const arrays
- **novedad.types.ts:** `NovedadListItem`, `NovedadFilters`, `DeduccionFija`, `Prestamo`, `Embargo`, + all create data types + 8 const arrays
- **prestaciones.types.ts:** 15 interfaces for prestaciones, vacaciones, retroactivos
- **reportes.types.ts:** 17 interfaces for PILA, banco, desprendibles, provisiones, etc.
- **preparacion.types.ts:** 22 interfaces for preparacion flow, CDPs, licencias
- **nominaElectronica.types.ts:** 12 interfaces for DIAN electronic payroll
- **integration.types.ts:** 12 interfaces for cross-module integration
- **aportes.types.ts:** 7 interfaces for SS contribution calculations
- **aportesPILA.types.ts:** 5 interfaces for PILA standard
- **entidadesSeguridadSocial.types.ts:** 12 interfaces with API response mappers

### Consolidation Recommendation

**Strategy: Delete monolithic `types.ts`, migrate unique types to `types/` directory.**

**Step-by-step plan:**

1. **Migrate `Concepto` type** from `types.ts` to `types/nomina.types.ts` (it's the only type unique to the monolithic file that's not duplicated)

2. **Merge `EmpleadosListResponse`** extra fields (`activos`, `nomina_total`, `costo_total`) into `types/empleado.types.ts` version

3. **Resolve `ParametrosAnuales` conflict:**
   - The two versions have different field sets (SS rates vs FSP thresholds)
   - Check the Django `ParametrosAnuales` model to determine which is correct
   - Likely both are partial views — merge into one comprehensive type in `types/nomina.types.ts`

4. **Resolve `HistorialSalario`/`HistoricoSalario` naming:**
   - `types.ts` uses `HistorialSalario` with `fecha_cambio`, `salario_anterior`, `salario_nuevo`, `motivo`
   - `types/` uses `HistoricoSalario` with `fecha_desde`, `fecha_hasta`, `diferencia`, `porcentaje_cambio`
   - These likely correspond to different API endpoints — keep both with clear names, or verify with backend

5. **Update all imports** from `../types` or `../../types` to `../types/index` (the barrel file)
   - Search: `from '../types'` or `from '../../types'` in nomina module
   - Replace with: `from '../types/index'` or specific submodule

6. **Delete `types.ts`** after all imports are migrated

7. **Verify no runtime breakage** by running `npm run build:check`

**Estimated effort:** 2-3 hours for a developer familiar with the codebase.

---

## Recommended Actions (Priority Order)

### P0 — Critical (blocks type safety)
1. **Fix `EmpleadoForm.tsx` (40 `any`):** Create a union type `EmpleadoInput = Empleado | EmpleadoListItem` or a normalized adapter. This single file accounts for 10% of all `any` usages.
2. **Fix `useModificacionPresupuestal.ts` (20 `any`):** Add missing fields to `ModificacionPresupuestal` type, type the form properly.

### P1 — High (significant type holes)
3. **Create `AxiosErrorHandler` utility:** ~80 occurrences of `catch (error: any)` / `(error as any)` across hooks. Create a typed error handler:
   ```typescript
   function getErrorMessage(error: unknown): string {
     if (isAxiosError(error)) return error.response?.data?.detail || error.message;
     if (error instanceof Error) return error.message;
     return 'Error desconocido';
   }
   ```
4. **Fix react-hook-form `as any` casts (~35 occurrences):** Ensure `zodResolver` return type matches `Resolver<T>`. This may require updating `@hookform/resolvers` or adding a typed wrapper.
5. **Replace 3 `enum` declarations** with string literal unions per CLAUDE.md convention.

### P2 — Medium (improves DX)
6. **Type `usuarios.service.ts`** responses (9 `any` → proper permission/role types).
7. **Consolidate nomina types:** Execute the step-by-step plan above to eliminate the dual type system.
8. **Fix `PlanCuentasPage.tsx`:** Define `CuentaContable` interface to replace 10 `as any` casts.
9. **Type `EmpleadoDetailView.tsx`:** Replace `any[]` state with proper types from `types/`.

### P3 — Low (nice to have)
10. **Fix test mocks in `setup.tsx`** (32 `any`): Use `React.ComponentProps` for mock components.
11. **Fix `performance.ts` utility generics:** Replace `any` with `unknown` in generic constraints.
12. **Audit remaining 63 single-occurrence files** for quick wins.

---

*Generated by type-enforcer agent on 2026-03-16*
