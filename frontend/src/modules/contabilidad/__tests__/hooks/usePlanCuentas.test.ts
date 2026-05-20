/**
 * Tests unitarios: Hook usePlanCuentas (TanStack Query)
 * Cubre: query de cuentas, metricas, mutaciones CRUD, paginacion, filtros
 *
 * @vitest-environment jsdom
 */

import { describe, test, expect, vi, beforeEach, afterEach } from 'vitest'
import { renderHook, waitFor, act } from '@testing-library/react'
import React from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import { usePlanCuentas, planCuentasQueryKeys } from '../../hooks/usePlanCuentas'

import type {
  PlanCuentas,
  MetricasPlanCuentas,
  FiltrosPlanCuentas,
} from '../../types/plan-cuentas.types'

import type { ApiResponse, PaginatedResponse } from '../../types/contabilidad.types'

// Mock del servicio
vi.mock('../../services/plan-cuentas.service', () => ({
  default: {
    obtenerCuentas: vi.fn(),
    obtenerMetricas: vi.fn(),
    crearCuenta: vi.fn(),
    actualizarCuenta: vi.fn(),
    eliminarCuenta: vi.fn(),
  },
}))

import PlanCuentasService from '../../services/plan-cuentas.service'

// ============================================================================
// HELPERS
// ============================================================================

function createTestQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: 0 },
      mutations: { retry: false },
    },
  })
}

function createWrapper() {
  const queryClient = createTestQueryClient()
  function Wrapper({ children }: { children: React.ReactNode }) {
    return React.createElement(
      QueryClientProvider,
      { client: queryClient },
      children
    )
  }
  return { Wrapper, queryClient }
}

const mockCuenta: PlanCuentas = {
  id: '1',
  codigo: '1',
  codigo_completo: '1',
  nombre_cuenta: 'Activos',
  nivel: 1,
  clase: '1',
  naturaleza: 'DEUDORA',
  tipo_cuenta: 'BALANCE',
  exige_nit: false,
  exige_centro_costo: false,
  exige_documento_referencia: false,
  permite_movimientos: false,
  es_cuenta_consolidadora: true,
  es_cuenta_ajuste: false,
  moneda_funcional: 'COP',
  permite_auxiliares: true,
  empresa: '1',
  activo: true,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  created_by: 'admin',
}

const mockCuentaDetalle: PlanCuentas = {
  ...mockCuenta,
  id: '2',
  codigo: '110505',
  codigo_completo: '110505',
  nombre_cuenta: 'Caja General',
  nivel: 6,
  permite_movimientos: true,
  es_cuenta_consolidadora: false,
}

const mockListResponse: ApiResponse<PaginatedResponse<PlanCuentas>> = {
  success: true,
  data: {
    count: 2,
    next: null,
    previous: null,
    results: [mockCuenta, mockCuentaDetalle],
  },
  status: 200,
}

const mockMetricas: MetricasPlanCuentas = {
  total_cuentas: 500,
  cuentas_activas: 480,
  cuentas_inactivas: 20,
  cuentas_nivel_1: 7,
  cuentas_nivel_2: 40,
  cuentas_nivel_3: 100,
  cuentas_nivel_4: 150,
  cuentas_nivel_5: 120,
  cuentas_nivel_6: 83,
  resumen_por_clase: [],
}

const mockMetricasResponse: ApiResponse<MetricasPlanCuentas> = {
  success: true,
  data: mockMetricas,
  status: 200,
}

// ============================================================================
// QUERY KEYS
// ============================================================================

describe('planCuentasQueryKeys', () => {
  test('all devuelve clave base', () => {
    expect(planCuentasQueryKeys.all).toEqual(['contabilidad', 'plan-cuentas'])
  })

  test('lists agrega "list"', () => {
    expect(planCuentasQueryKeys.lists()).toEqual([
      'contabilidad',
      'plan-cuentas',
      'list',
    ])
  })

  test('list incluye filtros', () => {
    const filtros: FiltrosPlanCuentas = { search: 'caja', clase: '1' }
    expect(planCuentasQueryKeys.list(filtros)).toEqual([
      'contabilidad',
      'plan-cuentas',
      'list',
      filtros,
    ])
  })

  test('metricas genera clave correcta', () => {
    expect(planCuentasQueryKeys.metricas()).toEqual([
      'contabilidad',
      'plan-cuentas',
      'metricas',
    ])
  })
})

// ============================================================================
// usePlanCuentas - Queries
// ============================================================================

