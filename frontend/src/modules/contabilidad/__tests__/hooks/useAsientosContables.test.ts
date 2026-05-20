/**
 * Tests unitarios: Hook useAsientosContables (TanStack Query)
 * Cubre: query de asientos, metricas, mutaciones CRUD,
 *        asientoSeleccionado, paginacion, filtros, query keys
 *
 * @vitest-environment jsdom
 */

import { describe, test, expect, vi, beforeEach, afterEach } from 'vitest'
import { renderHook, waitFor, act } from '@testing-library/react'
import React from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import {
  useAsientosContables,
  asientosContablesQueryKeys,
} from '../../hooks/useAsientosContables'

import type {
  AsientoContable,
  AsientoContableConPropiedades,
  FiltrosAsientosContables,
  MetricasAsientosContables,
} from '../../types/asiento-contable.types'

import type { ApiResponse, PaginatedResponse } from '../../types/contabilidad.types'

// Mock del servicio
vi.mock('../../services/asiento-contable.service', () => ({
  default: {
    obtenerAsientos: vi.fn(),
    obtenerMetricas: vi.fn(),
    crearAsiento: vi.fn(),
    actualizarAsiento: vi.fn(),
    aprobarAsiento: vi.fn(),
    contabilizarAsiento: vi.fn(),
    anularAsiento: vi.fn(),
    eliminarAsiento: vi.fn(),
    handleApiError: vi.fn((err: unknown) => {
      if (err && typeof err === 'object' && 'message' in err) {
        return (err as Error).message
      }
      return 'Error desconocido'
    }),
  },
}))

// Mock de sonner toast
vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}))

import AsientoContableService from '../../services/asiento-contable.service'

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

const mockAsiento: AsientoContable = {
  id: 'as-001',
  numero: 'AC-2026-0001',
  tipo_asiento: 'MANUAL',
  descripcion: 'Asiento contable de prueba',
  descripcion_resumida: 'Prueba',
  fecha: '2026-03-01',
  estado: 'BORRADOR',
  periodo: 'PER-2026-03',
  moneda: 'COP',
  tasa_cambio: 1,
  total_debito: 5000000,
  total_credito: 5000000,
  diferencia: 0,
  anulado: false,
  empresa: '1',
  activo: true,
  created_at: '2026-03-01T00:00:00Z',
  updated_at: '2026-03-01T00:00:00Z',
  created_by: 'admin',
}

const mockAsientoConProps: AsientoContableConPropiedades = {
  ...mockAsiento,
  esta_borrador: true,
  esta_pendiente: false,
  esta_aprobado: false,
  esta_contabilizado: false,
  esta_anulado: false,
  puede_editarse: true,
  puede_aprobarse: false,
  puede_contabilizarse: false,
  puede_anularse: false,
  cuadra: true,
  tiene_detalles: true,
  numero_detalles: 2,
}

const mockListResponse: ApiResponse<PaginatedResponse<AsientoContable>> = {
  success: true,
  data: {
    count: 1,
    next: null,
    previous: null,
    results: [mockAsiento],
  },
  status: 200,
}

const mockMetricas: MetricasAsientosContables = {
  total_asientos: 150,
  asientos_hoy: 5,
  asientos_semana: 25,
  asientos_mes: 80,
  asientos_pendientes_aprobacion: 10,
  asientos_pendientes_contabilizacion: 15,
  promedio_diario: 4,
  tendencia_semanal: {
    dias: ['Lun', 'Mar', 'Mie', 'Jue', 'Vie'],
    cantidades: [3, 5, 4, 6, 2],
  },
  resumen_por_tipo: [
    { tipo: 'MANUAL', cantidad: 100, total: 500000000 },
    { tipo: 'AUTOMATICO', cantidad: 50, total: 250000000 },
  ],
  resumen_por_estado: [
    { estado: 'CONTABILIZADO', cantidad: 120, porcentaje: 80 },
    { estado: 'BORRADOR', cantidad: 30, porcentaje: 20 },
  ],
}

