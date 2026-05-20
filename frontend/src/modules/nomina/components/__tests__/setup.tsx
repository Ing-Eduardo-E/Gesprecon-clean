/**
 * Configuración para las pruebas unitarias del módulo de nómina
 */

import React from 'react'
import { vi } from 'vitest'

// Mock de lucide-react
vi.mock('lucide-react', () => ({
  Calculator: vi.fn(() => <div data-testid="calculator-icon" />),
  DollarSign: vi.fn(() => <div data-testid="dollar-sign-icon" />),
  AlertTriangle: vi.fn(() => <div data-testid="alert-triangle-icon" />),
  CheckCircle: vi.fn(() => <div data-testid="check-circle-icon" />),
  TrendingUp: vi.fn(() => <div data-testid="trending-up-icon" />),
  TrendingDown: vi.fn(() => <div data-testid="trending-down-icon" />),
  FileText: vi.fn(() => <div data-testid="file-text-icon" />),
  Users: vi.fn(() => <div data-testid="users-icon" />),
  Calendar: vi.fn(() => <div data-testid="calendar-icon" />),
  Download: vi.fn(() => <div data-testid="download-icon" />),
  Eye: vi.fn(() => <div data-testid="eye-icon" />),
  Edit: vi.fn(() => <div data-testid="edit-icon" />),
  Plus: vi.fn(() => <div data-testid="plus-icon" />),
  Trash2: vi.fn(() => <div data-testid="trash-2-icon" />),
  Briefcase: vi.fn(() => <div data-testid="briefcase-icon" />),
  GraduationCap: vi.fn(() => <div data-testid="graduation-cap-icon" />),
  Phone: vi.fn(() => <div data-testid="phone-icon" />),
  Mail: vi.fn(() => <div data-testid="mail-icon" />),
  MapPin: vi.fn(() => <div data-testid="map-pin-icon" />),
  ChevronDown: vi.fn(() => <div data-testid="chevron-down-icon" />),
  Info: vi.fn(() => <div data-testid="info-icon" />),
  RefreshCw: vi.fn(() => <div data-testid="refresh-cw-icon" />),
  Banknote: vi.fn(() => <div data-testid="banknote-icon" />),
  XCircle: vi.fn(() => <div data-testid="x-circle-icon" />),
}))

// Mock de componentes UI
vi.mock('@/components/ui/button', () => ({
  Button: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <button data-testid="button" {...props}>
      {children}
    </button>
  )
}))

vi.mock('@/components/ui/input', () => ({
  Input: ({ ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <input data-testid="input" {...props} />
  )
}))

vi.mock('@/components/ui/label', () => ({
  Label: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <label data-testid="label" {...props}>
      {children}
    </label>
  )
}))

vi.mock('@/components/ui/select', () => ({
  Select: ({ children, value, onValueChange, ...props }: React.PropsWithChildren<{ value?: string; onValueChange?: (v: string) => void } & React.HTMLAttributes<HTMLElement>>) => (
    <select data-testid="select" aria-label="select" title="select" value={value} onChange={(e) => onValueChange?.(e.target.value)} {...props}>
      {children}
    </select>
  ),
  SelectContent: ({ children }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <>{children}</>
  ),
  SelectItem: ({ children, value, ...props }: React.PropsWithChildren<{ value?: string } & React.HTMLAttributes<HTMLElement>>) => (
    <option value={value} {...props}>
      {children}
    </option>
  ),
  SelectTrigger: ({ children }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <>{children}</>
  ),
  SelectValue: () => null,
}))

vi.mock('@/components/ui/card', () => ({
  Card: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="card" {...props}>
      {children}
    </div>
  ),
  CardContent: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="card-content" {...props}>
      {children}
    </div>
  ),
  CardDescription: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="card-description" {...props}>
      {children}
    </div>
  ),
  CardHeader: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="card-header" {...props}>
      {children}
    </div>
  ),
  CardTitle: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="card-title" {...props}>
      {children}
    </div>
  )
}))

vi.mock('@/components/ui/badge', () => ({
  Badge: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <span data-testid="badge" {...props}>
      {children}
    </span>
  )
}))

vi.mock('@/components/ui/alert', () => ({
  Alert: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="alert" {...props}>
      {children}
    </div>
  ),
  AlertDescription: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="alert-description" {...props}>
      {children}
    </div>
  )
}))

vi.mock('@/components/ui/dialog', () => ({
  Dialog: ({ children, open, ...props }: React.PropsWithChildren<{ open?: boolean } & React.HTMLAttributes<HTMLElement>>) => (
    open ? <div data-testid="dialog" {...props}>{children}</div> : null
  ),
  DialogContent: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="dialog-content" {...props}>
      {children}
    </div>
  ),
  DialogDescription: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="dialog-description" {...props}>
      {children}
    </div>
  ),
  DialogFooter: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="dialog-footer" {...props}>
      {children}
    </div>
  ),
  DialogHeader: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="dialog-header" {...props}>
      {children}
    </div>
  ),
  DialogTitle: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="dialog-title" {...props}>
      {children}
    </div>
  )
}))

vi.mock('@/components/ui/table', () => ({
  Table: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <table data-testid="table" {...props}>
      {children}
    </table>
  ),
  TableBody: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <tbody data-testid="table-body" {...props}>
      {children}
    </tbody>
  ),
  TableCell: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <td data-testid="table-cell" {...props}>
      {children}
    </td>
  ),
  TableHead: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <th data-testid="table-head" {...props}>
      {children}
    </th>
  ),
  TableHeader: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <thead data-testid="table-header" {...props}>
      {children}
    </thead>
  ),
  TableRow: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <tr data-testid="table-row" {...props}>
      {children}
    </tr>
  )
}))

vi.mock('@/components/ui/tabs', () => ({
  Tabs: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="tabs" {...props}>
      {children}
    </div>
  ),
  TabsContent: ({ children, value, ...props }: React.PropsWithChildren<{ value?: string } & React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid={`tabs-content-${value}`} {...props}>
      {children}
    </div>
  ),
  TabsList: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="tabs-list" {...props}>
      {children}
    </div>
  ),
  TabsTrigger: ({ children, value, ...props }: React.PropsWithChildren<{ value?: string } & React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid={`tabs-trigger-${value}`} {...props}>
      {children}
    </div>
  )
}))

vi.mock('@/components/ui/collapsible', () => ({
  Collapsible: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="collapsible" {...props}>
      {children}
    </div>
  ),
  CollapsibleContent: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="collapsible-content" {...props}>
      {children}
    </div>
  ),
  CollapsibleTrigger: ({ children, ...props }: React.PropsWithChildren<React.HTMLAttributes<HTMLElement>>) => (
    <div data-testid="collapsible-trigger" {...props}>
      {children}
    </div>
  ),
}))

// Configuración global para pruebas
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation(query => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
})

// Mock de ResizeObserver
global.ResizeObserver = vi.fn().mockImplementation(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
}))

// Mock de IntersectionObserver
global.IntersectionObserver = vi.fn().mockImplementation(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
}))