# Team Report: Data Fetching Normalization

## Summary

- **Hooks using TanStack Query (useQuery/useMutation):** 42 files
- **Hooks using manual useState+useEffect fetching:** 24 hooks identified across 20 files
- **Estimated lines of boilerplate that would be eliminated:** ~1,800 lines
- **Modules affected:** nomina (6), presupuestal (9), contabilidad (5), gestion-empresas (2), superadmin (2), configuracion (1), global (1)

## Reference Pattern

The project has excellent TanStack Query conventions established in `useBeneficiarios.ts` and `useCDP.ts`:

```typescript
// 1. Query key factory with hierarchical keys
export const beneficiariosQueryKeys = {
  all: ['beneficiarios'] as const,
  lists: () => [...beneficiariosQueryKeys.all, 'list'] as const,
  list: (filtros: FiltrosBeneficiarios) => [...beneficiariosQueryKeys.lists(), filtros] as const,
  details: () => [...beneficiariosQueryKeys.all, 'detail'] as const,
  detail: (id: number) => [...beneficiariosQueryKeys.details(), id] as const,
}

// 2. Queries with consistent config
export function useListarBeneficiarios(filtros: FiltrosBeneficiarios = {}) {
  return useQuery({
    queryKey: beneficiariosQueryKeys.list(filtros),
    queryFn: () => beneficiariosService.listar(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (previousData) => previousData, // Smooth pagination
  })
}

// 3. Mutations with cache invalidation
export function useCrearBeneficiario() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: BeneficiarioCreate) => beneficiariosService.crear(data),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: beneficiariosQueryKeys.lists() })
      toast.success('Beneficiario creado exitosamente', { description: `${data.numero_identificacion}` })
    },
    onError: (error: unknown) => {
      const axiosError = error as any
      const mensaje = axiosError?.response?.data?.error || axiosError?.message || 'Error'
      toast.error('Error al crear beneficiario', { description: mensaje })
    },
  })
}
```

**Key conventions:**
- `staleTime: 5 * 60 * 1000` (5 min) for most data
- `refetchOnWindowFocus: false` everywhere
- `placeholderData: (previousData) => previousData` for paginated lists
- Query key factories as exported `const` objects
- `toast` from sonner for user feedback in mutations
- `queryClient.invalidateQueries()` after mutations (sometimes with 100ms setTimeout)

---

## Hooks Needing Migration

### Hook 1: useNominaPeriodos (nomina)
**Path:** `frontend/src/modules/nomina/hooks/useNominaPeriodos.ts`
**Priority:** CRITICO
**Lines:** 267

**Current Implementation:**
```typescript
export const useNominaPeriodos = (initialFilters: PeriodoNominaFilters = {}) => {
  const [state, setState] = useState<UseNominaPeriodosState>({
    periodos: [], periodoActual: null, resumen: null,
    nominasEmpleados: [], loading: false, error: null,
    pagination: { page: 1, page_size: 10, total: 0, total_pages: 0, has_next: false, has_prev: false },
  });
  const [filters, setFilters] = useState<PeriodoNominaFilters>(initialFilters);

  const cargarPeriodos = useCallback(async () => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    try {
      const response = await periodoNominaService.listar(filters);
      setState(prev => ({ ...prev, periodos: response.results, pagination: { ... }, loading: false }));
    } catch (err) { ... }
  }, [filters]);

  useEffect(() => { cargarPeriodos(); }, [cargarPeriodos]);
  // + 8 more manual async functions: crearPeriodo, calcularNomina, aprobarNomina, cerrarPeriodo, etc.
```

**Issues:**
- Massive monolithic hook combining queries and mutations in one blob of state
- No caching: every mount re-fetches
- Shared `loading` state blocks all operations when one is in progress
- No optimistic updates
- Manual refetch after every mutation (waterfall of `await cargarPeriodos()`)

