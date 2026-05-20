# GESPRECON - Consolidated Team Report (Phase 2)

**Fecha:** 2026-03-16
**Proyecto:** GESPRECON (Gestion Presupuestal y Contable)
**Equipo:** 4 agentes especializados (cleaner, type-enforcer, fetch-normalizer, test-strategist)
**Scope:** Frontend (`frontend/src/`) — React 19 + TypeScript 5.9

---

## Resumen Ejecutivo

| Agente | Hallazgos | Impacto Estimado |
|--------|-----------|-----------------|
| **cleaner** | 45 archivos muertos/huerfanos identificados | ~3,500 lineas eliminables |
| **type-enforcer** | 393 `any` en 123 archivos, 3 enums, tipos nomina duplicados | Mejora type safety en todo el frontend |
| **fetch-normalizer** | 24 hooks manuales en 20 archivos (~4,500 LOC) | -3,000 lineas (-67%), caching automatico |
| **test-strategist** | 10 test files (solo nomina), 13 modulos sin tests | Roadmap de 250 tests en 4 fases |

**Deuda tecnica total identificada:** ~8,000 lineas de codigo problematico

---

## 1. Dead Code & Archivos Huerfanos (Cleaner)

> Reporte completo: `team-report-cleaner.md`

### Hallazgos Criticos

| Hallazgo | Archivos | Lineas | Prioridad |
|----------|----------|--------|-----------|
| `modules/auth/` — stub legacy dead code, 0 importadores | 1 | 43 | ALTO |
| Scripts Python en React tree (`tmpNominaLayout.py`, `tmpFixEDV2.py`) | 2 | 111 | ALTO |
| `.tsx.backup` files (git ya los preserva) | 3 | 1,536 | ALTO |
| Directorio `src/Gesprecon/` mal ubicado | 1 dir | 428 | ALTO |
| `EnhancedForm.tsx` — 477 lineas sin importador | 1 | 477 | ALTO |
| `FechaExpedicionModal.tsx` — superseded, sin importador | 1 | 309 | ALTO |
| shadcn/ui components sin uso (aspect-ratio, carousel, drawer, etc.) | 11 | ~500 | BAJO |
| Otros componentes/hooks huerfanos | 10 | ~400 | MEDIO |
| Documentacion stale en modules/ | 14+ | ~2,000 | BAJO |

### Acciones Recomendadas (Orden de Ejecucion)

1. Eliminar `frontend/src/modules/auth/` (dead stub)
2. Eliminar 2 scripts Python del tree React
3. Eliminar 3 archivos `.tsx.backup`
4. Eliminar directorio `src/Gesprecon/`
5. Eliminar `EnhancedForm.tsx` y `FechaExpedicionModal.tsx`
6. Auditar 10 componentes huerfanos restantes con el equipo
7. Limpiar 11 shadcn/ui sin uso (re-instalables via CLI)

---

## 2. TypeScript Type Enforcement (Type-Enforcer)

> Reporte completo: `team-report-types.md`

### Estadisticas de `any`

| Metrica | Valor |
|---------|-------|
| Total ocurrencias `any` | **393** |
| Archivos afectados | **123** |
| Top offender | EmpleadoForm.tsx (40) |

### Top 5 Archivos con mas `any`

| # | Archivo | Count | Root Cause | Fix Strategy |
|---|---------|-------|------------|-------------|
| 1 | `EmpleadoForm.tsx` | 40 | Prop `empleado` acepta 2 shapes de API | Crear union type `EmpleadoInput` |
| 2 | `__tests__/setup.tsx` | 32 | Mock props sin tipado | `React.ComponentProps<typeof X>` (baja prioridad) |
| 3 | `useModificacionPresupuestal.ts` | 20 | Campos faltantes en tipos + form typing | Extender interfaces, tipar form |
| 4 | `useDocumentos.ts` | 10 | `catch (error: any)` repetido | Utility `getErrorMessage(error: unknown)` |
| 5 | `useRPs.ts` | 10 | `(error as any)?.response?.data` | `AxiosError<ApiErrorPayload>` |

