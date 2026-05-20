/**
 * Tests unitarios: AsientoContableService
 * Cubre: handleApiError, buildUrlWithFilters, llamadas API
 */

import { describe, test, expect, vi, beforeEach, afterEach } from 'vitest'

import AsientoContableService from '../../services/asiento-contable.service'

// Mock de api
vi.mock('@/services/api', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}))

import api from '@/services/api'

// ============================================================================
// handleApiError
// ============================================================================

describe('AsientoContableService.handleApiError', () => {
  test('extrae mensaje de error de respuesta API', () => {
    const error = {
      response: {
        data: { message: 'Asiento no encontrado' },
      },
    }
    expect(AsientoContableService.handleApiError(error)).toBe('Asiento no encontrado')
  })

  test('retorna mensaje generico si no hay respuesta estructurada', () => {
    const error = new Error('Network failure')
    expect(AsientoContableService.handleApiError(error)).toBe(
      'Error al procesar la solicitud de asiento contable'
    )
  })

  test('retorna mensaje generico para error null', () => {
    expect(AsientoContableService.handleApiError(null)).toBe(
      'Error al procesar la solicitud de asiento contable'
    )
  })

  test('retorna mensaje generico para error string', () => {
    expect(AsientoContableService.handleApiError('algo fallo')).toBe(
      'Error al procesar la solicitud de asiento contable'
    )
  })

  test('retorna "Error desconocido" si response.data no tiene message', () => {
    const error = {
      response: {
        data: {},
      },
    }
    expect(AsientoContableService.handleApiError(error)).toBe('Error desconocido')
  })
})

// ============================================================================
// buildUrlWithFilters
// ============================================================================

describe('AsientoContableService.buildUrlWithFilters', () => {
  test('retorna base URL sin filtros', () => {
    expect(AsientoContableService.buildUrlWithFilters('/api/asientos')).toBe(
      '/api/asientos'
    )
  })

  test('retorna base URL si filtros es undefined', () => {
    expect(
      AsientoContableService.buildUrlWithFilters('/api/asientos', undefined)
    ).toBe('/api/asientos')
  })

  test('agrega filtros como query params', () => {
    const url = AsientoContableService.buildUrlWithFilters('/api/asientos', {
      estado: 'BORRADOR',
      tipo_asiento: 'MANUAL',
    })
    expect(url).toContain('estado=BORRADOR')
    expect(url).toContain('tipo_asiento=MANUAL')
    expect(url).toContain('?')
  })

  test('omite valores undefined, null y vacios', () => {
    const url = AsientoContableService.buildUrlWithFilters('/api/asientos', {
      estado: 'BORRADOR',
      tipo_asiento: undefined,
      search: '',
      periodo: undefined,
    })
    expect(url).toContain('estado=BORRADOR')
    expect(url).not.toContain('tipo_asiento')
    expect(url).not.toContain('search')
    expect(url).not.toContain('periodo')
  })

  test('filtros vacios retornan base URL', () => {
    const url = AsientoContableService.buildUrlWithFilters('/api/asientos', {})
    expect(url).toBe('/api/asientos')
  })

  test('incluye paginacion', () => {
    const url = AsientoContableService.buildUrlWithFilters('/api/asientos', {
      page: 2,
      page_size: 10,
    })
    expect(url).toContain('page=2')
    expect(url).toContain('page_size=10')
  })
})

// ============================================================================
// API calls (mocked)
// ============================================================================

describe('AsientoContableService - API calls', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  test('obtenerAsientos llama GET con filtros', async () => {
    const mockResponse = {
      data: {
        success: true,
        data: { count: 0, next: null, previous: null, results: [] },
        status: 200,
      },
    }
    vi.mocked(api.get).mockResolvedValue(mockResponse)

    await AsientoContableService.obtenerAsientos({ estado: 'BORRADOR' })

    expect(api.get).toHaveBeenCalledWith(
      expect.stringContaining('/contabilidad/comprobantes/')
    )
  })

  test('crearAsiento llama POST', async () => {
    const mockResponse = {
      data: {
        success: true,
        data: { id: 'new-1', numero: 'AC-2026-0001' },
        status: 201,
      },
    }
    vi.mocked(api.post).mockResolvedValue(mockResponse)

    const datos = {
      tipo_asiento: 'MANUAL' as const,
      descripcion: 'Nuevo asiento',
      fecha: '2026-03-01',
      periodo: 'PER-2026-03',
      moneda: 'COP',
      tasa_cambio: 1,
      detalles: [],
    }

    await AsientoContableService.crearAsiento(datos)

    expect(api.post).toHaveBeenCalledWith(
      '/contabilidad/comprobantes/',
      datos
    )
  })

  test('aprobarAsiento llama POST con comentarios', async () => {
    const mockResponse = {
      data: { success: true, data: { id: 'as-001' }, status: 200 },
    }
    vi.mocked(api.post).mockResolvedValue(mockResponse)

    await AsientoContableService.aprobarAsiento('as-001', 'Revisado y correcto')

    expect(api.post).toHaveBeenCalledWith(
      '/contabilidad/comprobantes/as-001/aprobar/',
      { comentarios: 'Revisado y correcto' }
    )
  })

  test('anularAsiento llama POST con motivo', async () => {
    const mockResponse = {
      data: { success: true, data: { id: 'as-001' }, status: 200 },
    }
    vi.mocked(api.post).mockResolvedValue(mockResponse)

    await AsientoContableService.anularAsiento('as-001', 'Error en registro')

    expect(api.post).toHaveBeenCalledWith(
      '/contabilidad/comprobantes/as-001/anular/',
      { motivo: 'Error en registro' }
    )
  })

  test('eliminarAsiento llama DELETE', async () => {
    const mockResponse = {
      data: { success: true, status: 204 },
    }
    vi.mocked(api.delete).mockResolvedValue(mockResponse)

    await AsientoContableService.eliminarAsiento('as-001')

    expect(api.delete).toHaveBeenCalledWith(
      '/contabilidad/comprobantes/as-001/'
    )
  })

  test('obtenerMetricas llama GET metricas endpoint', async () => {
    const mockResponse = {
      data: { success: true, data: {}, status: 200 },
    }
    vi.mocked(api.get).mockResolvedValue(mockResponse)

    await AsientoContableService.obtenerMetricas()

    expect(api.get).toHaveBeenCalledWith(
      '/contabilidad/comprobantes/metricas/'
    )
  })

  test('duplicarAsiento llama POST con nueva fecha y descripcion', async () => {
    const mockResponse = {
      data: { success: true, data: { id: 'as-002' }, status: 201 },
    }
    vi.mocked(api.post).mockResolvedValue(mockResponse)

    await AsientoContableService.duplicarAsiento(
      'as-001',
      '2026-04-01',
      'Copia del asiento original'
    )

    expect(api.post).toHaveBeenCalledWith(
      '/contabilidad/comprobantes/as-001/duplicar/',
      {
        nueva_fecha: '2026-04-01',
        nueva_descripcion: 'Copia del asiento original',
      }
    )
  })

  test('obtenerAsientos propaga errores', async () => {
    vi.mocked(api.get).mockRejectedValue(new Error('Network error'))

    await expect(
      AsientoContableService.obtenerAsientos()
    ).rejects.toThrow('Network error')
  })
})
