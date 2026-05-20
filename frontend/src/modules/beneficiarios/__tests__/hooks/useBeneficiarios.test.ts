/**
 * Tests unitarios: Hooks de beneficiarios (TanStack Query)
 * Cubre: useListarBeneficiarios, useCrearBeneficiario, useActualizarBeneficiario,
 *        useEliminarBeneficiario, useObtenerBeneficiario, beneficiariosQueryKeys
 *
 * @vitest-environment jsdom
 */

import { describe, test, expect, vi, beforeEach, afterEach } from 'vitest'
import { renderHook, waitFor, act } from '@testing-library/react'
import React from 'react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'

import {
  useListarBeneficiarios,
  useCrearBeneficiario,
  useActualizarBeneficiario,
  useEliminarBeneficiario,
  useObtenerBeneficiario,
  beneficiariosQueryKeys,
} from '../../hooks/useBeneficiarios'

import type { Beneficiario } from '../../types/beneficiarios.types'

// Mock del servicio
vi.mock('../../services/beneficiariosService', () => ({
  beneficiariosService: {
    listar: vi.fn(),
    listarActivos: vi.fn(),
    listarResponsables: vi.fn(),
    obtenerDetalle: vi.fn(),
    crear: vi.fn(),
    actualizar: vi.fn(),
    actualizarParcial: vi.fn(),
    eliminar: vi.fn(),
    activar: vi.fn(),
    inactivar: vi.fn(),
  },
}))

// Mock de sonner toast
vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}))

// Import mocked service
import { beneficiariosService } from '../../services/beneficiariosService'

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

const mockBeneficiario: Beneficiario = {
  id: 1,
  tipo_beneficiario: 'EMPLEADO',
  tipo_persona: 'NATURAL',
  tipo_identificacion: 'CC',
  numero_identificacion: '1234567890',
  primer_nombre: 'Carlos',
  primer_apellido: 'Garcia',
  direccion: 'Calle 100 No 20-30 Bogota',
  estado: 'ACTIVO',
  nombre_completo: 'Carlos Garcia',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  created_by: 'admin',
  empresa: 1,
}

const mockBeneficiarioJuridico: Beneficiario = {
  id: 2,
  tipo_beneficiario: 'PROVEEDOR',
  tipo_persona: 'JURIDICA',
  tipo_identificacion: 'NIT',
  numero_identificacion: '900123456-1',
  razon_social: 'Empresa SAS',
  direccion: 'Carrera 50 No 10-15 Medellin',
  estado: 'ACTIVO',
  nombre_completo: 'Empresa SAS',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  created_by: 'admin',
  empresa: 1,
}

// ============================================================================
// QUERY KEYS
// ============================================================================

describe('beneficiariosQueryKeys', () => {
  test('all devuelve la clave base', () => {
    expect(beneficiariosQueryKeys.all).toEqual(['beneficiarios'])
  })

  test('lists agrega "list"', () => {
    expect(beneficiariosQueryKeys.lists()).toEqual(['beneficiarios', 'list'])
  })

  test('list incluye filtros', () => {
    const filtros = { search: 'Carlos', estado: 'ACTIVO' as const }
    expect(beneficiariosQueryKeys.list(filtros)).toEqual([
      'beneficiarios',
      'list',
      filtros,
    ])
  })

  test('detail incluye id', () => {
    expect(beneficiariosQueryKeys.detail(42)).toEqual([
      'beneficiarios',
      'detail',
      42,
    ])
  })

  test('activos genera clave correcta', () => {
    expect(beneficiariosQueryKeys.activos()).toEqual([
      'beneficiarios',
      'activos',
    ])
  })

  test('responsables genera clave correcta', () => {
    expect(beneficiariosQueryKeys.responsables()).toEqual([
      'beneficiarios',
      'responsables',
    ])
  })
})

// ============================================================================
// useListarBeneficiarios
// ============================================================================

describe('useListarBeneficiarios', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('inicia en estado de carga', () => {
    vi.mocked(beneficiariosService.listar).mockReturnValue(
      new Promise(() => {}) // Never resolves - stays loading
    )
    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useListarBeneficiarios(), {
      wrapper: Wrapper,
    })

    expect(result.current.isLoading).toBe(true)
    expect(result.current.data).toBeUndefined()
  })

  test('carga lista de beneficiarios exitosamente', async () => {
    const mockData = [mockBeneficiario, mockBeneficiarioJuridico]
    vi.mocked(beneficiariosService.listar).mockResolvedValue(mockData)

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useListarBeneficiarios(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(result.current.data).toEqual(mockData)
    expect(result.current.data).toHaveLength(2)
  })

  test('pasa filtros al servicio', async () => {
    vi.mocked(beneficiariosService.listar).mockResolvedValue([mockBeneficiario])

    const filtros = { search: 'Carlos', estado: 'ACTIVO' as const }
    const { Wrapper } = createWrapper()
    renderHook(() => useListarBeneficiarios(filtros), { wrapper: Wrapper })

    await waitFor(() => {
      expect(beneficiariosService.listar).toHaveBeenCalledWith(filtros)
    })
  })

  test('maneja error de servicio', async () => {
    vi.mocked(beneficiariosService.listar).mockRejectedValue(
      new Error('Error de red')
    )

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useListarBeneficiarios(), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.isError).toBe(true)
    })

    expect(result.current.error).toBeInstanceOf(Error)
  })
})