**Proposed Migration:**
```typescript
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { periodoNominaService, nominaEmpleadoService } from '../services'
import type { PeriodoNominaFilters, PeriodoNominaCreateData, CalcularNominaData } from '../types'

export const nominaPeriodosKeys = {
  all: ['nomina-periodos'] as const,
  lists: () => [...nominaPeriodosKeys.all, 'list'] as const,
  list: (filtros: PeriodoNominaFilters) => [...nominaPeriodosKeys.lists(), filtros] as const,
  details: () => [...nominaPeriodosKeys.all, 'detail'] as const,
  detail: (id: number) => [...nominaPeriodosKeys.details(), id] as const,
  resumen: (id: number) => [...nominaPeriodosKeys.all, 'resumen', id] as const,
  nominas: (id: number) => [...nominaPeriodosKeys.all, 'nominas', id] as const,
}

export function useListarPeriodos(filtros: PeriodoNominaFilters = {}) {
  return useQuery({
    queryKey: nominaPeriodosKeys.list(filtros),
    queryFn: () => periodoNominaService.listar(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}

export function useObtenerPeriodo(id: number, enabled = true) {
  return useQuery({
    queryKey: nominaPeriodosKeys.detail(id),
    queryFn: () => periodoNominaService.obtener(id),
    enabled: enabled && !!id,
    staleTime: 5 * 60 * 1000,
  })
}

export function useResumenPeriodo(id: number, enabled = true) {
  return useQuery({
    queryKey: nominaPeriodosKeys.resumen(id),
    queryFn: () => periodoNominaService.obtenerResumen(id),
    enabled: enabled && !!id,
    staleTime: 2 * 60 * 1000,
  })
}

export function useNominasEmpleados(periodoId: number, enabled = true) {
  return useQuery({
    queryKey: nominaPeriodosKeys.nominas(periodoId),
    queryFn: () => periodoNominaService.obtenerNominas(periodoId),
    enabled: enabled && !!periodoId,
    staleTime: 2 * 60 * 1000,
  })
}

export function useCrearPeriodo() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: PeriodoNominaCreateData) => periodoNominaService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: nominaPeriodosKeys.lists() })
      toast.success('Periodo creado exitosamente')
    },
    onError: (err: unknown) => {
      toast.error(err instanceof Error ? err.message : 'Error al crear periodo')
    },
  })
}

export function useCalcularNomina() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data?: CalcularNominaData }) =>
      periodoNominaService.calcular(id, data || {}),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: nominaPeriodosKeys.detail(id) })
      queryClient.invalidateQueries({ queryKey: nominaPeriodosKeys.resumen(id) })
      queryClient.invalidateQueries({ queryKey: nominaPeriodosKeys.nominas(id) })
      toast.success('Nomina calculada exitosamente')
    },
    onError: (err: unknown) => {
      toast.error(err instanceof Error ? err.message : 'Error al calcular nomina')
    },
  })
}

// Similar mutations for: aprobarNomina, cerrarPeriodo, reabrirPeriodo, eliminarPeriodo
```

**Migration Notes:**
- This is the largest hook to migrate. Must be split into multiple focused hooks.
- The `descargarDesprendible` function is a download action, not a query -- keep as a plain async function or a mutation without cache invalidation.
- Pagination state moves to URL params or local component state that feeds into `useListarPeriodos(filtros)`.
- Components consuming `useNominaPeriodos` will need significant refactoring to use individual hooks.

---

### Hook 2: useOPs (presupuestal/obligaciones)
**Path:** `frontend/src/modules/presupuestal/obligaciones/hooks/useOPs.ts`
**Priority:** CRITICO
**Lines:** 163

**Current Implementation:**
```typescript
export const useOPs = (vigencia: number, filtrosIniciales: FiltrosOP = {}) => {
  const [ops, setOps] = useState<ObligacionPresupuestal[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [totalOps, setTotalOps] = useState(0)
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize, setPageSize] = useState(10)
  const [resumen, setResumen] = useState<ResumenOP | null>(null)
  // ... manual fetch in useEffect with eslint-disable
```

**Issues:**
- 7 separate useState calls for one data fetch
- `eslint-disable-next-line react-hooks/exhaustive-deps` to suppress dependency warnings
- `resumen` fetched separately but coupled through shared loading state
- No caching across page navigation

**Proposed Migration:**
```typescript
import { useQuery } from '@tanstack/react-query'
import { opService } from '../services/op.service'
import type { FiltrosOP } from '../types/op.types'

export const opKeys = {
  all: ['obligaciones'] as const,
  lists: () => [...opKeys.all, 'list'] as const,
  list: (filtros: FiltrosOP) => [...opKeys.lists(), filtros] as const,
  resumen: (vigencia: number) => [...opKeys.all, 'resumen', vigencia] as const,
}

export function useListarOPs(filtros: FiltrosOP) {
  return useQuery({
    queryKey: opKeys.list(filtros),
    queryFn: () => opService.listar(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}

export function useResumenOP(vigencia: number) {
  return useQuery({
    queryKey: opKeys.resumen(vigencia),
    queryFn: () => opService.obtenerResumen(vigencia),
    staleTime: 2 * 60 * 1000,
    refetchOnWindowFocus: false,
  })
}
```

**Migration Notes:**
- Pagination state (page, pageSize) should be managed in the component and passed as part of `filtros` to the query key.
- Resumen and list are now independent queries with separate loading/error states.

---

### Hook 3: useEmpleados (nomina)
**Path:** `frontend/src/modules/nomina/hooks/useEmpleados.ts`
**Priority:** ALTO
**Lines:** 205

**Current Implementation:**
```typescript
export const useEmpleados = (initialFilters: EmpleadoFilters = {}) => {
  const [state, setState] = useState<UseEmpleadosState>({ empleados: [], loading: false, error: null, pagination: {...} });
  // 7 async functions: cargarEmpleados, crearEmpleado, actualizarEmpleado, eliminarEmpleado,
  //   cambiarSalario, cambiarCargo, retirarEmpleado, reactivarEmpleado
```

