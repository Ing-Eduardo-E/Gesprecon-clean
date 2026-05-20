# Team Report: Frontend Test Strategy

**Project:** GESPRECON (Gestion Presupuestal y Contable)
**Date:** 2026-03-16
**Scope:** `frontend/src/` -- Vitest 4.0.10 + Playwright 1.56.1

---

## Summary

The frontend has **10 test files** (7 Vitest unit/integration + 3 Playwright E2E), all concentrated in the **nomina** module. The remaining **13 modules have zero tests**, including the most critical one (`presupuestal` with 361 source files). The existing nomina tests are of **good quality** -- they test real ASOPAGOS/SOI PILA calculations against verified data, use proper mocking patterns, and follow Vitest best practices. However, coverage is estimated below 5% of the full frontend codebase.

**Key gap:** The entire budget cycle (CDP -> RP -> OP -> PP) and beneficiarios module -- core business workflows used daily -- have no automated tests whatsoever.

---

## 1. Existing Tests Audit

### Test Files Found

| # | File | Type | Tests |
|---|------|------|-------|
| 1 | `modules/nomina/components/__tests__/FlujoLiquidacionNominaModal.test.tsx` | Unit (Component) | 9 |
| 2 | `modules/nomina/components/__tests__/LiquidacionesPage.test.tsx` | Unit (Component) | 13 |
| 3 | `modules/nomina/__tests__/integration.test.ts` | Integration (Services) | 14 |
| 4 | `modules/nomina/__tests__/services/calculoAportes.test.ts` | Unit (Business Logic) | ~25 |
| 5 | `modules/nomina/__tests__/services/calculoAportesPILA.test.ts` | Unit (Business Logic) | ~20 |
| 6 | `modules/nomina/__tests__/utils/redondeo.test.ts` | Unit (Utility) | 14 |
| 7 | `modules/nomina/__tests__/utils/redondeoPILA.test.ts` | Unit (Utility) | ~15 |
| 8 | `modules/nomina/__tests__/e2e/liquidaciones.spec.ts` | E2E (Playwright) | 12 |
| 9 | `modules/nomina/__tests__/e2e/prestaciones.spec.ts` | E2E (Playwright) | (not read) |
| 10 | `modules/nomina/__tests__/e2e/reportes.spec.ts` | E2E (Playwright) | (not read) |

**Total: ~120+ individual test cases, all in nomina.**

### Pattern Analysis

**Mocking strategy:**
- `vi.mock()` at module level for services (e.g., `vi.mock('../../services/integrationService')`)
- `vi.mocked()` for type-safe mock returns
- `vi.clearAllMocks()` in `beforeEach` for clean state
- No global test utilities or shared mock factories

**Component testing:**
- `@testing-library/react` with `render`, `screen`, `fireEvent`, `waitFor`
- Props-based component testing with `mockOnOpenChange`, `mockOnSuccess` patterns
- Tests in Spanish (`deberia renderizar...`)

**Business logic testing:**
- Pure function testing with exact numeric assertions
- Real-world data validation (ASOPAGOS planilla numbers, SOI cases)
- JSON fixture files for reference data (`caso_asopagos_febrero_2026.json`)
- Tests verify calculations down to the peso against government platform outputs

**Test infrastructure:**
- Vitest config at `modules/nomina/components/__tests__/vitest.config.ts` (module-local)
- Global setup at `src/test/setup.ts` (mocks localStorage, sessionStorage, window.location)
- `@` alias resolved to `src/`
- jsdom test environment
- Coverage thresholds set to 80% (global) but only in the nomina-local config

**E2E patterns:**
- Playwright with `page.goto`, `page.waitForLoadState('networkidle')`
- Uses `page.waitForTimeout()` (fragile, should use proper waitFor conditions)
- Tests full user flows: filtering, modal interactions, form submissions

### Quality Assessment

**Strengths:**
- Nomina calculation tests are exemplary -- verified against real PILA data from ASOPAGOS and SOI platforms
- Good separation between unit tests (utils/services) and component tests
- Integration tests cover cross-module service calls
- Consistent naming convention and test structure

**Weaknesses:**
- Component tests mock services at module level but never verify actual API payloads
- Some tests are incomplete (e.g., `FlujoLiquidacionNominaModal` last test has commented-out assertions)
- E2E tests use `waitForTimeout()` instead of reliable selectors
- No shared test utilities or mock factories -- lots of duplicated mock setup
- The module-local vitest config (`vitest.config.ts`) uses non-standard properties (`testEnvironment` instead of `test.environment`, `testMatch` instead of `test.include`) suggesting it may not actually be used correctly
- No test for error boundary behavior or network failure scenarios in component tests

---

## 2. Module Coverage Map

| Module | Components | Hooks | Services | Types | Validators/Schemas | Has Tests? | Complexity | User Impact | Priority |
|--------|-----------|-------|----------|-------|-------------------|-----------|------------|-------------|----------|
| **presupuestal** | 171 | 66 | 31 | 20 | 8 schemas | NO | VERY HIGH | CRITICAL | **P0** |
| **beneficiarios** | 16 | 5 | 1 | 1 | 1 (Zod) | NO | MEDIUM | HIGH | **P1** |
| **contabilidad** | 48 | 7 | 9 | 8 | 0 | NO | HIGH | HIGH | **P2** |
| **contratacion** | 17 | 4 | 6 | 7 | 0 | NO | HIGH | MEDIUM | **P3** |
| **vigencias** | 11 | 6 | 1 | 1 | 0 | NO | MEDIUM | HIGH | **P3** |
| **autenticacion** | 12 | 1 | 1 | 1 | 0 | NO | LOW | CRITICAL | **P3** |
| **configuracion** | 8 | 5 | 2 | 2 | 0 | NO | LOW | MEDIUM | **P4** |
| **gestion-empresas** | 7 | 4 | 1 | 1 | 1 | NO | MEDIUM | MEDIUM | **P4** |
| **superadmin** | 14 | 7 | 2 | 1 | 0 | NO | MEDIUM | LOW | **P5** |
| **deudores** | 5 | 2 | 2 | 2 | 0 | NO | LOW | LOW | **P5** |
| **comercial** | 4 | 0 | 0 | 0 | 0 | NO | LOW (stub) | LOW | **P6** |
| **centros-costos** | 1 | 0 | 0 | 0 | 0 | NO | LOW (stub) | LOW | **P6** |
| **nomina** | many | many | many | many | yes | **YES (10 files)** | VERY HIGH | HIGH | COVERED |

