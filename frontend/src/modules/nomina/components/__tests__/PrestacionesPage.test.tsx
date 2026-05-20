/**
 * @vitest-environment jsdom
 * Pruebas unitarias para PrestacionesPage.
 *
 * Verifica:
 * - Existencia de las dos pestañas (Individuales / Colectivas)
 * - Botones de acción en cada pestaña
 * - Inicialización del formulario colectivo con fechas auto-rellenas
 * - Selector de tipo colectivo solo muestra tipos de prestaciones
 */

import React from 'react'
import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import '@testing-library/jest-dom/vitest'

// ── Mocks de UI (inline) ────────────────────────────────────────────────────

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
  DialogFooter: ({ children }: React.PropsWithChildren<object>) => <div data-testid="dialog-footer">{children}</div>,
  DialogHeader: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
  DialogTitle: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
}))

vi.mock('@/components/ui/tabs', () => ({
  Tabs: ({ children, defaultValue }: React.PropsWithChildren<{ defaultValue?: string }>) => (
    <div data-testid="tabs" data-default={defaultValue}>{children}</div>
  ),
  TabsList: ({ children }: React.PropsWithChildren<object>) => <div data-testid="tabs-list">{children}</div>,
  TabsTrigger: ({ children, value }: React.PropsWithChildren<{ value?: string }>) => (
    <div data-testid={`tabs-trigger-${value}`}>{children}</div>
  ),
  TabsContent: ({ children, value }: React.PropsWithChildren<{ value?: string }>) => (
    <div data-testid={`tabs-content-${value}`}>{children}</div>
  ),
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
  Input: ({ ...props }: any) => <input data-testid="input" {...props} />,
}))

vi.mock('@/components/ui/label', () => ({
  Label: ({ children }: React.PropsWithChildren<object>) => <label>{children}</label>,
}))

vi.mock('@/components/ui/table', () => ({
  Table: ({ children }: React.PropsWithChildren<object>) => <table>{children}</table>,
  TableBody: ({ children }: React.PropsWithChildren<object>) => <tbody>{children}</tbody>,
  TableCell: ({ children }: React.PropsWithChildren<object>) => <td>{children}</td>,
  TableHead: ({ children }: React.PropsWithChildren<object>) => <th>{children}</th>,
  TableHeader: ({ children }: React.PropsWithChildren<object>) => <thead>{children}</thead>,
  TableRow: ({ children }: React.PropsWithChildren<object>) => <tr>{children}</tr>,
}))

vi.mock('@/components/ui/alert', () => ({
  Alert: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
  AlertDescription: ({ children }: React.PropsWithChildren<object>) => <div>{children}</div>,
}))

vi.mock('lucide-react', () => ({
  Plus: () => null,
  RefreshCw: () => null,
  FileText: () => null,
  Users: () => null,
  DollarSign: () => null,
  Briefcase: () => null,
  CheckCircle: () => null,
  Banknote: () => null,
  XCircle: () => null,
  Eye: () => null,
  Calculator: () => null,
  Info: () => null,
  Calendar: () => null,
  ChevronDown: () => null,
  Lock: () => null,
}))

vi.mock('react-router-dom', () => ({
  useNavigate: () => vi.fn(),
}))

vi.mock('@/contexts/VigenciaContextDefinition', () => ({
  useVigenciaContext: () => ({
    vigenciaActual: { anio: 2025, empresa_id: 1 },
  }),
}))

vi.mock('@/utils/dateUtils', () => ({
  formatISODate: (d: string) => d,
}))

// ── Mocks de hooks del módulo ────────────────────────────────────────────────

const mockMutate = vi.fn()
const mockMutation = {
  mutate: mockMutate,
  isPending: false,
  isError: false,
  error: null,
}