**Issues:**
- Same pattern as useNominaPeriodos: monolithic state, shared loading, no cache
- All mutations do `await cargarEmpleados()` causing waterfalls

**Proposed Migration:**
```typescript
export const empleadoKeys = {
  all: ['empleados'] as const,
  lists: () => [...empleadoKeys.all, 'list'] as const,
  list: (filtros: EmpleadoFilters) => [...empleadoKeys.lists(), filtros] as const,
  details: () => [...empleadoKeys.all, 'detail'] as const,
  detail: (id: number) => [...empleadoKeys.details(), id] as const,
}

export function useListarEmpleados(filtros: EmpleadoFilters = {}) {
  return useQuery({
    queryKey: empleadoKeys.list(filtros),
    queryFn: () => empleadoService.listar(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}

export function useCrearEmpleado() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: EmpleadoCreateData) => empleadoService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: empleadoKeys.lists() })
      toast.success('Empleado creado exitosamente')
    },
    onError: (err: unknown) => toast.error(err instanceof Error ? err.message : 'Error al crear empleado'),
  })
}

// Similar for: useCambiarSalario, useCambiarCargo, useRetirarEmpleado, useReactivarEmpleado
```

---

### Hook 4: useEmpleado (nomina)
**Path:** `frontend/src/modules/nomina/hooks/useEmpleado.ts`
**Priority:** ALTO
**Lines:** 187

**Current Implementation:**
Loads a single employee detail with historico_salarios and historico_cargos. Has 5 mutation-like functions all using manual setState.

**Proposed Migration:**
```typescript
export function useObtenerEmpleado(id: number | null) {
  return useQuery({
    queryKey: empleadoKeys.detail(id!),
    queryFn: () => empleadoService.obtener(id!),
    enabled: !!id,
    staleTime: 5 * 60 * 1000,
  })
}

export function useActualizarEmpleado() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<EmpleadoCreateData> }) =>
      empleadoService.actualizar(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: empleadoKeys.detail(id) })
      queryClient.invalidateQueries({ queryKey: empleadoKeys.lists() })
      toast.success('Empleado actualizado')
    },
  })
}
```

**Migration Notes:** The `historicoSalarios` and `historicoCargos` come from the employee detail response. They can be derived from the query data instead of stored separately.

---

### Hook 5: useNovedades (nomina)
**Path:** `frontend/src/modules/nomina/hooks/useNovedades.ts`
**Priority:** ALTO
**Lines:** 171

**Current Implementation:** Same pattern as useEmpleados -- paginated list + CRUD + approval workflow, all manual.

**Proposed Migration:**
```typescript
export const novedadKeys = {
  all: ['novedades'] as const,
  lists: () => [...novedadKeys.all, 'list'] as const,
  list: (filtros: NovedadFilters) => [...novedadKeys.lists(), filtros] as const,
}

export function useListarNovedades(filtros: NovedadFilters = {}) {
  return useQuery({
    queryKey: novedadKeys.list(filtros),
    queryFn: () => novedadService.listar(filtros),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
    placeholderData: (prev) => prev,
  })
}

export function useCrearNovedad() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: NovedadCreateData) => novedadService.crear(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: novedadKeys.lists() })
      toast.success('Novedad creada')
    },
  })
}

export function useAprobarNovedad() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, obs }: { id: number; obs?: string }) => novedadService.aprobar(id, obs),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: novedadKeys.lists() })
      toast.success('Novedad aprobada')
    },
  })
}
```

---

### Hook 6: useVacaciones (nomina)
**Path:** `frontend/src/modules/nomina/hooks/useVacaciones.ts`
**Priority:** ALTO
**Lines:** 167

**Current Implementation:** List + CRUD + approval + compensation, all manual. Same anti-pattern.

**Proposed Migration:** Same structure as useNovedades. Split into `useListarSolicitudesVacaciones`, `useCrearSolicitudVacaciones`, `useAprobarSolicitud`, etc.

---

### Hook 7: useNominaElectronica (nomina)
**Path:** `frontend/src/modules/nomina/hooks/useNominaElectronica.ts`
**Priority:** ALTO
**Lines:** 465

**Current Implementation:** 4 sub-hooks (`useDocumentosNE`, `useDocumentoNEDetalle`, `useConfigNE`, `useEstadisticasNE`) plus `useNEOperaciones` -- ALL using manual state. This is the largest file.

**Issues:**
- Extremely verbose: 465 lines that could be ~150 with TanStack Query
- `useNEOperaciones` has 6 action functions all managing shared `procesando/resultado/error` state
- No caching of configuration or statistics