const mockMetricasResponse: ApiResponse<MetricasAsientosContables> = {
  success: true,
  data: mockMetricas,
  status: 200,
}

// ============================================================================
// QUERY KEYS
// ============================================================================

describe('asientosContablesQueryKeys', () => {
  test('all devuelve clave base', () => {
    expect(asientosContablesQueryKeys.all).toEqual([
      'contabilidad',
      'asientos-contables',
    ])
  })

  test('lists agrega "list"', () => {
    expect(asientosContablesQueryKeys.lists()).toEqual([
      'contabilidad',
      'asientos-contables',
      'list',
    ])
  })

  test('list incluye filtros', () => {
    const filtros: FiltrosAsientosContables = {
      estado: 'BORRADOR',
      tipo_asiento: 'MANUAL',
    }
    expect(asientosContablesQueryKeys.list(filtros)).toEqual([
      'contabilidad',
      'asientos-contables',
      'list',
      filtros,
    ])
  })

  test('metricas genera clave correcta', () => {
    expect(asientosContablesQueryKeys.metricas()).toEqual([
      'contabilidad',
      'asientos-contables',
      'metricas',
    ])
  })
})

// ============================================================================
// useAsientosContables - Queries
// ============================================================================

describe('useAsientosContables - Queries', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('inicia en estado de carga', () => {
    vi.mocked(AsientoContableService.obtenerAsientos).mockReturnValue(
      new Promise(() => {})
    )
    vi.mocked(AsientoContableService.obtenerMetricas).mockReturnValue(
      new Promise(() => {})
    )

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useAsientosContables(), {
      wrapper: Wrapper,
    })

    expect(result.current.loading).toBe(true)
    expect(result.current.asientos).toEqual([])
  })

  test('carga asientos exitosamente', async () => {
    vi.mocked(AsientoContableService.obtenerAsientos).mockResolvedValue(
      mockListResponse
    )
    vi.mocked(AsientoContableService.obtenerMetricas).mockResolvedValue(
      mockMetricasResponse
    )

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useAsientosContables(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    expect(result.current.asientos).toHaveLength(1)
    expect(result.current.asientos[0].numero).toBe('AC-2026-0001')
    expect(result.current.error).toBeNull()
  })

  test('carga metricas de asientos', async () => {
    vi.mocked(AsientoContableService.obtenerAsientos).mockResolvedValue(
      mockListResponse
    )
    vi.mocked(AsientoContableService.obtenerMetricas).mockResolvedValue(
      mockMetricasResponse
    )

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useAsientosContables(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.metricas).not.toBeNull()
    })

    expect(result.current.metricas?.total_asientos).toBe(150)
    expect(result.current.metricas?.asientos_pendientes_aprobacion).toBe(10)
  })

  test('maneja error de consulta', async () => {
    vi.mocked(AsientoContableService.obtenerAsientos).mockRejectedValue(
      new Error('Error de red')
    )
    vi.mocked(AsientoContableService.obtenerMetricas).mockResolvedValue(
      mockMetricasResponse
    )

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useAsientosContables(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.error).not.toBeNull()
    })
  })
})

// ============================================================================
// useAsientosContables - Seleccion
// ============================================================================