---

## 3. Proposed Test Cases (Top 3 per Module)

### presupuestal (Priority: CRITICO - P0)

**Sub-module: disponibilidades (CDPs)**

1. **validacionesCDP utility functions** - Tests for `validarFormularioCDP`, `validarVigenciaFiscal`, `validarRubrosYValores`, `puedeEditarseCDP`, `puedeAnularseCDP`, `calcularFechaVencimiento`, `estaProximoAVencer` - Pure functions with clear business rules, zero dependencies, highest ROI.

2. **calculos utility functions** - Tests for `calcularDisponibilidad`, `sumarValores`, `sumarDetallesMultirrubro`, `calcularEstadisticasCDPs`, `calcularPorcentajeEjecucion`, `distribuirValorProporcional`, `validarSumaMultirrubro` - Financial calculations must be exact; rounding bugs lose real money.

3. **equilibrioValidation (modificaciones)** - Tests for `validarEquilibrioAdicionReduccion`, `validarEquilibrioTraslados`, `validarEquilibrio` - Budget modifications must maintain balance; this is a legal requirement for Colombian public entities.

**Sub-module: registros (RPs)**

4. **CDP-to-RP workflow** - Tests for `rpService.crearRP` ensuring CDP association, beneficiary linkage, and budget validation are enforced through service mocks.

5. **Zod validation schemas** - Tests for `cdp.validation.schemas.ts` covering `ValidacionBeneficiarioSchema` (CC/NIT format validation), `ValidacionDistribucionEICESchema` (100% distribution rule), and `ValidacionModificacionSchema` (>50% change warning).

### beneficiarios (Priority: ALTO - P1)

1. **beneficiario.validators.ts (Zod schema)** - Test all cross-field validations: persona natural requires nombre+apellido, persona juridica requires razon_social, NIT only valid for juridica, direccion always required (min 10 chars). These are the core data integrity rules.

2. **beneficiariosService CRUD** - Test `listar()` with filter parameter construction, response format handling (paginated vs array), `crear()` and `actualizar()` with proper API payloads, error propagation.

3. **useBeneficiarioForm hook** - Test create vs edit mode behavior, Zod validation integration, form reset on cancel, `formDataToCreate`/`formDataToUpdate` transformations, error state management.

### contabilidad (Priority: ALTO - P2)

1. **AsientoContableForm validation** - Test debit/credit balance enforcement (total debito === total credito), required fields for each line item, cuenta contable format validation.

2. **PeriodoContable lifecycle** - Test period open/close logic, validation that entries cannot be posted to closed periods.

3. **EstadosFinancieros calculations** - Test balance general totals, estado de resultados aggregation, ensuring NICSP-compliant calculations.

### contratacion (Priority: MEDIO - P3)

1. **documentosModalidad config** - Test that each contract modality maps to correct required documents, ensuring regulatory compliance.

2. **ContratosList filtering and state management** - Test contract listing with status filters, search, pagination.

3. **CrearDesdeRPModal workflow** - Test RP-to-Contract linking, validation that RP is in correct state, beneficiary data propagation.

### vigencias (Priority: MEDIO - P3)

1. **useVigencia hook** - Test vigencia selection persistence, mode (active vs consultation) switching, permission checks.

2. **CerrarVigenciaModal** - Test closing validation (pending CDPs/RPs block closure), rezago presupuestal calculation.

3. **VigenciaSelector** - Test year selection, historical vs future vigencia behavior, readonly mode.

### autenticacion (Priority: MEDIO - P3)

1. **LoginForm validation** - Test form submission with valid/invalid credentials, error display, JWT token storage.

2. **ProtectedRoute** - Test route guarding based on auth state, redirect to login on expired token.

3. **PasswordRecoveryForm** - Test email validation, success/error flows, form reset.

### configuracion (Priority: BAJO - P4)

1. **DistribucionPorcentajesForm** - Test that percentages must sum to 100%, validation of individual entries.

2. **useDiasHabiles hook** - Test business day calculations excluding holidays.

3. **FechaHabilPicker** - Test that non-business days are disabled in the picker.

### gestion-empresas (Priority: BAJO - P4)

1. **empresa.validators.ts** - Test NIT validation, required fields, entity type constraints.

2. **EmpresaForm** - Test create/edit modes, logo upload integration, departamento cascading.

3. **useEmpresaForm hook** - Test form state management, API integration, error handling.

---

## 4. Test Scaffolding

### presupuestal/__tests__/utils/validacionesCDP.test.ts