vi.mock('../../hooks/usePrestaciones', () => ({
  useHistorialLiquidaciones: () => ({
    data: [],
    isLoading: false,
    isError: false,
    refetch: vi.fn(),
  }),
  useEliminarLiquidacion: () => mockMutation,
  useAprobarLiquidacion: () => mockMutation,
  usePagarLiquidacion: () => mockMutation,
  useAnularLiquidacion: () => mockMutation,
  useRecalcularLiquidacion: () => mockMutation,
  useDetalleLiquidacion: () => ({ data: null }),
  usePeriodosColectivos: () => ({
    data: { results: [], count: 0 },
    isLoading: false,
    refetch: vi.fn(),
  }),
  useCrearPeriodoColectivo: () => mockMutation,
  useCalcularPeriodoColectivo: () => mockMutation,
  useAprobarPeriodoColectivo: () => mockMutation,
  useCerrarPeriodoColectivo: () => mockMutation,
  TIPOS_PRESTACIONES_COLECTIVAS: new Set([
    'prima_servicios',
    'prima_navidad',
    'cesantias',
    'intereses_cesantias',
    'vacaciones',
  ]),
}))

// ── Import del componente bajo prueba ────────────────────────────────────────

import { PrestacionesPage } from '../../pages/PrestacionesPage'

// ── Helpers ──────────────────────────────────────────────────────────────────

/** Busca un <button> nativo por texto parcial */
function findButton(container: HTMLElement, text: string): HTMLButtonElement | undefined {
  return Array.from(container.querySelectorAll('button')).find(
    (b) => b.textContent?.includes(text),
  )
}

// ── Tests ────────────────────────────────────────────────────────────────────