### Patrones Dominantes de `any`

| Patron | ~Count | Solucion Global |
|--------|--------|-----------------|
| `catch (error: any)` / `(error as any)` | ~80 | Crear `getErrorMessage(error: unknown): string` utility |
| `(obj as any).field` | ~120 | Crear union/intersection types para API responses |
| `formField as any` (react-hook-form) | ~30 | Tipar `UseFormReturn<T>` generics correctamente |
| `zodResolver(...) as any` | ~5 | Fix compatibilidad Zod v4 / resolvers |
| `ApiResponseWithData<any>` | ~10 | Reemplazar con payload types concretos |
| `useState<any[]>` | ~10 | Usar tipos de array item correctos |

### Enums (Solo 3, no 27)

| Archivo | Enum | Reemplazo |
|---------|------|-----------|
| `superadmin.types.ts` | `SuperAdminErrorCode` | `type SuperAdminErrorCode = 'EMPRESA_NO_ENCONTRADA' \| ...` |
| `types/index.ts` | `CentroCostos` | `type CentroCostos = 'ACU' \| 'ALC' \| 'ASE' \| 'ADM' \| 'GEN'` |
| `pac.types.ts` | `FuenteFinanciacionPAC` | `type FuenteFinanciacionPAC = 'FF01' \| ... \| 'FF11'` |

### Duplicacion de Tipos Nomina

**Situacion:** `types.ts` monolitico (479 lineas, 18 tipos) coexiste con directorio `types/` (12 archivos, 120+ tipos)

| Metrica | `types.ts` | `types/` dir |
|---------|-----------|-------------|
| Tipos definidos | 18 | 120+ |
| Duplicados | 16 de 18 estan en `types/` | Es superset |
| Calidad | Campos opcionales, loose types | Union types, nested interfaces |
| Estado | Obsoleto | Actual y mas completo |

**Plan de consolidacion:**
1. Migrar tipo `Concepto` (unico en types.ts) a `types/nomina.types.ts`
2. Merge campos extra de `EmpleadosListResponse` al types/ dir
3. Resolver conflicto `ParametrosAnuales` (verificar con backend)
4. Actualizar imports de `../types` a `../types/index`
5. Eliminar `types.ts`

---

## 3. Data Fetching Normalization (Fetch-Normalizer)

> Reporte completo: `team-report-fetch.md`

### Vista General

| Metrica | Valor |
|---------|-------|
| Hooks con TanStack Query (correcto) | 42 archivos |
| Hooks con useState+useEffect manual | **24 hooks en 20 archivos** |
| LOC actual en hooks manuales | ~4,500 |
| LOC estimado post-migracion | ~1,500 |
| **Reduccion neta** | **~3,000 lineas (-67%)** |

### Anti-Patrones Encontrados

| Anti-Patron | Hooks Afectados | Impacto |
|------------|----------------|---------|
| Loading state compartido bloquea todas las operaciones | useNominaPeriodos, useEmpleados, useEmpleado | UX degradada |
| `loadedRef` hack para StrictMode | useTablaRubros, useResumenPresupuestal | Fragilidad |
| Cancelacion manual (`let cancelado = false`) | useListaCDP, useOPs | Race conditions |
| N+1 fetches (serial loop de availability) | usePresupuestoGastos, useCuentasFinalesGastos | Performance |
| Hook duplicado (`useListaCDP` duplica `useCDP`) | useListaCDP | Confusion |
| Vigencia hardcodeada `2025` | useRPDisponibles | Bug potencial |
| Copy-paste identico x5 | 5 hooks de contabilidad | Mantenibilidad |

### Orden de Migracion Priorizado