```typescript
/**
 * Tests unitarios para utilidades de validacion de CDPs
 * Modulo presupuestal - GESPRECON
 */

import { describe, it, expect } from 'vitest'
import {
  validarVigenciaFiscal,
  validarTextoMinimo,
  validarDiasVigencia,
  puedeEditarseCDP,
  puedeAnularseCDP,
  validarFecha,
  validarFechaNoAnterior,
  calcularFechaVencimiento,
  estaProximoAVencer,
  validarRubrosYValores,
  validarFormularioCDP,
} from '@/modules/presupuestal/disponibilidades/utils/validacionesCDP'
import { EstadoCDP } from '@/modules/presupuestal/disponibilidades/types/cdp.types'

// =============================================================================
// validarVigenciaFiscal
// =============================================================================

describe('validarVigenciaFiscal', () => {
  it('acepta vigencias entre 2020 y 2035', () => {
    expect(validarVigenciaFiscal(2024)).toBe(true)
    expect(validarVigenciaFiscal(2020)).toBe(true)
    expect(validarVigenciaFiscal(2035)).toBe(true)
  })

  it('rechaza vigencias fuera del rango', () => {
    expect(validarVigenciaFiscal(2019)).toBe(false)
    expect(validarVigenciaFiscal(2036)).toBe(false)
    expect(validarVigenciaFiscal(0)).toBe(false)
  })

  it('rechaza undefined y valores falsy', () => {
    expect(validarVigenciaFiscal(undefined)).toBe(false)
    expect(validarVigenciaFiscal(0)).toBe(false)
  })
})

// =============================================================================
// validarTextoMinimo
// =============================================================================

describe('validarTextoMinimo', () => {
  it('acepta texto con longitud suficiente', () => {
    expect(validarTextoMinimo('abc', 3)).toBe(true)
    expect(validarTextoMinimo('texto largo de ejemplo', 5)).toBe(true)
  })

  it('rechaza texto demasiado corto', () => {
    expect(validarTextoMinimo('ab', 3)).toBe(false)
    expect(validarTextoMinimo('', 1)).toBe(false)
  })

  it('ignora espacios en blanco al inicio/final', () => {
    expect(validarTextoMinimo('  ab  ', 3)).toBe(false) // trimmed = "ab" (2 chars)
    expect(validarTextoMinimo('  abc  ', 3)).toBe(true) // trimmed = "abc" (3 chars)
  })

  it('rechaza undefined', () => {
    expect(validarTextoMinimo(undefined, 3)).toBe(false)
  })
})

// =============================================================================
// validarDiasVigencia
// =============================================================================

describe('validarDiasVigencia', () => {
  it('acepta dias entre 1 y 365', () => {
    expect(validarDiasVigencia(1)).toBe(true)
    expect(validarDiasVigencia(30)).toBe(true)
    expect(validarDiasVigencia(365)).toBe(true)
  })

  it('rechaza valores fuera de rango', () => {
    expect(validarDiasVigencia(0)).toBe(false)
    expect(validarDiasVigencia(-1)).toBe(false)
    expect(validarDiasVigencia(366)).toBe(false)
  })

  it('rechaza undefined', () => {
    expect(validarDiasVigencia(undefined)).toBe(false)
  })
})

// =============================================================================
// puedeEditarseCDP / puedeAnularseCDP
// =============================================================================

describe('puedeEditarseCDP', () => {
  it('permite editar CDPs en estado ELABORADO', () => {
    expect(puedeEditarseCDP(EstadoCDP.ELABORADO)).toBe(true)
  })

  it('no permite editar CDPs en otros estados', () => {
    expect(puedeEditarseCDP(EstadoCDP.EXPEDIDO)).toBe(false)
    expect(puedeEditarseCDP(EstadoCDP.ANULADO)).toBe(false)
    expect(puedeEditarseCDP(EstadoCDP.EXPIRADO)).toBe(false)
    expect(puedeEditarseCDP(undefined)).toBe(false)
  })
})

describe('puedeAnularseCDP', () => {
  it('permite anular CDPs que no estan anulados ni expirados', () => {
    expect(puedeAnularseCDP(EstadoCDP.ELABORADO)).toBe(true)
    expect(puedeAnularseCDP(EstadoCDP.EXPEDIDO)).toBe(true)
  })

  it('no permite anular CDPs ya anulados o expirados', () => {
    expect(puedeAnularseCDP(EstadoCDP.ANULADO)).toBe(false)
    expect(puedeAnularseCDP(EstadoCDP.EXPIRADO)).toBe(false)
  })
})

// =============================================================================
// validarFecha / validarFechaNoAnterior / calcularFechaVencimiento
// =============================================================================

describe('validarFecha', () => {
  it('acepta fechas ISO validas', () => {
    expect(validarFecha('2024-01-15')).toBe(true)
    expect(validarFecha('2024-12-31T23:59:59Z')).toBe(true)
  })

  it('rechaza fechas invalidas', () => {
    expect(validarFecha('no-es-fecha')).toBe(false)
    expect(validarFecha('')).toBe(false)
    expect(validarFecha(undefined)).toBe(false)
  })
})

describe('calcularFechaVencimiento', () => {
  it('suma dias a la fecha de expedicion', () => {
    expect(calcularFechaVencimiento('2024-01-01', 30)).toBe('2024-01-31')
    expect(calcularFechaVencimiento('2024-01-01', 365)).toBe('2024-12-31')
  })

  it('maneja cambio de mes correctamente', () => {
    expect(calcularFechaVencimiento('2024-01-31', 1)).toBe('2024-02-01')
  })

  it('maneja anio bisiesto', () => {
    expect(calcularFechaVencimiento('2024-02-28', 1)).toBe('2024-02-29')
    expect(calcularFechaVencimiento('2024-02-29', 1)).toBe('2024-03-01')
  })
})

// =============================================================================
// validarRubrosYValores
// =============================================================================

describe('validarRubrosYValores', () => {
  it('requiere al menos un rubro o linea valida', () => {
    const resultado = validarRubrosYValores({ detalles: [] })
    expect(resultado.error).toBeTruthy()
    expect(resultado.campo).toBe('rubro_presupuestal')
  })

  it('acepta rubro unico sin detalles', () => {
    const resultado = validarRubrosYValores({
      rubro_presupuestal: 1,
      valor_solicitado: 1000000,
      detalles: []
    })
    expect(resultado.error).toBeNull()
  })

  it('valida que la suma de lineas coincida con valor solicitado', () => {
    const resultado = validarRubrosYValores({
      valor_solicitado: 1000000,
      detalles: [
        { rubro_id: 1, valor: 600000 },
        { rubro_id: 2, valor: 400000 },
      ]
    })
    expect(resultado.error).toBeNull()
  })

  it('rechaza cuando la suma de lineas no coincide', () => {
    const resultado = validarRubrosYValores({
      valor_solicitado: 1000000,
      detalles: [
        { rubro_id: 1, valor: 600000 },
        { rubro_id: 2, valor: 300000 },
      ]
    })
    expect(resultado.error).toBeTruthy()
    expect(resultado.campo).toBe('detalles')
  })

  it('rechaza valor solicitado cero o negativo', () => {
    const resultado = validarRubrosYValores({
      rubro_presupuestal: 1,
      valor_solicitado: 0,
      detalles: []
    })
    expect(resultado.error).toBeTruthy()
    expect(resultado.campo).toBe('valor_solicitado')
  })
})

// =============================================================================
// validarFormularioCDP (integration of all validations)
// =============================================================================

describe('validarFormularioCDP', () => {
  const datosValidos = {
    vigencia_fiscal: 2024,
    rubro_presupuestal: 1,
    valor_solicitado: 5000000,
    objeto_gasto: 'Adquisicion de equipos de computo para la entidad',
    responsable_presupuesto: 'Juan Perez',
    cargo_responsable: 'Tesorero',
    dependencia_solicitante: 'Secretaria General',
    situacion_fondos: 'Con situacion de fondos',
    dias_vigencia_cdp: 30,
    detalles: [],
  }

  it('no retorna errores con datos validos', () => {
    const errores = validarFormularioCDP(datosValidos)
    expect(Object.keys(errores)).toHaveLength(0)
  })

  it('retorna errores multiples con datos vacios', () => {
    const errores = validarFormularioCDP({})
    expect(Object.keys(errores).length).toBeGreaterThan(0)
    expect(errores.vigencia_fiscal).toBeDefined()
    expect(errores.objeto_gasto).toBeDefined()
    expect(errores.responsable_presupuesto).toBeDefined()
  })

  it('retorna error especifico por vigencia invalida', () => {
    const errores = validarFormularioCDP({ ...datosValidos, vigencia_fiscal: 2019 })
    expect(errores.vigencia_fiscal).toContain('vigencia fiscal')
  })
})
```