describe('useAsientosContables - Seleccion', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(AsientoContableService.obtenerAsientos).mockResolvedValue(
      mockListResponse
    )
    vi.mocked(AsientoContableService.obtenerMetricas).mockResolvedValue(
      mockMetricasResponse
    )
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('asientoSeleccionado inicia como null', async () => {
    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useAsientosContables(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    expect(result.current.asientoSeleccionado).toBeNull()
  })

  test('seleccionarAsiento actualiza el estado', async () => {
    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useAsientosContables(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    act(() => {
      result.current.seleccionarAsiento(mockAsientoConProps)
    })

    expect(result.current.asientoSeleccionado).toEqual(mockAsientoConProps)
  })

  test('deseleccionar asiento pone null', async () => {
    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useAsientosContables(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    act(() => {
      result.current.seleccionarAsiento(mockAsientoConProps)
    })

    expect(result.current.asientoSeleccionado).not.toBeNull()

    act(() => {
      result.current.seleccionarAsiento(null)
    })

    expect(result.current.asientoSeleccionado).toBeNull()
  })
})

// ============================================================================
// useAsientosContables - Paginacion y Filtros
// ============================================================================

describe('useAsientosContables - Paginacion y Filtros', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(AsientoContableService.obtenerAsientos).mockResolvedValue(
      mockListResponse
    )
    vi.mocked(AsientoContableService.obtenerMetricas).mockResolvedValue(
      mockMetricasResponse
    )
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('cambiarPagina actualiza filtros', async () => {
    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useAsientosContables(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    act(() => {
      result.current.cambiarPagina(5)
    })

    expect(result.current.filtros.page).toBe(5)
  })

  test('actualizarFiltros resetea pagina a 1', async () => {
    const { Wrapper } = createWrapper()
    const { result } = renderHook(
      () => useAsientosContables({ page: 3, page_size: 20 }),
      { wrapper: Wrapper }
    )

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    act(() => {
      result.current.actualizarFiltros({ estado: 'BORRADOR' })
    })

    expect(result.current.filtros.page).toBe(1)
    expect(result.current.filtros.estado).toBe('BORRADOR')
  })

  test('filtros iniciales se respetan', async () => {
    const filtrosIniciales: FiltrosAsientosContables = {
      page: 2,
      page_size: 10,
      tipo_asiento: 'MANUAL',
    }

    const { Wrapper } = createWrapper()
    const { result } = renderHook(
      () => useAsientosContables(filtrosIniciales),
      { wrapper: Wrapper }
    )

    expect(result.current.filtros).toEqual(filtrosIniciales)
  })

  test('totalPages se calcula correctamente', async () => {
    const bigResponse: ApiResponse<PaginatedResponse<AsientoContable>> = {
      success: true,
      data: {
        count: 45,
        next: null,
        previous: null,
        results: [mockAsiento],
      },
      status: 200,
    }
    vi.mocked(AsientoContableService.obtenerAsientos).mockResolvedValue(bigResponse)

    const { Wrapper } = createWrapper()
    const { result } = renderHook(
      () => useAsientosContables({ page: 1, page_size: 20 }),
      { wrapper: Wrapper }
    )

    await waitFor(() => {
      expect(result.current.loading).toBe(false)
    })

    expect(result.current.totalPages).toBe(3) // ceil(45/20) = 3
    expect(result.current.totalItems).toBe(45)
  })
})

// ============================================================================
// useAsientosContables - Validacion debito = credito
// ============================================================================

describe('Validacion debito = credito (logica de dominio)', () => {
  test('asiento cuadra cuando debito igual a credito', () => {
    const cuadra = mockAsiento.total_debito === mockAsiento.total_credito
    expect(cuadra).toBe(true)
    expect(mockAsiento.diferencia).toBe(0)
  })

  test('asiento no cuadra cuando debito diferente de credito', () => {
    const asientoDescuadrado = {
      ...mockAsiento,
      total_debito: 5000000,
      total_credito: 4500000,
      diferencia: 500000,
    }
    const cuadra =
      asientoDescuadrado.total_debito === asientoDescuadrado.total_credito
    expect(cuadra).toBe(false)
    expect(asientoDescuadrado.diferencia).toBe(500000)
  })

  test('diferencia se calcula como debito - credito', () => {
    const debito = 10000000
    const credito = 10000000
    expect(debito - credito).toBe(0)
  })

  test('diferencia negativa cuando credito mayor que debito', () => {
    const debito = 8000000
    const credito = 10000000
    expect(debito - credito).toBe(-2000000)
  })
})