describe('PrestacionesPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('Estructura de pestañas', () => {
    it('muestra la pestaña "Individuales"', () => {
      render(<PrestacionesPage />)
      expect(screen.getByTestId('tabs-trigger-individuales')).toBeInTheDocument()
    })

    it('muestra la pestaña "Colectivas"', () => {
      render(<PrestacionesPage />)
      expect(screen.getAllByTestId('tabs-trigger-colectivas')[0]).toBeInTheDocument()
    })

    it('renderiza el contenido de la pestaña individuales', () => {
      render(<PrestacionesPage />)
      expect(screen.getAllByTestId('tabs-content-individuales')[0]).toBeInTheDocument()
    })

    it('renderiza el contenido de la pestaña colectivas', () => {
      render(<PrestacionesPage />)
      expect(screen.getAllByTestId('tabs-content-colectivas')[0]).toBeInTheDocument()
    })
  })

  describe('Tab Individuales', () => {
    it('muestra el botón "Nueva Liquidación"', () => {
      const { container } = render(<PrestacionesPage />)
      expect(findButton(container, 'Nueva Liquidación')).toBeDefined()
    })

    it('muestra el encabezado con el título de prestaciones', () => {
      render(<PrestacionesPage />)
      expect(screen.getAllByText('Prestaciones Sociales')[0]).toBeInTheDocument()
    })

    it('muestra mensaje cuando no hay liquidaciones', () => {
      render(<PrestacionesPage />)
      expect(screen.getAllByText('No hay liquidaciones registradas')[0]).toBeInTheDocument()
    })
  })

  describe('Tab Colectivas', () => {
    it('muestra el botón "Crear Pago Colectivo"', () => {
      const { container } = render(<PrestacionesPage />)
      expect(findButton(container, 'Crear Pago Colectivo')).toBeDefined()
    })

    it('muestra mensaje cuando no hay períodos colectivos', () => {
      render(<PrestacionesPage />)
      expect(screen.getAllByText(/No hay períodos colectivos/)[0]).toBeInTheDocument()
    })

    it('muestra banner informativo sobre comprobantes por empleado', () => {
      render(<PrestacionesPage />)
      expect(screen.getAllByText('Prestaciones Sociales Colectivas')[0]).toBeInTheDocument()
      expect(screen.getAllByText(/comprobante de egresos por empleado/)[0]).toBeInTheDocument()
    })
  })

  describe('Formulario de creación colectiva', () => {
    it('al pulsar "Crear Pago Colectivo", abre el Dialog y pre-rellena fechas', () => {
      const { container } = render(<PrestacionesPage />)

      // Antes de clic: Dialog cerrado
      expect(screen.queryByTestId('dialog')).not.toBeInTheDocument()

      // Click en "Crear Pago Colectivo"
      const btnCrearPago = findButton(container, 'Crear Pago Colectivo')
      expect(btnCrearPago).toBeDefined()
      fireEvent.click(btnCrearPago!)

      // Dialog abierto
      expect(screen.getByTestId('dialog')).toBeInTheDocument()

      // Botón "Crear Período" habilitado (fechas pre-rellenadas)
      const btnCrearPeriodo = findButton(container, 'Crear Período')
      expect(btnCrearPeriodo).toBeDefined()
      expect(btnCrearPeriodo).not.toBeDisabled()
    })

    it('el selector de tipo solo contiene tipos de prestaciones colectivas', () => {
      const { container } = render(<PrestacionesPage />)
      fireEvent.click(findButton(container, 'Crear Pago Colectivo')!)

      // Buscar el select del Dialog que tiene opciones de prestaciones
      const selects = container.querySelectorAll('select')
      const selectTipo = Array.from(selects).find((s) => {
        const options = Array.from(s.querySelectorAll('option'))
        return options.some((o) =>
          ['prima_servicios', 'prima_navidad', 'cesantias'].includes(o.value),
        )
      })
      expect(selectTipo).toBeDefined()

      const opciones = Array.from(selectTipo!.querySelectorAll('option')).map((o) => o.value)
      expect(opciones).toContain('prima_servicios')
      expect(opciones).toContain('prima_navidad')
      expect(opciones).toContain('cesantias')
      expect(opciones).toContain('intereses_cesantias')
      expect(opciones).toContain('vacaciones')
      // NO tipos de nómina regular
      expect(opciones).not.toContain('mensual')
      expect(opciones).not.toContain('primera_quincena')
    })

    it('pre-rellena fecha_inicio y fecha_fin al abrir (prima_servicios por defecto)', () => {
      const { container } = render(<PrestacionesPage />)
      fireEvent.click(findButton(container, 'Crear Pago Colectivo')!)

      // Prima de servicios: inicio = 2024-07-01, fin = 2025-06-30
      const inputs = container.querySelectorAll('input')
      const inputFechaInicio = Array.from(inputs).find((i) => i.value === '2024-07-01')
      const inputFechaFin = Array.from(inputs).find((i) => i.value === '2025-06-30')

      expect(inputFechaInicio).toBeDefined()
      expect(inputFechaFin).toBeDefined()
    })

    it('el botón Crear Período está deshabilitado si se borra fecha_inicio', () => {
      const { container } = render(<PrestacionesPage />)
      fireEvent.click(findButton(container, 'Crear Pago Colectivo')!)

      // Limpiar fecha_inicio
      const inputs = container.querySelectorAll('input')
      const inputFechaInicio = Array.from(inputs).find((i) => i.value === '2024-07-01')
      expect(inputFechaInicio).toBeDefined()
      fireEvent.change(inputFechaInicio!, { target: { value: '' } })

      const btnCrear = findButton(container, 'Crear Período')
      expect(btnCrear).toBeDisabled()
    })

    it('llama a crearColectivo.mutate al confirmar el formulario con fechas válidas', () => {
      const { container } = render(<PrestacionesPage />)
      fireEvent.click(findButton(container, 'Crear Pago Colectivo')!)

      const btnCrear = findButton(container, 'Crear Período')
      expect(btnCrear).not.toBeDisabled()
      fireEvent.click(btnCrear!)

      expect(mockMutate).toHaveBeenCalledTimes(1)
      const payload = mockMutate.mock.calls[0][0]
      expect(payload).toMatchObject({
        tipo_periodo: 'prima_servicios',
        anio: 2025,
        mes: 7,
        fecha_inicio: '2024-07-01',
        fecha_fin: '2025-06-30',
      })
    })
  })

  describe('Vigencia', () => {
    it('muestra el año de la vigencia en el encabezado', () => {
      render(<PrestacionesPage />)
      expect(screen.getAllByText(/Vigencia 2025/).length).toBeGreaterThanOrEqual(1)
    })
  })
})