### presupuestal/__tests__/utils/calculos.test.ts

```typescript
/**
 * Tests unitarios para utilidades de calculos de CDPs
 * Modulo presupuestal - GESPRECON
 */

import { describe, it, expect } from 'vitest'
import {
  sumarValores,
  sumarDetallesMultirrubro,
  calcularDisponibilidad,
  calcularEstadisticasCDPs,
  calcularPorcentajeEjecucion,
  calcularDiferenciaPorcentual,
  validarSumaMultirrubro,
  distribuirValorProporcional,
  aplicarPorcentaje,
  calcularDiasTranscurridos,
} from '@/modules/presupuestal/disponibilidades/utils/calculos'

// =============================================================================
// sumarValores
// =============================================================================

describe('sumarValores', () => {
  it('suma correctamente un array de numeros', () => {
    expect(sumarValores([100, 200, 300])).toBe(600)
  })

  it('maneja valores decimales sin errores de punto flotante', () => {
    // 0.1 + 0.2 !== 0.3 en JS, pero la funcion debe redondear correctamente
    expect(sumarValores([0.1, 0.2])).toBe(0.3)
  })

  it('maneja array vacio', () => {
    expect(sumarValores([])).toBe(0)
  })

  it('ignora valores falsy (0, null, undefined)', () => {
    expect(sumarValores([100, 0, 200])).toBe(300)
  })
})

// =============================================================================
// calcularDisponibilidad
// =============================================================================

describe('calcularDisponibilidad', () => {
  it('calcula disponibilidad suficiente', () => {
    const resultado = calcularDisponibilidad(10000000, 3000000, 5000000)
    expect(resultado.valorDisponible).toBe(7000000)
    expect(resultado.diferencia).toBe(2000000)
    expect(resultado.esDisponible).toBe(true)
    expect(resultado.mensaje).toContain('suficiente')
  })

  it('calcula disponibilidad insuficiente', () => {
    const resultado = calcularDisponibilidad(10000000, 8000000, 5000000)
    expect(resultado.valorDisponible).toBe(2000000)
    expect(resultado.diferencia).toBe(-3000000)
    expect(resultado.esDisponible).toBe(false)
    expect(resultado.mensaje).toContain('insuficiente')
  })

  it('calcula disponibilidad exacta', () => {
    const resultado = calcularDisponibilidad(10000000, 3000000, 7000000)
    expect(resultado.diferencia).toBe(0)
    expect(resultado.esDisponible).toBe(true)
    expect(resultado.mensaje).toContain('100%')
  })

  it('calcula porcentaje de uso correctamente', () => {
    const resultado = calcularDisponibilidad(10000000, 0, 5000000)
    expect(resultado.porcentajeUso).toBe(50)
  })

  it('maneja valor aprobado cero', () => {
    const resultado = calcularDisponibilidad(0, 0, 5000000)
    expect(resultado.porcentajeUso).toBe(0)
    expect(resultado.esDisponible).toBe(false)
  })
})

// =============================================================================
// calcularPorcentajeEjecucion
// =============================================================================

describe('calcularPorcentajeEjecucion', () => {
  it('calcula porcentaje correcto', () => {
    expect(calcularPorcentajeEjecucion(5000000, 10000000)).toBe(50)
    expect(calcularPorcentajeEjecucion(10000000, 10000000)).toBe(100)
    expect(calcularPorcentajeEjecucion(0, 10000000)).toBe(0)
  })

  it('retorna 0 si valor aprobado es 0 (evita division por cero)', () => {
    expect(calcularPorcentajeEjecucion(5000000, 0)).toBe(0)
  })
})

// =============================================================================
// distribuirValorProporcional
// =============================================================================

describe('distribuirValorProporcional', () => {
  it('distribuye correctamente por proporciones', () => {
    const resultado = distribuirValorProporcional(1000000, [60, 40])
    expect(resultado[0]).toBe(600000)
    expect(resultado[1]).toBe(400000)
  })

  it('distribuye equitativamente con proporciones iguales', () => {
    const resultado = distribuirValorProporcional(900000, [33.33, 33.33, 33.34])
    const suma = resultado.reduce((a, b) => a + b, 0)
    expect(Math.abs(suma - 900000)).toBeLessThan(1) // tolerancia de redondeo
  })

  it('retorna ceros si proporciones suman cero', () => {
    const resultado = distribuirValorProporcional(1000000, [0, 0, 0])
    expect(resultado).toEqual([0, 0, 0])
  })
})

// =============================================================================
// validarSumaMultirrubro
// =============================================================================

describe('validarSumaMultirrubro', () => {
  it('valida cuando la suma coincide exactamente', () => {
    const detalles = [{ valor: 600000 }, { valor: 400000 }]
    expect(validarSumaMultirrubro(detalles as any, 1000000)).toBe(true)
  })

  it('valida dentro de tolerancia', () => {
    const detalles = [{ valor: 600000.005 }, { valor: 400000 }]
    expect(validarSumaMultirrubro(detalles as any, 1000000)).toBe(true)
  })

  it('rechaza fuera de tolerancia', () => {
    const detalles = [{ valor: 600000 }, { valor: 300000 }]
    expect(validarSumaMultirrubro(detalles as any, 1000000)).toBe(false)
  })
})

// =============================================================================
// aplicarPorcentaje
// =============================================================================

describe('aplicarPorcentaje', () => {
  it('aplica incremento porcentual', () => {
    expect(aplicarPorcentaje(1000000, 10)).toBe(1100000)
  })

  it('aplica descuento porcentual', () => {
    expect(aplicarPorcentaje(1000000, -10)).toBe(900000)
  })

  it('no cambia con porcentaje cero', () => {
    expect(aplicarPorcentaje(1000000, 0)).toBe(1000000)
  })
})

// =============================================================================
// calcularEstadisticasCDPs
// =============================================================================

describe('calcularEstadisticasCDPs', () => {
  it('calcula estadisticas basicas', () => {
    const cdps = [
      { valor_solicitado: 1000000, estado: 'ELABORADO' },
      { valor_solicitado: 2000000, estado: 'EXPEDIDO' },
      { valor_solicitado: 3000000, estado: 'ELABORADO' },
    ] as any[]

    const stats = calcularEstadisticasCDPs(cdps)
    expect(stats.cantidadTotal).toBe(3)
    expect(stats.valorTotal).toBe(6000000)
    expect(stats.valorPromedio).toBe(2000000)
    expect(stats.valorMinimo).toBe(1000000)
    expect(stats.valorMaximo).toBe(3000000)
    expect(stats.porEstado).toEqual({ ELABORADO: 2, EXPEDIDO: 1 })
  })

  it('maneja array vacio', () => {
    const stats = calcularEstadisticasCDPs([])
    expect(stats.cantidadTotal).toBe(0)
    expect(stats.valorTotal).toBe(0)
    expect(stats.valorPromedio).toBe(0)
  })
})
```

