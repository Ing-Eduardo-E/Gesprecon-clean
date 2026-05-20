/**
 * @vitest-environment jsdom
 * Pruebas unitarias para PeriodoNominaListaView.
 *
 * Verifica que el formulario solo muestra los 4 tipos de nómina regular
 * y que los callbacks se invocan correctamente.
 */

import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import '@testing-library/jest-dom/vitest'

// ── Mocks de UI ──────────────────────────────────────────────────────────────
// Puestos directamente en el test para garantizar que se aplican

vi.mock('@/lib/theme', async (importOriginal) => {
  const actual = await importOriginal() as object
  return { ...actual, gespreconTheme: { colors: { primary: '#000' } } }
})

vi.mock('@/components/ui/button', () => ({
  Button: ({ children, onClick, disabled, ...props }: React.PropsWithChildren<{ onClick?: () => void; disabled?: boolean }>) => (
    <button data-testid="button" onClick={onClick} disabled={disabled} {...props}>{children}</button>
  ),
}))

vi.mock('@/components/ui/select', () => ({
  Select: ({ children, value, onValueChange }: React.PropsWithChildren<{ value?: string; onValueChange?: (v: string) => void }>) => (
    <select data-testid="select" aria-label="select" title="select" value={value} onChange={(e) => onValueChange?.(e.target.value)}>
      {children}
    </select>
  ),
  SelectContent: ({ children }: React.PropsWithChildren<object>) => <>{children}</>,
  SelectItem: ({ children, value }: React.PropsWithChildren<{ value?: string }>) => (
    <option value={value}>{children}</option>
  ),
  SelectTrigger: ({ children }: React.PropsWithChildren<object>) => <>{children}</>,
  SelectValue: () => null,
}))

vi.mock('@/components/ui/dialog', () => ({
  Dialog: ({ children, open }: React.PropsWithChildren<{ open?: boolean }>) => (
    open ? <div data-testid="dialog">{children}</div> : null
  ),
  DialogContent: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
  DialogDescription: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
  DialogFooter: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
  DialogHeader: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
  DialogTitle: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
}))

vi.mock('@/components/ui/card', () => ({
  Card: ({ children, ...props }: React.PropsWithChildren<object>) => <div {...props}>{children}</div>,
  CardContent: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
  CardHeader: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
  CardTitle: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
}))

vi.mock('@/components/ui/badge', () => ({
  Badge: ({ children }: React.PropsWithChildren<object>) => <span>{children}</span>,
}))

vi.mock('@/components/ui/input', () => ({
  Input: ({ ...props }) => <input data-testid="input" {...props} />,
}))

vi.mock('@/components/ui/label', () => ({
  Label: ({ children }: React.PropsWithChildren<object>) => <label>{children}</label>,
}))

vi.mock('@/components/ui/collapsible', () => ({
  Collapsible: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
  CollapsibleContent: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
  CollapsibleTrigger: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
}))

vi.mock('lucide-react', () => ({
  Plus: () => null,
  Calendar: () => null,
  ChevronDown: () => null,
  FileText: () => null,
  Info: () => null,
}))

// ── Import del componente ─────────────────────────────────────────────────────

import { PeriodoNominaListaView } from '../../pages/PeriodoNominaListaView'
import type { CreateFormType } from '../../pages/PeriodoNominaListaView'

// ── Helpers ───────────────────────────────────────────────────────────────────

const FORM_DEFAULT: CreateFormType = {
  tipo_periodo: 'mensual',
  anio: 2025,
  mes: 1,
  fecha_inicio: '2025-01-01',
  fecha_fin: '2025-01-31',
  fecha_pago: '',
  fecha_expedicion_documentos: '',
  numero_rp_nomina: '',
  numero_op_nomina: '',
}

function buildProps(overrides: Partial<React.ComponentProps<typeof PeriodoNominaListaView>> = {}) {
  return {
    periodos: { results: [] },
    isLoading: false,
    onSelectPeriodo: vi.fn(),
    showCreateDialog: false,
    setShowCreateDialog: vi.fn(),
    createForm: FORM_DEFAULT,
    setCreateForm: vi.fn(),
    isCreating: false,
    onCreatePeriodo: vi.fn(),
    retroactivoAbierto: false,
    setRetroactivoAbierto: vi.fn(),
    vigenciaAnio: 2025,
    getEstadoBadge: (estado: string) => <span>{estado}</span>,
    formatCurrency: (v: number) => `$${v}`,
    formatDate: (d: string) => d,
    ...overrides,
  }
}

// ── Tests ─────────────────────────────────────────────────────────────────────