| # | Hook | Modulo | Lineas | Prioridad | Razon |
|---|------|--------|--------|-----------|-------|
| 1 | useNominaPeriodos | nomina | 267 | CRITICO | Core workflow nomina |
| 2 | useOPs | presupuestal | 163 | CRITICO | Core ciclo presupuestal |
| 3 | useCatalogosNomina | nomina | 461 | ALTO | 8 loading states, datos de referencia |
| 4 | useNominaElectronica | nomina | 465 | ALTO | 4 sub-hooks manuales |
| 5 | useEmpleados | nomina | 205 | ALTO | CRUD principal empleados |
| 6 | useEmpleado | nomina | 187 | ALTO | Quick win, detalle simple |
| 7 | useNovedades | nomina | 171 | ALTO | Workflow de aprobacion |
| 8 | useVacaciones | nomina | 167 | ALTO | Mismo patron que novedades |
| 9 | useListaCDP | presupuestal | 252 | ALTO | Duplica useCDP existente |
| 10 | 5 hooks contabilidad | contabilidad | 957 | MEDIO | Template x5, copiar patron |
| 11-17 | presupuesto hooks (7) | presupuestal | ~900 | MEDIO | N+1, loadedRef, duplicados |
| 18-24 | global/admin hooks (7) | varios | ~1,100 | BAJO | Funcionan, baja urgencia |

### Patron de Referencia Establecido

Los hooks bien migrados (`useBeneficiarios`, `useCDP`, `useDeudores`) usan:
- Query key factories como `const` exportados
- `staleTime: 5 * 60 * 1000` (5 min)
- `placeholderData: (prev) => prev` para paginacion fluida
- `toast` de sonner para feedback de mutations
- `queryClient.invalidateQueries()` post-mutation

---

## 4. Estrategia de Tests (Test-Strategist)

> Reporte completo: `team-report-tests.md`

### Estado Actual

| Metrica | Valor |
|---------|-------|
| Test files existentes | 10 (7 Vitest + 3 Playwright E2E) |
| Modulo con tests | Solo **nomina** |
| Modulos sin tests | **13** |
| Cobertura estimada | < 5% |
| Calidad de tests existentes | **Alta** (validan calculos PILA contra datos reales ASOPAGOS/SOI) |

### Mapa de Cobertura por Modulo

| Modulo | Source Files | Complejidad | Tests | Prioridad |
|--------|-------------|-------------|-------|-----------|
| **presupuestal** | 361 | Muy Alta (CDP->RP->OP->PP) | 0 | CRITICO |
| **beneficiarios** | 28 | Media (Zod validators) | 0 | ALTO |
| **contabilidad** | 76 | Alta (asientos, estados financieros) | 0 | ALTO |
| **contratacion** | 57 | Alta (workflows, docs) | 0 | MEDIO |
| **nomina** | 183 | Muy Alta | 10 files | Existente |
| **comercial** | 42 | Media | 0 | MEDIO |
| **autenticacion** | 38 | Media (JWT, roles) | 0 | MEDIO |
| **configuracion** | 18 | Baja | 0 | BAJO |
| **vigencias** | 12 | Baja | 0 | BAJO |
| **gestion-empresas** | 25 | Media | 0 | BAJO |
| **superadmin** | 20 | Media | 0 | BAJO |
| **centros-costos** | 15 | Baja | 0 | BAJO |
| **deudores** | 10 | Baja | 0 | BAJO |
| **usuarios** | 8 | Baja | 0 | BAJO |

### Top 3 Test Cases por Modulo Prioritario

**presupuestal (CRITICO):**
1. Validacion de creacion de CDP (campos requeridos, saldos disponibles)
2. Calculo de equilibrio presupuestal (gastos vs ingresos)
3. Workflow completo CDP -> RP (integracion entre sub-modulos)

**beneficiarios (ALTO):**
1. Validacion Zod de formulario beneficiario (NIT, cedula, campos requeridos)
2. CRUD service con mocks de API (crear, listar, actualizar)
3. Busqueda y filtrado de beneficiarios