### presupuestal/__tests__/utils/equilibrioValidation.test.ts

```typescript
/**
 * Tests unitarios para validacion de equilibrio presupuestal
 * Modulo presupuestal - GESPRECON
 */

import { describe, it, expect } from 'vitest'
import {
  validarEquilibrioAdicionReduccion,
  validarEquilibrioTraslados,
  validarEquilibrio,
} from '@/modules/presupuestal/modificaciones/utils/equilibrioValidation'
import { TipoModificacion } from '@/modules/presupuestal/modificaciones/types/modificaciones.types'

describe('validarEquilibrioAdicionReduccion', () => {
  it('equilibrado cuando ingresos == gastos', () => {
    const ingresos = [{ valor: 5000000 }, { valor: 3000000 }]
    const gastos = [{ valor: 8000000 }]
    const resultado = validarEquilibrioAdicionReduccion(ingresos, gastos)
    expect(resultado.equilibrado).toBe(true)
    expect(resultado.diferencia).toBe(0)
    expect(resultado.tipo).toBe('success')
  })

  it('desequilibrado cuando ingresos > gastos', () => {
    const ingresos = [{ valor: 10000000 }]
    const gastos = [{ valor: 8000000 }]
    const resultado = validarEquilibrioAdicionReduccion(ingresos, gastos)
    expect(resultado.equilibrado).toBe(false)
    expect(resultado.diferencia).toBe(2000000)
    expect(resultado.tipo).toBe('warning')
  })

  it('desequilibrado cuando gastos > ingresos', () => {
    const ingresos = [{ valor: 5000000 }]
    const gastos = [{ valor: 8000000 }]
    const resultado = validarEquilibrioAdicionReduccion(ingresos, gastos)
    expect(resultado.equilibrado).toBe(false)
    expect(resultado.diferencia).toBe(-3000000)
  })
})

describe('validarEquilibrioTraslados', () => {
  it('equilibrado cuando aumentos == disminuciones', () => {
    const rubros = [
      { valor: 5000000, tipo_movimiento: 'AUMENTO' as const },
      { valor: 5000000, tipo_movimiento: 'DISMINUCION' as const },
    ]
    const resultado = validarEquilibrioTraslados(rubros)
    expect(resultado.equilibrado).toBe(true)
    expect(resultado.diferencia).toBe(0)
  })

  it('desequilibrado cuando los traslados no suman cero', () => {
    const rubros = [
      { valor: 5000000, tipo_movimiento: 'AUMENTO' as const },
      { valor: 3000000, tipo_movimiento: 'DISMINUCION' as const },
    ]
    const resultado = validarEquilibrioTraslados(rubros)
    expect(resultado.equilibrado).toBe(false)
  })
})

describe('validarEquilibrio (dispatcher)', () => {
  it('aplica validacion de adicion para tipo ADICION', () => {
    const resultado = validarEquilibrio(
      [TipoModificacion.ADICION],
      [{ valor: 5000000 }],
      [{ valor: 5000000 }]
    )
    expect(resultado.equilibrado).toBe(true)
  })

  it('aplica validacion de traslados para tipo CREDITO', () => {
    const resultado = validarEquilibrio(
      [TipoModificacion.CREDITO],
      [],
      [
        { valor: 5000000, tipo_movimiento: 'AUMENTO' as const },
        { valor: 5000000, tipo_movimiento: 'DISMINUCION' as const },
      ]
    )
    expect(resultado.equilibrado).toBe(true)
  })

  it('retorna equilibrado sin tipos seleccionados', () => {
    const resultado = validarEquilibrio([], [], [])
    expect(resultado.equilibrado).toBe(true)
    expect(resultado.tipo).toBe('warning')
  })
})
```