describe('usePlanCuentas - Queries', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('inicia en estado de carga', () => {
    vi.mocked(PlanCuentasService.obtenerCuentas).mockReturnValue(
      new Promise(() => {})
    )
    vi.mocked(PlanCuentasService.obtenerMetricas).mockReturnValue(
      new Promise(() => {})
    )

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => usePlanCuentas(), {
      wrapper: Wrapper,
    })

    expect(result.current.loading).toBe(true)
    expect(result.current.cuentas).toEqual([])
  })

  test('carga cuentas exitosamente', async () => {
    vi.mocked(PlanCuentasService.obtenerCuentas).mockResolvedValue(mockListResponse)
    vi.mocked(PlanCuentasService.obtenerMetricas).mockResolvedValue(mockMetricasResponse)

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => usePlanCuentas(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    expect(result.current.cuentas).toHaveLength(2)
    expect(result.current.totalItems).toBe(2)
    expect(result.current.error).toBeNull()
  })

  test('carga metricas exitosamente', async () => {
    vi.mocked(PlanCuentasService.obtenerCuentas).mockResolvedValue(mockListResponse)
    vi.mocked(PlanCuentasService.obtenerMetricas).mockResolvedValue(mockMetricasResponse)

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => usePlanCuentas(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.metricas).not.toBeNull()
    })

    expect(result.current.metricas?.total_cuentas).toBe(500)
    expect(result.current.metricas?.cuentas_activas).toBe(480)
  })

  test('maneja error de servicio', async () => {
    vi.mocked(PlanCuentasService.obtenerCuentas).mockRejectedValue(
      new Error('Error de conexion')
    )
    vi.mocked(PlanCuentasService.obtenerMetricas).mockResolvedValue(mockMetricasResponse)

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => usePlanCuentas(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.error).not.toBeNull()
    })

    expect(result.current.error).toContain('Error')
  })

  test('respeta filtros iniciales', async () => {
    vi.mocked(PlanCuentasService.obtenerCuentas).mockResolvedValue(mockListResponse)
    vi.mocked(PlanCuentasService.obtenerMetricas).mockResolvedValue(mockMetricasResponse)

    const filtros: FiltrosPlanCuentas = { search: 'caja', page: 1, page_size: 10 }
    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => usePlanCuentas(filtros), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    expect(result.current.filtros).toEqual(filtros)
  })

  test('respuesta sin success retorna array vacio de cuentas', async () => {
    const failResponse: ApiResponse<PaginatedResponse<PlanCuentas>> = {
      success: false,
      data: { count: 0, next: null, previous: null, results: [] },
      status: 500,
      message: 'Error interno',
    }
    vi.mocked(PlanCuentasService.obtenerCuentas).mockResolvedValue(failResponse)
    vi.mocked(PlanCuentasService.obtenerMetricas).mockResolvedValue(mockMetricasResponse)

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => usePlanCuentas(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    expect(result.current.cuentas).toEqual([])
  })
})

// ============================================================================
// usePlanCuentas - Acciones
// ============================================================================

describe('usePlanCuentas - Paginacion y Filtros', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(PlanCuentasService.obtenerCuentas).mockResolvedValue(mockListResponse)
    vi.mocked(PlanCuentasService.obtenerMetricas).mockResolvedValue(mockMetricasResponse)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('cambiarPagina actualiza el filtro de pagina', async () => {
    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => usePlanCuentas(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    act(() => {
      result.current.cambiarPagina(3)
    })

    expect(result.current.filtros.page).toBe(3)
  })

  test('actualizarFiltros resetea a pagina 1', async () => {
    const { Wrapper } = createWrapper()
    const { result } = renderHook(
      () => usePlanCuentas({ page: 5, page_size: 20 }),
      { wrapper: Wrapper }
    )

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    act(() => {
      result.current.actualizarFiltros({ search: 'nueva busqueda' })
    })

    expect(result.current.filtros.page).toBe(1)
    expect(result.current.filtros.search).toBe('nueva busqueda')
  })

  test('totalPages se calcula correctamente', async () => {
    const bigResponse: ApiResponse<PaginatedResponse<PlanCuentas>> = {
      success: true,
      data: {
        count: 55,
        next: null,
        previous: null,
        results: [mockCuenta],
      },
      status: 200,
    }
    vi.mocked(PlanCuentasService.obtenerCuentas).mockResolvedValue(bigResponse)

    const { Wrapper } = createWrapper()
    const { result } = renderHook(
      () => usePlanCuentas({ page: 1, page_size: 20 }),
      { wrapper: Wrapper }
    )

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    expect(result.current.totalPages).toBe(3) // ceil(55/20) = 3
    expect(result.current.totalItems).toBe(55)
  })
})
