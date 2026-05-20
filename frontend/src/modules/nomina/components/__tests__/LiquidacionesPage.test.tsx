/**
 * @vitest-environment jsdom
 * Pruebas unitarias para la página de Liquidaciones
 */

import React from 'react'
import { render, screen } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import '@testing-library/jest-dom/vitest'
import { LiquidacionesPage } from '../../pages/LiquidacionesPage'

// Mock de useNominaPeriodos
vi.mock('../../hooks/useNominaPeriodos', () => ({
  useNominaPeriodos: () => ({
    periodos: [],
    loading: false,
    error: null,
    cargarPeriodos: vi.fn(),
  }),
}))

// Mock del servicio de periodos
vi.mock('../../services/periodoNominaService', () => ({
  periodoNominaService: {
    liquidar: vi.fn(),
    cerrar: vi.fn(),
  },
}))

// Mock de sonner
vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}))

describe('LiquidacionesPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })
  
  it('debería renderizar el título de la página', () => {
    render(<LiquidacionesPage />)

    expect(screen.getByText(/periodos de nómina/i)).toBeInTheDocument()
  })

  it('debería mostrar el botón de apertura de periodo', () => {
    render(<LiquidacionesPage />)

    expect(screen.getByRole('button', { name: /apertura de periodo/i })).toBeInTheDocument()
  })
  
  it('debería mostrar la tabla de periodos', () => {
    render(<LiquidacionesPage />)
    
    // La tabla de encabezados
    expect(screen.getByText('Periodo')).toBeInTheDocument()
    expect(screen.getByText('Estado')).toBeInTheDocument()
    expect(screen.getByText('Acciones')).toBeInTheDocument()
  })

  it('debería mostrar mensaje cuando no hay periodos', () => {
    render(<LiquidacionesPage />)

    expect(screen.getByText(/no se han encontrado periodos/i)).toBeInTheDocument()
  })
})