describe('PeriodoNominaListaView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('Encabezado', () => {
    it('muestra el título "Periodos de Nómina"', () => {
      render(<PeriodoNominaListaView {...buildProps()} />)
      const headings = screen.getAllByText('Periodos de Nómina')
      expect(headings.length).toBeGreaterThanOrEqual(1)
      expect(headings[0]).toBeInTheDocument()
    })

    it('tiene al menos un botón con texto "Crear Periodo"', () => {
      render(<PeriodoNominaListaView {...buildProps()} />)
      const btns = screen.getAllByText('Crear Periodo')
      expect(btns.length).toBeGreaterThanOrEqual(1)
    })

    it('llama a setShowCreateDialog(true) al pulsar el botón "Crear Periodo" del encabezado', () => {
      const setShowCreateDialog = vi.fn()
      const { container } = render(<PeriodoNominaListaView {...buildProps({ setShowCreateDialog })} />)
      // Buscar botones nativos (no solo mocked) que contienen "Crear Periodo"
      const allBtns = container.querySelectorAll('button')
      const btnCrear = Array.from(allBtns).find(
        (b) => b.textContent?.includes('Crear Periodo') && !b.textContent?.includes('Primer'),
      )
      expect(btnCrear).toBeDefined()
      fireEvent.click(btnCrear!)
      expect(setShowCreateDialog).toHaveBeenCalledWith(true)
    })
  })

  describe('Selector de tipo de periodo', () => {
    it('NO incluye tipos de prestaciones colectivas en el selector de tipo', () => {
      render(<PeriodoNominaListaView {...buildProps({ showCreateDialog: true })} />)

      const selects = screen.getAllByTestId('select')
      // El primer select es el de tipo_periodo
      const opciones = Array.from(selects[0].querySelectorAll('option')).map(
        (o) => (o as HTMLOptionElement).value,
      )

      expect(opciones).not.toContain('prima_servicios')
      expect(opciones).not.toContain('prima_navidad')
      expect(opciones).not.toContain('cesantias')
      expect(opciones).not.toContain('intereses_cesantias')
      expect(opciones).not.toContain('vacaciones')
    })

    it('el selector de tipo contiene exactamente los 4 tipos de nómina regular', () => {
      render(<PeriodoNominaListaView {...buildProps({ showCreateDialog: true })} />)

      const selects = screen.getAllByTestId('select')
      const opciones = Array.from(selects[0].querySelectorAll('option')).map(
        (o) => (o as HTMLOptionElement).value,
      )

      expect(opciones).toEqual(
        expect.arrayContaining(['mensual', 'primera_quincena', 'segunda_quincena', 'liquidacion']),
      )
      expect(opciones).toHaveLength(4)
    })
  })

  describe('Formulario de creación', () => {
    it('el botón Crear está deshabilitado si falta fecha_inicio', () => {
      const props = buildProps({
        showCreateDialog: true,
        createForm: { ...FORM_DEFAULT, fecha_inicio: '' },
      })
      render(<PeriodoNominaListaView {...props} />)
      // El botón de crear en el dialog footer es el ÚLTIMO "Crear Periodo"
      const botonesCrear = screen.getAllByTestId('button').filter(
        (b) => b.textContent?.includes('Crear Periodo') && !b.textContent?.includes('Primer'),
      )
      const btnDialog = botonesCrear[botonesCrear.length - 1]
      expect(btnDialog).toBeDisabled()
    })

    it('el botón Crear está deshabilitado si falta fecha_fin', () => {
      const props = buildProps({
        showCreateDialog: true,
        createForm: { ...FORM_DEFAULT, fecha_fin: '' },
      })
      render(<PeriodoNominaListaView {...props} />)
      const botonesCrear = screen.getAllByTestId('button').filter(
        (b) => b.textContent?.includes('Crear Periodo') && !b.textContent?.includes('Primer'),
      )
      const btnDialog = botonesCrear[botonesCrear.length - 1]
      expect(btnDialog).toBeDisabled()
    })

    it('el botón Crear NO está deshabilitado cuando fechas están completas', () => {
      render(<PeriodoNominaListaView {...buildProps({ showCreateDialog: true })} />)
      // El botón "Crear Periodo" en el dialog footer está habilitado
      const btnCrear = screen.getAllByTestId('button').find(
        (b) => b.textContent?.includes('Crear Periodo'),
      )
      expect(btnCrear).not.toBeDisabled()
    })

    it('llama a onCreatePeriodo al pulsar Crear con fechas completas', () => {
      const onCreatePeriodo = vi.fn()
      render(
        <PeriodoNominaListaView
          {...buildProps({ showCreateDialog: true, onCreatePeriodo })}
        />,
      )
      // El botón del footer del dialog es el último "Crear Periodo" visible
      const botonesCrear = screen.getAllByTestId('button').filter(
        (b) => b.textContent?.includes('Crear Periodo'),
      )
      const btnFooter = botonesCrear[botonesCrear.length - 1]
      fireEvent.click(btnFooter)
      expect(onCreatePeriodo).toHaveBeenCalledTimes(1)
    })

    it('muestra "Creando..." cuando isCreating es true', () => {
      render(
        <PeriodoNominaListaView
          {...buildProps({ showCreateDialog: true, isCreating: true })}
        />,
      )
      expect(screen.getByText('Creando...')).toBeInTheDocument()
    })
  })

  describe('Lista de periodos', () => {
    it('muestra "Cargando periodos..." cuando isLoading es true', () => {
      render(<PeriodoNominaListaView {...buildProps({ isLoading: true })} />)
      expect(screen.getByText('Cargando periodos...')).toBeInTheDocument()
    })

    it('muestra "No hay periodos creados" cuando la lista está vacía', () => {
      render(<PeriodoNominaListaView {...buildProps({ periodos: { results: [] } })} />)
      // Puede haber más de un nodo con el texto (container + p); basta con que exista
      expect(screen.getAllByText('No hay periodos creados').length).toBeGreaterThanOrEqual(1)
    })
  })
})