### beneficiarios/__tests__/beneficiario.validators.test.ts

```typescript
/**
 * Tests unitarios para validadores Zod de beneficiarios
 * Modulo beneficiarios - GESPRECON
 */

import { describe, it, expect } from 'vitest'
import { beneficiarioSchema, validators } from '@/modules/beneficiarios/validators/beneficiario.validators'
import {
  TipoBeneficiario,
  TipoPersona,
  TipoIdentificacion,
} from '@/modules/beneficiarios/types/beneficiarios.types'

// =============================================================================
// Datos base para tests
// =============================================================================

const personaNaturalValida = {
  tipo_beneficiario: TipoBeneficiario.PROVEEDOR,
  tipo_persona: TipoPersona.NATURAL,
  tipo_identificacion: TipoIdentificacion.CC,
  numero_identificacion: '1234567890',
  primer_nombre: 'Juan',
  segundo_nombre: '',
  primer_apellido: 'Perez',
  segundo_apellido: 'Garcia',
  razon_social: '',
  direccion: 'Calle 123 # 45 - 67 Barrio Centro',
  ciudad: '',
  departamento: '',
  telefono: '',
  email: '',
  cargo: '',
  fecha_nacimiento: '',
}

const personaJuridicaValida = {
  tipo_beneficiario: TipoBeneficiario.PROVEEDOR,
  tipo_persona: TipoPersona.JURIDICA,
  tipo_identificacion: TipoIdentificacion.NIT,
  numero_identificacion: '900123456-1',
  primer_nombre: '',
  segundo_nombre: '',
  primer_apellido: '',
  segundo_apellido: '',
  razon_social: 'Empresa de Prueba SAS',
  direccion: 'Carrera 10 # 20 - 30 Piso 5',
  ciudad: '',
  departamento: '',
  telefono: '',
  email: '',
  cargo: '',
  fecha_nacimiento: '',
}

// =============================================================================
// Schema completo - Persona Natural
// =============================================================================

describe('beneficiarioSchema - Persona Natural', () => {
  it('acepta persona natural valida con nombre y apellido', () => {
    const resultado = beneficiarioSchema.safeParse(personaNaturalValida)
    expect(resultado.success).toBe(true)
  })

  it('rechaza persona natural sin primer nombre', () => {
    const datos = { ...personaNaturalValida, primer_nombre: '' }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(false)
    if (!resultado.success) {
      const errors = resultado.error.issues.map(i => i.path.join('.'))
      expect(errors).toContain('primer_nombre')
    }
  })

  it('rechaza persona natural sin primer apellido', () => {
    const datos = { ...personaNaturalValida, primer_apellido: '' }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(false)
    if (!resultado.success) {
      const errors = resultado.error.issues.map(i => i.path.join('.'))
      expect(errors).toContain('primer_apellido')
    }
  })

  it('no requiere razon_social para persona natural', () => {
    const datos = { ...personaNaturalValida, razon_social: '' }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(true)
  })
})

// =============================================================================
// Schema completo - Persona Juridica
// =============================================================================

describe('beneficiarioSchema - Persona Juridica', () => {
  it('acepta persona juridica valida con razon social', () => {
    const resultado = beneficiarioSchema.safeParse(personaJuridicaValida)
    expect(resultado.success).toBe(true)
  })

  it('rechaza persona juridica sin razon social', () => {
    const datos = { ...personaJuridicaValida, razon_social: '' }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(false)
    if (!resultado.success) {
      const errors = resultado.error.issues.map(i => i.path.join('.'))
      expect(errors).toContain('razon_social')
    }
  })

  it('no requiere nombre/apellido para persona juridica', () => {
    const datos = {
      ...personaJuridicaValida,
      primer_nombre: '',
      primer_apellido: '',
    }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(true)
  })
})

// =============================================================================
// Validaciones cruzadas tipo_identificacion / tipo_persona
// =============================================================================

describe('beneficiarioSchema - Validaciones cruzadas', () => {
  it('rechaza NIT para persona natural', () => {
    const datos = {
      ...personaNaturalValida,
      tipo_identificacion: TipoIdentificacion.NIT,
      numero_identificacion: '900123456-1',
    }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(false)
    if (!resultado.success) {
      const errors = resultado.error.issues.map(i => i.path.join('.'))
      expect(errors).toContain('tipo_identificacion')
    }
  })

  it('acepta CC para persona natural', () => {
    const resultado = beneficiarioSchema.safeParse(personaNaturalValida)
    expect(resultado.success).toBe(true)
  })

  it('acepta NIT para persona juridica', () => {
    const resultado = beneficiarioSchema.safeParse(personaJuridicaValida)
    expect(resultado.success).toBe(true)
  })
})

// =============================================================================
// Direccion obligatoria
// =============================================================================

describe('beneficiarioSchema - Direccion obligatoria', () => {
  it('rechaza direccion vacia', () => {
    const datos = { ...personaNaturalValida, direccion: '' }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(false)
  })

  it('rechaza direccion menor a 10 caracteres', () => {
    const datos = { ...personaNaturalValida, direccion: 'Calle 1' }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(false)
  })

  it('acepta direccion con 10+ caracteres', () => {
    const datos = { ...personaNaturalValida, direccion: 'Calle 123 # 45' }
    const resultado = beneficiarioSchema.safeParse(datos)
    expect(resultado.success).toBe(true)
  })
})

// =============================================================================
// Validadores individuales
// =============================================================================

describe('validators.cedula', () => {
  it('acepta cedulas de 6 a 10 digitos', () => {
    expect(validators.cedula.safeParse('123456').success).toBe(true)
    expect(validators.cedula.safeParse('1234567890').success).toBe(true)
  })

  it('rechaza cedulas fuera del rango', () => {
    expect(validators.cedula.safeParse('12345').success).toBe(false)
    expect(validators.cedula.safeParse('12345678901').success).toBe(false)
  })

  it('rechaza cedulas con letras', () => {
    expect(validators.cedula.safeParse('12345ABC').success).toBe(false)
  })
})

describe('validators.nit', () => {
  it('acepta NIT con digito de verificacion', () => {
    expect(validators.nit.safeParse('900123456-1').success).toBe(true)
  })

  it('acepta NIT sin digito de verificacion', () => {
    expect(validators.nit.safeParse('900123456').success).toBe(true)
  })

  it('rechaza NIT demasiado corto', () => {
    expect(validators.nit.safeParse('12345678').success).toBe(false)
  })
})

describe('validators.email', () => {
  it('acepta email valido', () => {
    expect(validators.email.safeParse('user@example.com').success).toBe(true)
  })

  it('acepta string vacio (campo opcional)', () => {
    expect(validators.email.safeParse('').success).toBe(true)
  })

  it('rechaza email invalido', () => {
    expect(validators.email.safeParse('not-an-email').success).toBe(false)
  })
})

describe('validators.telefono', () => {
  it('acepta formatos colombianos comunes', () => {
    expect(validators.telefono.safeParse('3001234567').success).toBe(true)
    expect(validators.telefono.safeParse('(601)1234567').success).toBe(true)
    expect(validators.telefono.safeParse('601-1234567').success).toBe(true)
  })

  it('rechaza telefono con letras', () => {
    expect(validators.telefono.safeParse('ABC1234567').success).toBe(false)
  })
})
```