**contabilidad (ALTO):**
1. Validacion de asientos contables (debito = credito)
2. Generacion de estados financieros (balance, P&L)
3. Plan de cuentas (jerarquia, codigos contables)

### Test Scaffolding Generado

El agente genero 4 archivos de test completos (~200 lineas cada uno):
1. `presupuestal/__tests__/utils/validacionesCDP.test.ts` — Validaciones CDP
2. `presupuestal/__tests__/utils/calculos.test.ts` — Calculos presupuestales
3. `presupuestal/__tests__/utils/equilibrioValidation.test.ts` — Equilibrio gastos/ingresos
4. `beneficiarios/__tests__/beneficiario.validators.test.ts` — Validacion Zod schemas

### Roadmap de Tests (4 Fases, ~6 Semanas)

| Fase | Semanas | Objetivo | Tests | Cobertura |
|------|---------|----------|-------|-----------|
| 1 | 1-2 | Business logic pura (calculos, validaciones) | ~60 | ~10% |
| 2 | 3-4 | Services + hooks (API mocking) | ~80 | ~20% |
| 3 | 5 | Componentes criticos (forms, tables) | ~60 | ~30% |
| 4 | 6 | E2E workflows (Playwright) | ~50 | ~35-40% |

### Infraestructura de Test Necesaria

- Falta `vitest.config.ts` raiz (tests usan config embebida en vite.config.ts)
- Faltan test utilities compartidos (render helpers, mock factories)
- Falta mock global de axios/api
- Setup de MSW (Mock Service Worker) recomendado para tests de hooks

---

## Plan de Ejecucion Consolidado

### Fase 0: Quick Wins (1-2 dias)
- [ ] Eliminar dead code: `modules/auth/`, scripts Python, .backup files, `src/Gesprecon/`
- [ ] Eliminar 2 componentes huerfanos grandes (EnhancedForm, FechaExpedicionModal)
- [ ] Reemplazar 3 enums con string literal unions
- [ ] Eliminar monolitico `nomina/types.ts` (migrar tipo `Concepto` primero)

### Fase 1: Type Safety (3-5 dias)
- [ ] Crear utility `getErrorMessage(error: unknown)` — elimina ~80 `any`
- [ ] Fix EmpleadoForm.tsx (40 `any`) — crear union type `EmpleadoInput`
- [ ] Fix useModificacionPresupuestal.ts (20 `any`) — extender interfaces
- [ ] Fix react-hook-form `as any` casts (~30 ocurrencias) — tipar generics

### Fase 2: Data Fetching (1-2 semanas)
- [ ] Migrar hooks CRITICOS: useNominaPeriodos, useOPs
- [ ] Migrar hooks ALTOS: useCatalogosNomina, useNominaElectronica, useEmpleados
- [ ] Eliminar useListaCDP (duplica useCDP existente)
- [ ] Migrar 5 hooks contabilidad (template x5)
- [ ] Migrar hooks restantes (presupuesto, global, admin)

### Fase 3: Testing (2-4 semanas)
- [ ] Setup infraestructura: vitest.config.ts, mock utilities, MSW
- [ ] Implementar tests presupuestal (validaciones, calculos, equilibrio)
- [ ] Implementar tests beneficiarios (validators, service, busqueda)
- [ ] Implementar tests contabilidad (asientos, estados financieros)
- [ ] E2E Playwright para workflows criticos

### Metricas de Exito

| Metrica | Actual | Objetivo |
|---------|--------|----------|
| Ocurrencias de `any` | 393 | < 50 |
| Hooks manuales | 24 | 0 |
| Archivos dead code | 45 | 0 |
| Test coverage | < 5% | 35-40% |
| LOC eliminables | ~8,000 | 0 |

---

*Reporte consolidado generado el 2026-03-16 por equipo de 4 agentes especializados*
*Reportes individuales disponibles en: team-report-cleaner.md, team-report-types.md, team-report-fetch.md, team-report-tests.md*