// ============================================================================
// useObtenerBeneficiario
// ============================================================================

describe('useObtenerBeneficiario', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('obtiene detalle de beneficiario por id', async () => {
    vi.mocked(beneficiariosService.obtenerDetalle).mockResolvedValue(
      mockBeneficiario
    )

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useObtenerBeneficiario(1), {
      wrapper: Wrapper,
    })

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(result.current.data).toEqual(mockBeneficiario)
    expect(beneficiariosService.obtenerDetalle).toHaveBeenCalledWith(1)
  })

  test('no ejecuta query si id es 0', () => {
    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useObtenerBeneficiario(0), {
      wrapper: Wrapper,
    })

    expect(result.current.fetchStatus).toBe('idle')
    expect(beneficiariosService.obtenerDetalle).not.toHaveBeenCalled()
  })

  test('no ejecuta query si enabled es false', () => {
    const { Wrapper } = createWrapper()
    const { result } = renderHook(
      () => useObtenerBeneficiario(1, false),
      { wrapper: Wrapper }
    )

    expect(result.current.fetchStatus).toBe('idle')
    expect(beneficiariosService.obtenerDetalle).not.toHaveBeenCalled()
  })
})

// ============================================================================
// useCrearBeneficiario
// ============================================================================

describe('useCrearBeneficiario', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('crea beneficiario exitosamente', async () => {
    vi.mocked(beneficiariosService.crear).mockResolvedValue(mockBeneficiario)

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useCrearBeneficiario(), {
      wrapper: Wrapper,
    })

    await act(async () => {
      result.current.mutate({
        tipo_beneficiario: 'EMPLEADO',
        tipo_persona: 'NATURAL',
        tipo_identificacion: 'CC',
        numero_identificacion: '1234567890',
        direccion: 'Calle 100 No 20-30 Bogota',
      })
    })

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(beneficiariosService.crear).toHaveBeenCalled()
  })

  test('maneja error al crear beneficiario', async () => {
    const errorResponse = {
      response: {
        data: { error: 'Identificación duplicada' },
      },
    }
    vi.mocked(beneficiariosService.crear).mockRejectedValue(errorResponse)

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useCrearBeneficiario(), {
      wrapper: Wrapper,
    })

    await act(async () => {
      result.current.mutate({
        tipo_beneficiario: 'EMPLEADO',
        tipo_persona: 'NATURAL',
        tipo_identificacion: 'CC',
        numero_identificacion: '1234567890',
        direccion: 'Calle 100 No 20-30 Bogota',
      })
    })

    await waitFor(() => {
      expect(result.current.isError).toBe(true)
    })
  })
})

// ============================================================================
// useActualizarBeneficiario
// ============================================================================

describe('useActualizarBeneficiario', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('actualiza beneficiario exitosamente', async () => {
    const actualizado = { ...mockBeneficiario, primer_nombre: 'Carlos Andres' }
    vi.mocked(beneficiariosService.actualizar).mockResolvedValue(actualizado)

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useActualizarBeneficiario(), {
      wrapper: Wrapper,
    })

    await act(async () => {
      result.current.mutate({
        id: 1,
        data: { primer_nombre: 'Carlos Andres' },
      })
    })

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(beneficiariosService.actualizar).toHaveBeenCalledWith(1, {
      primer_nombre: 'Carlos Andres',
    })
  })
})

// ============================================================================
// useEliminarBeneficiario
// ============================================================================

describe('useEliminarBeneficiario', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('elimina beneficiario exitosamente', async () => {
    vi.mocked(beneficiariosService.eliminar).mockResolvedValue(undefined)

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useEliminarBeneficiario(), {
      wrapper: Wrapper,
    })

    await act(async () => {
      result.current.mutate(1)
    })

    await waitFor(() => {
      expect(result.current.isSuccess).toBe(true)
    })

    expect(beneficiariosService.eliminar).toHaveBeenCalledWith(1)
  })

  test('maneja error al eliminar', async () => {
    vi.mocked(beneficiariosService.eliminar).mockRejectedValue(
      new Error('No se puede eliminar')
    )

    const { Wrapper } = createWrapper()
    const { result } = renderHook(() => useEliminarBeneficiario(), {
      wrapper: Wrapper,
    })

    await act(async () => {
      result.current.mutate(1)
    })

    await waitFor(() => {
      expect(result.current.isError).toBe(true)
    })
  })
})