### beneficiarios/__tests__/beneficiariosService.test.ts

```typescript
/**
 * Tests unitarios para el servicio de beneficiarios
 * Modulo beneficiarios - GESPRECON
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { beneficiariosService } from '@/modules/beneficiarios/services/beneficiariosService'
import api from '@/services/api'

// Mock del modulo api
vi.mock('@/services/api', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
  }
}))

const mockBeneficiario = {
  id: 1,
  tipo_beneficiario: 'PROVEEDOR',
  tipo_persona: 'NATURAL',
  tipo_identificacion: 'CC',
  numero_identificacion: '1234567890',
  primer_nombre: 'Juan',
  primer_apellido: 'Perez',
  direccion: 'Calle 123 # 45 - 67',
  estado: 'ACTIVO',
  created_at: '2024-01-01',
  updated_at: '2024-01-01',
  created_by: 'admin',
  empresa: 1,
}

describe('beneficiariosService', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('listar', () => {
    it('retorna beneficiarios de respuesta paginada', async () => {
      vi.mocked(api.get).mockResolvedValue({
        data: { results: [mockBeneficiario], count: 1 }
      })

      const resultado = await beneficiariosService.listar()
      expect(resultado).toEqual([mockBeneficiario])
      expect(api.get).toHaveBeenCalledWith('/beneficiarios/beneficiarios/')
    })

    it('retorna beneficiarios de respuesta array directo', async () => {
      vi.mocked(api.get).mockResolvedValue({
        data: [mockBeneficiario]
      })

      const resultado = await beneficiariosService.listar()
      expect(resultado).toEqual([mockBeneficiario])
    })

    it('retorna array vacio para respuesta inesperada', async () => {
      vi.mocked(api.get).mockResolvedValue({ data: 'unexpected' })

      const resultado = await beneficiariosService.listar()
      expect(resultado).toEqual([])
    })

    it('construye parametros de filtro correctamente', async () => {
      vi.mocked(api.get).mockResolvedValue({ data: [] })

      await beneficiariosService.listar({
        search: 'Juan',
        tipo_beneficiario: 'PROVEEDOR',
        estado: 'ACTIVO',
      })

      const urlLlamada = vi.mocked(api.get).mock.calls[0][0]
      expect(urlLlamada).toContain('search=Juan')
      expect(urlLlamada).toContain('tipo_beneficiario=PROVEEDOR')
      expect(urlLlamada).toContain('estado=ACTIVO')
    })

    it('propaga errores de la API', async () => {
      vi.mocked(api.get).mockRejectedValue(new Error('Network error'))

      await expect(beneficiariosService.listar()).rejects.toThrow('Network error')
    })
  })

  describe('crear', () => {
    it('envia datos al endpoint correcto', async () => {
      vi.mocked(api.post).mockResolvedValue({ data: mockBeneficiario })

      const datos = {
        tipo_beneficiario: 'PROVEEDOR' as const,
        tipo_persona: 'NATURAL' as const,
        tipo_identificacion: 'CC' as const,
        numero_identificacion: '1234567890',
        primer_nombre: 'Juan',
        primer_apellido: 'Perez',
        direccion: 'Calle 123 # 45 - 67',
      }

      const resultado = await beneficiariosService.crear(datos as any)
      expect(resultado).toEqual(mockBeneficiario)
      expect(api.post).toHaveBeenCalledWith('/beneficiarios/beneficiarios/', datos)
    })
  })

  describe('actualizar', () => {
    it('envia PUT al endpoint con ID', async () => {
      vi.mocked(api.put).mockResolvedValue({ data: mockBeneficiario })

      const datos = { direccion: 'Nueva direccion actualizada' }
      await beneficiariosService.actualizar(1, datos as any)

      expect(api.put).toHaveBeenCalledWith('/beneficiarios/beneficiarios/1/', datos)
    })
  })

  describe('eliminar', () => {
    it('envia DELETE al endpoint con ID', async () => {
      vi.mocked(api.delete).mockResolvedValue({})

      await beneficiariosService.eliminar(1)
      expect(api.delete).toHaveBeenCalledWith('/beneficiarios/beneficiarios/1/')
    })
  })

  describe('activar / inactivar', () => {
    it('activa un beneficiario via POST', async () => {
      vi.mocked(api.post).mockResolvedValue({ data: { ...mockBeneficiario, estado: 'ACTIVO' } })

      const resultado = await beneficiariosService.activar(1)
      expect(resultado.estado).toBe('ACTIVO')
      expect(api.post).toHaveBeenCalledWith('/beneficiarios/beneficiarios/1/activar/', {})
    })

    it('inactiva un beneficiario via POST', async () => {
      vi.mocked(api.post).mockResolvedValue({ data: { ...mockBeneficiario, estado: 'INACTIVO' } })

      const resultado = await beneficiariosService.inactivar(1)
      expect(resultado.estado).toBe('INACTIVO')
      expect(api.post).toHaveBeenCalledWith('/beneficiarios/beneficiarios/1/inactivar/', {})
    })
  })
})
```