**Proposed Migration:**
```typescript
export const nominaElectronicaKeys = {
  all: ['nomina-electronica'] as const,
  documentos: (filtros: DocumentoNEFilters) => [...nominaElectronicaKeys.all, 'docs', filtros] as const,
  documento: (id: number) => [...nominaElectronicaKeys.all, 'doc', id] as const,
  config: () => [...nominaElectronicaKeys.all, 'config'] as const,
  validacion: () => [...nominaElectronicaKeys.all, 'validacion'] as const,
  estadisticas: (periodoId: number) => [...nominaElectronicaKeys.all, 'stats', periodoId] as const,
}

export function useDocumentosNE(filtros: DocumentoNEFilters = {}) {
  return useQuery({
    queryKey: nominaElectronicaKeys.documentos(filtros),
    queryFn: () => nominaElectronicaService.listar(filtros),
    staleTime: 2 * 60 * 1000,
    placeholderData: (prev) => prev,
  })
}

export function useGenerarDocumentoNE() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (nominaEmpleadoId: number) => nominaElectronicaService.generar(nominaEmpleadoId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: nominaElectronicaKeys.all })
      toast.success('Documento generado')
    },
  })
}
// ... etc for enviar, generarPeriodo, enviarPendientes, consultarEstado, generarNotaAjuste
```

**Migration Notes:** The operations (generar, enviar, etc.) are naturally mutations. The combined `useNominaElectronica` facade hook can remain but delegate to individual TanStack Query hooks.

---

### Hook 8: useCatalogosNomina (nomina)
**Path:** `frontend/src/modules/nomina/hooks/useCatalogosNomina.ts`
**Priority:** ALTO
**Lines:** 461

**Current Implementation:**
```typescript
// 8 individual loading states: loadingEps, loadingPension, loadingCesantias, etc.
// 8 individual cargar* functions
// One cargarTodos that Promise.all's them
```

**Issues:**
- 8 separate loading booleans managed manually
- These are reference data catalogs -- perfect for long staleTime caching
- 461 lines of pure boilerplate

**Proposed Migration:**
```typescript
export const catalogosNominaKeys = {
  all: ['catalogos-nomina'] as const,
  eps: () => [...catalogosNominaKeys.all, 'eps'] as const,
  pension: () => [...catalogosNominaKeys.all, 'pension'] as const,
  cesantias: () => [...catalogosNominaKeys.all, 'cesantias'] as const,
  cajas: () => [...catalogosNominaKeys.all, 'cajas'] as const,
  arl: () => [...catalogosNominaKeys.all, 'arl'] as const,
  bancos: () => [...catalogosNominaKeys.all, 'bancos'] as const,
  config: () => [...catalogosNominaKeys.all, 'config'] as const,
  parametros: (anio: number) => [...catalogosNominaKeys.all, 'parametros', anio] as const,
}

export function useEpsNomina() {
  return useQuery({
    queryKey: catalogosNominaKeys.eps(),
    queryFn: () => epsService.listar(),
    staleTime: 30 * 60 * 1000, // 30 min -- reference data rarely changes
    refetchOnWindowFocus: false,
    select: (data) => data.results || data,
  })
}
// Repeat for each catalog...
// The epsOptions, fondosPensionOptions, etc. become select transforms or useMemo in consuming component
```

**Migration Notes:**
- Reference data catalogs are ideal for aggressive caching (`staleTime: 30min`).
- The `obtenerXPorId` utility functions become trivial `data.find()` calls in components.
- The `actualizarConfiguracion` becomes a `useMutation`.

---

### Hook 9: useListaCDP (presupuestal/disponibilidades)
**Path:** `frontend/src/modules/presupuestal/disponibilidades/hooks/useListaCDP.ts`
**Priority:** ALTO
**Lines:** 252

**Current Implementation:**
A complex hook with manual debounce, sessionStorage persistence for pageSize, multiple useEffect chains, and inline data fetching with cancellation logic.

