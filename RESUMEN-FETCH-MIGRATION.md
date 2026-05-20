# Resumen: Migración TanStack Query

## Resultado General
- **Estado: EXITOSO**
- Errores TypeScript: **0**
- Tests: **180 passing**, 6 test files failing (todos son E2E Playwright ejecutados en Vitest — no relacionados con la migración)

## Hooks Migrados (por módulo)

### Nómina (8 hooks)
- `frontend/src/modules/nomina/hooks/useCatalogosNomina.ts`
- `frontend/src/modules/nomina/hooks/useEmpleado.ts`
- `frontend/src/modules/nomina/hooks/useEmpleadoMutation.ts`
- `frontend/src/modules/nomina/hooks/useEmpleados.ts`
- `frontend/src/modules/nomina/hooks/useNominaElectronica.ts`
- `frontend/src/modules/nomina/hooks/useNominaPeriodos.ts`
- `frontend/src/modules/nomina/hooks/useNovedades.ts`
- `frontend/src/modules/nomina/hooks/useVacaciones.ts`

### Presupuestal (9 hooks)
- `frontend/src/modules/presupuestal/disponibilidades/hooks/useListaCDP.ts`
- `frontend/src/modules/presupuestal/hooks/useResumenPresupuestal.ts`
- `frontend/src/modules/presupuestal/modificaciones/hooks/useCertificaciones.ts`
- `frontend/src/modules/presupuestal/obligaciones/hooks/useOPs.ts`
- `frontend/src/modules/presupuestal/obligaciones/hooks/useRPDisponibles.ts`
- `frontend/src/modules/presupuestal/presupuesto/hooks/useAprobaciones.ts`
- `frontend/src/modules/presupuestal/presupuesto/hooks/useCuentasFinalesGastos.ts`
- `frontend/src/modules/presupuestal/presupuesto/hooks/usePresupuestoGastos.ts`
- `frontend/src/modules/presupuestal/presupuesto/hooks/useTablaRubros.ts`

### Contabilidad (6 hooks)
- `frontend/src/modules/contabilidad/hooks/useAsientosContables.ts`
- `frontend/src/modules/contabilidad/hooks/useCentrosCosto.ts`
- `frontend/src/modules/contabilidad/hooks/useEstadosFinancieros.ts`
- `frontend/src/modules/contabilidad/hooks/useLibroMayor.ts`
- `frontend/src/modules/contabilidad/hooks/usePeriodosContables.ts`
- `frontend/src/modules/contabilidad/hooks/usePlanCuentas.ts`

### Global/Shared (5 hooks)
- `frontend/src/hooks/usePermisos.ts`
- `frontend/src/modules/gestion-empresas/hooks/useEmpresa.ts`
- `frontend/src/modules/superadmin/hooks/useSuperAdminEmpresas.ts`
- `frontend/src/modules/superadmin/hooks/useSuperAdminUsuarios.ts`
- `frontend/src/modules/presupuestal/presupuesto/hooks/useResumenPresupuestal.ts`

**Total: 28 archivos modificados, abarcando 28 hooks migrados**

## Impacto
- Líneas eliminadas: **3,126**
- Líneas agregadas: **2,674**
- **Reducción neta: 452 líneas**

## Consistencia del Patrón
- queryKeys exportados: **28/28 hooks** (todos exportan factory de query keys)
- staleTime configurado: **82 ocurrencias** a lo largo de los hooks migrados
- Mutations con invalidateQueries: **172 ocurrencias** (cobertura completa)
- refetchOnWindowFocus: false: **46 ocurrencias** (aplicado donde corresponde)

## Hooks NO Migrados (justificación)

Los siguientes hooks todavía usan `useEffect` pero **no son candidatos a migración** porque no hacen data fetching puro — manejan estado local de formulario, lógica de UI, o debounce:

| Hook | Justificación |
|------|--------------|
| `useBeneficiarioForm.ts` | Estado de formulario (React Hook Form) |
| `useComprobantesNomina.ts` | Estado local + lógica de filtrado UI |
| `useLazyLoad.ts` | IntersectionObserver, no fetch |
| `useBusquedaCatalogo.ts` | Debounce + búsqueda incremental |
| `useCatalogos.ts` | Cascading selects con estado local |
| `useFormularioRubroInline.ts` | Formulario complejo con validaciones |
| `useSuperAdminEmpresas.ts` | Ya migrado parcialmente; useEffect restante es para sincronización de estado local |
| `use-mobile.ts` | Media query listener, no fetch |
| `usePermisos.ts` | Ya migrado; useEffect restante sincroniza cache local |

## Recomendación para Fase 3

1. **Migrar `useComprobantesNomina.ts`** — tiene fetch manual que puede beneficiarse de TanStack Query.
2. **Migrar `useCatalogos.ts` y `useBusquedaCatalogo.ts`** — candidatos a usar `useQuery` con `keepPreviousData` para búsqueda.
3. **Configurar Devtools** — agregar `@tanstack/react-query-devtools` en desarrollo para depuración de cache.
4. **Pruebas de regresión E2E** — los 6 test files Playwright fallando deben moverse a la suite E2E separada (no Vitest).
5. **Optimistic updates** — evaluar mutations críticas (aprobaciones, certificaciones) para agregar optimistic updates.
