/**
 * @vitest-environment jsdom
 * Pruebas unitarias para el componente FlujoLiquidacionNominaModal
 */

import React from 'react'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import '@testing-library/jest-dom/vitest'
import { FlujoLiquidacionNominaModal } from '../FlujoLiquidacionNominaModal'
import { liquidacionNominaService } from '../../services/integrationService'

// Mock del contexto de vigencias
vi.mock('@/contexts/VigenciaContextDefinition', () => ({
  useVigenciaContext: () => ({
    vigenciaActual: { id: 1, anio: 2025, estado: 'ABIERTA' },
    vigencias: [],
    modoConsulta: false,
    loading: false,
    error: null,
    cambiarVigencia: vi.fn(),
    volverVigenciaActual: vi.fn(),
    recargarVigencias: vi.fn(),
    crearVigenciaFutura: vi.fn(),
    crearVigenciaHistorica: vi.fn(),
    cerrarVigencia: vi.fn(),
    activarVigencia: vi.fn(),
  }),
}))

// Mock del servicio
vi.mock('../../services/integrationService', () => ({
  liquidacionNominaService: {
    iniciarLiquidacion: vi.fn(),
    procesarPasoLiquidacion: vi.fn(),
    completarLiquidacion: vi.fn(),
    obtenerEstadoLiquidacion: vi.fn()
  },
  presupuestalIntegrationService: {
    validarDisponibilidadNomina: vi.fn(),
    generarRPNomina: vi.fn(),
    generarOPNomina: vi.fn(),
  },
  contabilidadIntegrationService: {
    generarAsientoNomina: vi.fn(),
    conciliarNominaContable: vi.fn(),
  },
}))

describe('FlujoLiquidacionNominaModal', () => {
  const mockOnOpenChange = vi.fn()
  const mockOnSuccess = vi.fn()
  
  beforeEach(() => {
    vi.clearAllMocks()
  })
  
  it('debería renderizar el modal cuando está abierto', () => {
    render(
      <FlujoLiquidacionNominaModal
        open={true}
        onOpenChange={mockOnOpenChange}
        onSuccess={mockOnSuccess}
      />
    )
    
    expect(screen.getByText('Flujo Completo de Liquidación de Nómina')).toBeInTheDocument()
  })
  
  it('no debería renderizar el modal cuando está cerrado', () => {
    render(
      <FlujoLiquidacionNominaModal
        open={false}
        onOpenChange={mockOnOpenChange}
        onSuccess={mockOnSuccess}
      />
    )
    
    expect(screen.queryByText('Flujo Completo de Liquidación de Nómina')).not.toBeInTheDocument()
  })
  
  it('debería mostrar la sección de configuración del proceso', () => {
    render(
      <FlujoLiquidacionNominaModal
        open={true}
        onOpenChange={mockOnOpenChange}
        onSuccess={mockOnSuccess}
      />
    )
    
    expect(screen.getByText('1. Configuración del Proceso')).toBeInTheDocument()
    expect(screen.getByLabelText('Validar disponibilidad presupuestal')).toBeInTheDocument()
    expect(screen.getByLabelText('Generar RP automáticamente')).toBeInTheDocument()
    expect(screen.getByLabelText('Generar OP automáticamente')).toBeInTheDocument()
    expect(screen.getByLabelText('Generar asiento contable')).toBeInTheDocument()
  })

  it('debería tener las opciones de configuración habilitadas por defecto', () => {
    render(
      <FlujoLiquidacionNominaModal
        open={true}
        onOpenChange={mockOnOpenChange}
        onSuccess={mockOnSuccess}
      />
    )
    
    expect(screen.getByLabelText('Validar disponibilidad presupuestal')).toBeChecked()
    expect(screen.getByLabelText('Generar RP automáticamente')).toBeChecked()
    expect(screen.getByLabelText('Generar OP automáticamente')).toBeChecked()
    expect(screen.getByLabelText('Generar asiento contable')).toBeChecked()
  })

  it('debería permitir desactivar opciones de configuración', async () => {
    render(
      <FlujoLiquidacionNominaModal
        open={true}
        onOpenChange={mockOnOpenChange}
        onSuccess={mockOnSuccess}
      />
    )
    
    const checkbox = screen.getByLabelText('Validar disponibilidad presupuestal')
    fireEvent.click(checkbox)
    
    expect(checkbox).not.toBeChecked()
  })

  it('debería iniciar liquidación al hacer clic en el botón', async () => {
    const mockResponse = {
      exito: true,
      datos: {
        id: 'test-123',
        estado: 'EN_PROCESO',
      }
    }
    
    vi.mocked(liquidacionNominaService).iniciarLiquidacion.mockResolvedValue(mockResponse)
    
    render(
      <FlujoLiquidacionNominaModal
        open={true}
        onOpenChange={mockOnOpenChange}
        onSuccess={mockOnSuccess}
      />
    )
    
    const iniciarButton = screen.getByRole('button', { name: /iniciar proceso de liquidaci/i })
    fireEvent.click(iniciarButton)
    
    await waitFor(() => {
      expect(liquidacionNominaService.iniciarLiquidacion).toHaveBeenCalled()
    })
  })

  it('debería mostrar la descripción del proceso', () => {
    render(
      <FlujoLiquidacionNominaModal
        open={true}
        onOpenChange={mockOnOpenChange}
        onSuccess={mockOnSuccess}
      />
    )
    
    expect(screen.getByText(/Proceso completo de liquidación de nómina/)).toBeInTheDocument()
  })

  it('debería llamar a onSuccess cuando no se ha completado el flujo', () => {
    render(
      <FlujoLiquidacionNominaModal
        open={true}
        onOpenChange={mockOnOpenChange}
        onSuccess={mockOnSuccess}
      />
    )
    
    // No debe haberse llamado a onSuccess sin completar el flujo
    expect(mockOnSuccess).not.toHaveBeenCalled()
  })
})