**Issues:**
- Hand-rolled debounce via `setTimeout` (could use TanStack Query's built-in refetch behavior)
- Manual cancellation flag pattern (`let cancelado = false`)
- Multiple `console.log` debug statements in production code
- Estadisticas loaded separately with its own loading state
- Uses `cdpService` directly in `handleAnularCDP` without mutation pattern

**Proposed Migration:**
```typescript
// The list query already exists in useCDP.ts as useListarCDPs!
// This hook should be refactored to use the existing TanStack Query hook.
// The debounce and sessionStorage can be kept in component-level state
// that feeds into useListarCDPs(filtros).

import { useListarCDPs, useEstadisticasCDP, useAnularCDP, cdpQueryKeys } from './useCDP'

export const useListaCDP = () => {
  const { vigenciaActual } = useVigenciaContext()
  const [filtroTexto, setFiltroTexto] = useState('')
  const [filtroEstado, setFiltroEstado] = useState<string>('ALL')
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(() => {
    const stored = sessionStorage.getItem('cdp-list-page-size')
    return stored ? parseInt(stored, 10) : 20
  })

  // Debounce handled by the query key changing
  const debouncedSearch = useDebouncedValue(filtroTexto, 300)

  const filtros = {
    page, page_size: pageSize,
    search: debouncedSearch || undefined,
    estado: filtroEstado === 'ALL' ? undefined : filtroEstado,
    vigencia: vigenciaActual?.anio,
  }

  const { data, isLoading, error } = useListarCDPs(filtros)
  const { data: estadisticasData, isLoading: loadingEstadisticas } = useEstadisticasCDP({ vigencia: vigenciaActual?.anio })
  const anularMutation = useAnularCDP()

  // ... derive cdps, total, estadisticas from data
}
```

**Migration Notes:** This hook is a prime example of duplication -- `useCDP.ts` already has TanStack Query hooks for the same data. The `useListaCDP` should become a thin wrapper that composes the existing hooks.

---

### Hook 10: usePresupuestoGastos (presupuestal/presupuesto)
**Path:** `frontend/src/modules/presupuestal/presupuesto/hooks/usePresupuestoGastos.ts`
**Priority:** MEDIO
**Lines:** 148

**Current Implementation:** Loads rubros + availability for each rubro in a serial loop (`for...of` with `await`).

**Issues:**
- N+1 problem: fetches availability one-by-one for each rubro
- No caching of expensive availability data
- `eslint-disable` for exhaustive-deps

**Proposed Migration:**
```typescript
export function usePresupuestoGastos() {
  const { vigenciaActual } = useVigenciaContext()
  return useQuery({
    queryKey: ['presupuesto-gastos', vigenciaActual?.anio],
    queryFn: async () => {
      const rubrosGasto = await rubrosService.obtenerRubros(TipoPresupuesto.GASTO)
      const rubrosFinales = rubrosGasto.filter(r => r.tipo === 'C')
      // Parallel fetch for all rubros
      const withAvailability = await Promise.all(
        rubrosFinales.map(async (rubro) => { /* ... fetch availability */ })
      )
      return withAvailability
    },
    staleTime: 2 * 60 * 1000,
    refetchOnWindowFocus: false,
    enabled: !!vigenciaActual,
  })
}
```

**Migration Notes:** The queryFn can encapsulate the complex aggregation logic. Consider creating a backend endpoint that returns rubros with availability pre-computed to avoid N+1.

---

### Hook 11: useCuentasFinalesGastos (presupuestal/presupuesto)
**Path:** `frontend/src/modules/presupuestal/presupuesto/hooks/useCuentasFinalesGastos.ts`
**Priority:** MEDIO
**Lines:** 144

Nearly identical to `usePresupuestoGastos` -- same N+1 pattern, same migration approach. Consider merging these two hooks.

---

### Hook 12: useAprobaciones (presupuestal/presupuesto)
**Path:** `frontend/src/modules/presupuestal/presupuesto/hooks/useAprobaciones.ts`
**Priority:** MEDIO
**Lines:** 278

**Current Implementation:** 4 parallel fetches on mount (aprobaciones, estadisticas, estados, permisos) + mutation functions.

**Proposed Migration:** Split into 4 independent useQuery hooks + 2 useMutation hooks (aprobar, desaprobar). Each has its own loading/error state.

---

### Hook 13: useTablaRubros (presupuestal/presupuesto)
**Path:** `frontend/src/modules/presupuestal/presupuesto/hooks/useTablaRubros.ts`
**Priority:** MEDIO
**Lines:** 138

**Current Implementation:** Loads rubros with hierarchical calculations. Has a `loadedRef` to prevent double-loading in StrictMode.

**Proposed Migration:**
```typescript
export function useTablaRubros(tipoPresupuesto: TipoPresupuesto) {
  const { vigenciaActual } = useVigenciaContext()
  return useQuery({
    queryKey: ['tabla-rubros', tipoPresupuesto, vigenciaActual?.anio],
    queryFn: async () => {
      const rubrosData = await rubrosService.obtenerRubros(tipoPresupuesto, vigenciaActual?.anio)
      const ordenados = ordenarRubrosJerarquicamente(rubrosData)
      return calcularTotalesJerarquicos(ordenados.map(r => ({ ...r, codigo: r.codigo_completo })))
    },
    staleTime: 5 * 60 * 1000,
    enabled: !!vigenciaActual,
  })
}
```

**Migration Notes:** The `loadedRef` pattern is no longer needed -- TanStack Query handles deduplication natively.

---

### Hook 14: useResumenPresupuestal (presupuestal/hooks)
**Path:** `frontend/src/modules/presupuestal/hooks/useResumenPresupuestal.ts`
**Priority:** MEDIO
**Lines:** 107

**Current Implementation:** Manual fetch with `loadedRef` pattern.

**Proposed Migration:**
```typescript
export function useResumenPresupuestal(vigencia?: number) {
  return useQuery({
    queryKey: ['resumen-presupuestal', vigencia || 2025],
    queryFn: () => rubrosService.obtenerResumenPresupuestal(vigencia || 2025),
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })
}
```

---

### Hook 15: useResumenPresupuestal (presupuestal/presupuesto/hooks) -- different file
**Path:** `frontend/src/modules/presupuestal/presupuesto/hooks/useResumenPresupuestal.ts`
**Priority:** MEDIO
**Lines:** 89

Same concept as Hook 14 but different implementation. Should be unified.

---

### Hook 16: useCertificaciones (presupuestal/modificaciones)
**Path:** `frontend/src/modules/presupuestal/modificaciones/hooks/useCertificaciones.ts`
**Priority:** MEDIO
**Lines:** 237

**Current Implementation:** Uses raw `api.get`/`api.post`/`api.delete` directly without a service layer. Manual state management.

**Issues:**
- Bypasses service layer -- uses `api` (axios instance) directly
- File upload with `FormData` managed manually
- No caching of conceptos/certificaciones data

**Proposed Migration:**
```typescript
export const certificacionesKeys = {
  conceptos: (modId: number) => ['certificaciones', 'conceptos', modId] as const,
  lista: (modId: number) => ['certificaciones', 'lista', modId] as const,
}

export function useConceptosRequeridos(modificacionId: number) {
  return useQuery({
    queryKey: certificacionesKeys.conceptos(modificacionId),
    queryFn: async () => {
      const res = await api.get(`/api/presupuestal/modificaciones/${modificacionId}/conceptos-requeridos/`)
      return res.data.conceptos_requeridos || []
    },
    enabled: !!modificacionId,
  })
}

export function useCargarCertificacion(modificacionId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ tipo, archivo, metadatos }: { ... }) => { /* FormData logic */ },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: certificacionesKeys.lista(modificacionId) })
    },
  })
}
```

**Migration Notes:** Should also extract a proper service layer rather than calling `api` directly.

---

### Hook 17: useModificacionPresupuestal (presupuestal/modificaciones)
**Path:** `frontend/src/modules/presupuestal/modificaciones/hooks/useModificacionPresupuestal.ts`
**Priority:** BAJO
**Lines:** 754

**Current Implementation:** Extremely complex form management hook that combines React Hook Form with data fetching. Has multiple `useEffect` chains for loading rubros and existing modifications.

**Issues:**
- Mixes form state management with data fetching concerns
- Multiple `any` type assertions
- 754 lines -- well over the 400-line limit in CLAUDE.md

**Proposed Migration:** Only the data-fetching parts should use TanStack Query:
```typescript
// Extract the data fetching into separate hooks
export function useRubrosParaModificacion(vigencia: number | null, ambito: AmbitoAfectacion) {
  return useQuery({
    queryKey: ['rubros-modificacion', vigencia, ambito],
    queryFn: async () => { /* fetch gastos and optionally ingresos */ },
    enabled: !!vigencia,
  })
}

export function useModificacionExistente(id?: number) {
  return useQuery({
    queryKey: ['modificacion', id],
    queryFn: () => ModificacionesPresupuestalesService.getSolicitud(id!),
    enabled: !!id,
  })
}

export function useGuardarModificacion() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: CrearSolicitudDTO | FormData) => { /* ... */ },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['modificaciones'] })
    },
  })
}
```

**Migration Notes:** This is a form-centric hook. The TanStack Query migration only applies to the 3 data-fetching concerns (rubros, existing modification, save). The form logic stays with React Hook Form. This should be split into smaller hooks regardless of the TanStack Query migration.

---

### Hook 18: useRPDisponibles (presupuestal/obligaciones)
**Path:** `frontend/src/modules/presupuestal/obligaciones/hooks/useRPDisponibles.ts`
**Priority:** MEDIO
**Lines:** 111

**Current Implementation:** Complex multi-page fetch logic with hardcoded `vigencia_fiscal: 2025`.

**Issues:**
- Hardcoded vigencia year
- Duplicate state (`rpsDisponibles` + `rps`, `cargandoRPs` + `loading`) for "compatibility"
- No caching -- refetches all pages on every mount
- Uses `any` type assertion

**Proposed Migration:**
```typescript
export function useRPDisponibles() {
  return useQuery({
    queryKey: ['rps-disponibles'],
    queryFn: async () => {
      // Multi-page fetch logic stays in queryFn
      const filtros = { estado: 'EXPEDIDO', vigencia_fiscal: 2025 }
      const first = await rpService.obtenerRPs(filtros, 1, 100)
      let all = [...first.results]
      if (first.count > 100) {
        const pages = Math.ceil(first.count / 100)
        const rest = await Promise.all(
          Array.from({ length: pages - 1 }, (_, i) => rpService.obtenerRPs(filtros, i + 2, 100))
        )
        rest.forEach(r => all.push(...r.results))
      }
      return transformarRPs(all) // extract transformation logic
    },
    staleTime: 5 * 60 * 1000,
  })
}
```

**Migration Notes:** The `handleSeleccionarRP` with `setValue` coupling to React Hook Form should be extracted to the component level.

---

### Hook 19: Contabilidad hooks (4 hooks with identical pattern)
**Paths:**
- `frontend/src/modules/contabilidad/hooks/usePlanCuentas.ts` (196 lines)
- `frontend/src/modules/contabilidad/hooks/useAsientosContables.ts` (300 lines)
- `frontend/src/modules/contabilidad/hooks/usePeriodosContables.ts` (161 lines)
- `frontend/src/modules/contabilidad/hooks/useEstadosFinancieros.ts` (135 lines)
- `frontend/src/modules/contabilidad/hooks/useLibroMayor.ts` (130 lines)
- `frontend/src/modules/contabilidad/hooks/useCentrosCosto.ts` (35 lines)

**Priority:** MEDIO
**Combined Lines:** ~957

**Current Implementation:** All 5 hooks follow the exact same pattern -- they are essentially copy-pasted templates with different entity names.

**Issues:**
- Massive code duplication across all 5 hooks
- Double `useEffect` for initial load + filter changes
- Manual pagination state
- `useAsientosContables` is the largest at 300 lines

**Proposed Migration (template for all):**
```typescript
// Example: usePlanCuentas
export const planCuentasKeys = {
  all: ['plan-cuentas'] as const,
  lists: () => [...planCuentasKeys.all, 'list'] as const,
  list: (filtros: FiltrosPlanCuentas) => [...planCuentasKeys.lists(), filtros] as const,
  metricas: () => [...planCuentasKeys.all, 'metricas'] as const,
}

export function useListarCuentas(filtros: FiltrosPlanCuentas = { page: 1, page_size: 20 }) {
  return useQuery({
    queryKey: planCuentasKeys.list(filtros),
    queryFn: () => PlanCuentasService.obtenerCuentas(filtros),
    staleTime: 5 * 60 * 1000,
    placeholderData: (prev) => prev,
  })
}

export function useMetricasCuentas() {
  return useQuery({
    queryKey: planCuentasKeys.metricas(),
    queryFn: () => PlanCuentasService.obtenerMetricas(),
    staleTime: 5 * 60 * 1000,
  })
}

export function useCrearCuenta() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (datos: FormularioPlanCuentas) => PlanCuentasService.crearCuenta(datos),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: planCuentasKeys.all })
      toast.success('Cuenta creada')
    },
  })
}
```

---

### Hook 20: usePermisos (global)
**Path:** `frontend/src/hooks/usePermisos.ts`
**Priority:** BAJO
**Lines:** 233

**Current Implementation:** Fetches user permissions with localStorage token check and storage event listener.

**Issues:**
- Manual loading/error state
- Custom storage event listener for re-fetching

**Proposed Migration:**
```typescript
export function usePermisos(isAuthenticated?: boolean) {
  const query = useQuery({
    queryKey: ['permisos', isAuthenticated],
    queryFn: () => permisosService.obtenerMisPermisos(),
    enabled: isAuthenticated !== false && !!localStorage.getItem('accessToken'),
    staleTime: 10 * 60 * 1000, // Permisos don't change often
    refetchOnWindowFocus: true, // Good for permission changes
  })
  // Derive esSuperAdmin, esAdminEmpresa from query.data
  // tienePermiso, tieneAccesoModulo remain as utility functions
}
```

**Migration Notes:** The storage event listener pattern is unusual. TanStack Query's `refetchOnWindowFocus` and manual `queryClient.invalidateQueries` on auth events would replace it more cleanly.

---

### Hook 21: useEmpresa (gestion-empresas)
**Path:** `frontend/src/modules/gestion-empresas/hooks/useEmpresa.ts`
**Priority:** BAJO
**Lines:** 318

**Current Implementation:** Well-structured but manual. Has DI support (injectable service), revalidation interval, mounted ref.

**Proposed Migration:**
```typescript
export function useEmpresa(options: UseEmpresaOptions = {}) {
  return useQuery({
    queryKey: ['empresa'],
    queryFn: async () => {
      const data = await (options.service || empresaService).getEmpresa()
      return mapApiDataToEntity(data)
    },
    staleTime: 10 * 60 * 1000,
    refetchInterval: options.revalidateInterval || false,
    enabled: options.autoLoad !== false,
  })
}
```

**Migration Notes:** The `InactiveEmpresaError` handling can move to a custom `queryFn` wrapper or `onError` callback. The mounted ref pattern is handled natively by TanStack Query.

---

### Hook 22: useEmpresaStats (gestion-empresas)
**Path:** `frontend/src/modules/gestion-empresas/hooks/useEmpresaStats.ts`
**Priority:** BAJO
**Lines:** 118

Simple data fetch hook. Direct TanStack Query replacement.

---

### Hook 23: useSuperAdminUsuarios (superadmin)
**Path:** `frontend/src/modules/superadmin/hooks/useSuperAdminUsuarios.ts`
**Priority:** BAJO
**Lines:** 116

Standard list+filter hook. Direct TanStack Query replacement.

---

### Hook 24: useSuperAdminEmpresas (superadmin)
**Path:** `frontend/src/modules/superadmin/hooks/useSuperAdminEmpresas.ts`
**Priority:** BAJO
**Lines:** 233

Has manual debounce + auto-refresh interval. Both are natively supported by TanStack Query.

---

### Hook 25: useResponsablesConfig (configuracion)
**Path:** `frontend/src/modules/configuracion/hooks/useResponsablesConfig.ts`
**Priority:** BAJO
**Lines:** 105

Simple fetch with data transformation. Direct replacement.

---

## Hooks NOT Needing Migration (excluded)

These hooks were reviewed and correctly excluded:

| Hook | Reason |
|------|--------|
| `useCDPLineas` | State management hook, not data fetching (receives data via props) |
| `useValidacionCuota` | Already uses TanStack Query (`usePlantillaObligacion`, `useCrearObligacionDesdeCronograma`) |
| `useModificacionPresupuestal` | Primarily form state management; only the 3 fetch operations should migrate |
| `useRegistrosPageState` | UI state only |
| `useCrearRPForm` | Form state only |
| `useFormularioRubroInline` | Form state only |
| `useBusquedaCatalogo` | Uses useState+useEffect but for debounce of search input, not server state |
| `useAutoSave` | Timer/debounce logic, not data fetching |
| `useBeneficiarioForm` | Form state management |

---

## Migration Priority Order

| # | Hook | Priority | Impact | Effort | Rationale |
|---|------|----------|--------|--------|-----------|
| 1 | **useNominaPeriodos** | CRITICO | Very High | High | Core payroll workflow. 267 lines of boilerplate. Most used in nomina module. |
| 2 | **useOPs** | CRITICO | Very High | Medium | Core budget execution. 7 useState calls for one list. |
| 3 | **useCatalogosNomina** | ALTO | High | Medium | 461 lines -> ~100. 8 loading states. Reference data perfect for caching. |
| 4 | **useNominaElectronica** | ALTO | High | High | 465 lines -> ~150. 4 sub-hooks all manual. |
| 5 | **useEmpleados** | ALTO | High | Medium | Same pattern as periodos. Heavily used. |
| 6 | **useEmpleado** | ALTO | Medium | Low | Simple detail hook. Quick win. |
| 7 | **useNovedades** | ALTO | Medium | Medium | Approval workflow needs proper mutation pattern. |
| 8 | **useVacaciones** | ALTO | Medium | Medium | Same as novedades. |
| 9 | **useListaCDP** | ALTO | High | Medium | Duplicates existing TanStack Query hooks in useCDP.ts. |
| 10 | **Contabilidad (5 hooks)** | MEDIO | Medium | Medium | Identical pattern x5. Template one, apply to all. |
| 11 | **usePresupuestoGastos** | MEDIO | Medium | Low | N+1 problem -- caching prevents repeated availability calls. |
| 12 | **useCuentasFinalesGastos** | MEDIO | Low | Low | Near-duplicate of usePresupuestoGastos. |
| 13 | **useAprobaciones** | MEDIO | Medium | Medium | 4 parallel queries + 2 mutations. |
| 14 | **useTablaRubros** | MEDIO | Medium | Low | Quick win -- removes loadedRef hack. |
| 15 | **useResumenPresupuestal (x2)** | MEDIO | Low | Low | Two files for same concept. Unify + migrate. |
| 16 | **useRPDisponibles** | MEDIO | Medium | Medium | Hardcoded vigencia needs fixing. |
| 17 | **useCertificaciones** | MEDIO | Low | Medium | Also needs service layer extraction. |
| 18 | **usePermisos** | BAJO | Low | Medium | Auth-related, works fine as-is. |
| 19 | **useEmpresa** | BAJO | Low | Low | Well-structured already. |
| 20 | **useEmpresaStats** | BAJO | Low | Low | Trivial migration. |
| 21 | **useSuperAdmin (2 hooks)** | BAJO | Low | Low | Admin-only, low traffic. |
| 22 | **useResponsablesConfig** | BAJO | Low | Low | Simple fetch. |

---

## Estimated Impact

### Lines of Code
- **Current manual hooks:** ~4,500 lines across 24 hooks
- **After migration:** ~1,500 lines (estimated)
- **Net reduction:** ~3,000 lines (-67%)
- **Largest reductions:** useCatalogosNomina (-360 lines), useNominaElectronica (-315 lines), useNominaPeriodos (-170 lines)

### Quality Improvements
- **Caching:** All data fetches gain automatic caching, eliminating redundant network requests on navigation
- **Loading states:** Each query/mutation gets independent loading/error state (no more shared `loading` blocking all operations)
- **Deduplication:** Multiple components mounting the same hook share a single in-flight request
- **Consistency:** All hooks follow the same pattern established by useBeneficiarios/useCDP/useDeudores
- **DevTools:** TanStack Query DevTools will work for all data fetching, enabling cache inspection
- **Race conditions:** Automatic request cancellation on unmount (no more `let cancelado = false` pattern)
- **StrictMode:** No more `loadedRef` hacks for React StrictMode double-mounting

### Risk Areas
- `useNominaPeriodos` and `useEmpleados` have many consumers -- need to update all call sites
- `useListaCDP` duplicates `useCDP` -- need to decide which to keep
- `useModificacionPresupuestal` is 754 lines and mixes concerns -- needs decomposition before migration
- Contabilidad hooks need their service layer to return consistent response shapes (some use `response.success` pattern)