---

## 5. Test Infrastructure

### Current Configuration

**Global Vitest config:** Not found at project root. The only vitest config is a module-local one at `modules/nomina/components/__tests__/vitest.config.ts` that uses non-standard Vitest properties (`testEnvironment` instead of `test.environment`, `testMatch` instead of `test.include`). Tests likely run via the default Vitest resolution from `package.json` scripts.

**Vite config (`vite.config.ts`):** Has `@` alias pointing to `./src` but no `test` section. Vitest auto-discovers config from Vite when there is no separate `vitest.config.ts` at the root.

**Setup file:** `src/test/setup.ts` mocks `localStorage`, `sessionStorage`, and `window.location`. Minimal but functional.

**Package scripts:**
- `npm test` -- runs vitest in watch mode
- `npm run test:run` -- single run
- `npm run test:coverage` -- with coverage
- `npm run test:e2e` -- Playwright

### Recommended Improvements

1. **Create root `vitest.config.ts`** with proper test configuration:
   - `test.environment: 'jsdom'`
   - `test.setupFiles: ['./src/test/setup.ts']`
   - `test.include: ['src/**/*.test.{ts,tsx}']`
   - `test.coverage` with global thresholds
   - Path alias matching vite config

2. **Create shared test utilities** at `src/test/utils/`:
   - `renderWithProviders()` -- wraps component with QueryClientProvider, Router, AuthContext
   - `createMockBeneficiario()`, `createMockCDP()` -- factory functions for test data
   - `mockApiResponse()` -- standardized API mock helper

3. **Add `@testing-library/jest-dom`** matchers to setup (for `toBeInTheDocument()`, etc.)

4. **Configure coverage thresholds** incrementally:
   - Phase 1: 20% global (achievable with proposed tests)
   - Phase 2: 50% for utils/services
   - Phase 3: 40% overall

---

## Recommended Test Roadmap

### Phase 1: Pure Functions and Validators (Week 1-2) -- HIGHEST ROI

Focus on **zero-dependency utility functions** that can be tested immediately without React rendering or mocking.

| Module | Target Files | Est. Tests |
|--------|-------------|------------|
| presupuestal | `disponibilidades/utils/validacionesCDP.ts` | 25 |
| presupuestal | `disponibilidades/utils/calculos.ts` | 20 |
| presupuestal | `modificaciones/utils/equilibrioValidation.ts` | 10 |
| presupuestal | `disponibilidades/schemas/cdp.validation.schemas.ts` | 15 |
| beneficiarios | `validators/beneficiario.validators.ts` | 20 |
| gestion-empresas | `domain/validators/empresa.validators.ts` | 10 |
| **Total** | | **~100 tests** |

### Phase 2: Service Layer (Week 3-4)

Test API service modules with mocked `axios`/`api` instances.

| Module | Target Files | Est. Tests |
|--------|-------------|------------|
| beneficiarios | `services/beneficiariosService.ts` | 15 |
| presupuestal | `disponibilidades/services/cdp.crud.service.ts` | 15 |
| presupuestal | `registros/services/rpService.ts` | 10 |
| presupuestal | `obligaciones/services/op.service.ts` | 10 |
| contabilidad | `services/asiento-contable.service.ts` | 10 |
| autenticacion | `services/authService.ts` | 10 |
| **Total** | | **~70 tests** |

### Phase 3: Hooks and Component Tests (Week 5-8)

Test React hooks with `renderHook` and key page components.

| Module | Target | Est. Tests |
|--------|--------|------------|
| presupuestal | `useCDP`, `useListaCDP`, `useCDPLineas` | 20 |
| beneficiarios | `useBeneficiarioForm`, `useBeneficiarios` | 15 |
| presupuestal | CDPFormShadcn component | 15 |
| beneficiarios | FormularioBeneficiario component | 10 |
| contabilidad | AsientoContableForm component | 10 |
| vigencias | `useVigencia`, VigenciaSelector | 10 |
| **Total** | | **~80 tests** |

### Phase 4: E2E Critical Paths (Week 9-10)

Playwright tests for the most critical user workflows.

| Flow | Description |
|------|-------------|
| CDP Creation | Login -> Navigate to CDPs -> Create CDP -> Verify in list |
| RP from CDP | Select CDP -> Create RP -> Verify linkage |
| Beneficiario CRUD | Create Natural person -> Edit -> Inactivate -> Reactivate |
| Budget Modification | Create modification -> Validate equilibrium -> Approve |
| Vigencia Management | Select vigencia -> Verify all modules filter by vigencia |

---

### Priority Summary

```
P0 (CRITICO):  presupuestal utils + validators  -- 70 tests
P1 (ALTO):     beneficiarios validators + service -- 35 tests
P2 (ALTO):     presupuestal + contabilidad services -- 45 tests
P3 (MEDIO):    hooks + component tests -- 80 tests
P4 (BAJO):     remaining modules (config, superadmin, etc.)
P5 (DESEABLE): comprehensive E2E suite
```

Estimated effort to reach meaningful coverage: **4-6 developer-weeks** for Phases 1-3 (~250 tests), bringing estimated coverage from ~5% to ~35-40%.
