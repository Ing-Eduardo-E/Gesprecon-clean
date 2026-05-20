/**
 * FiltrosEmpresas.tsx
 * Sistema GESPRECON - SuperAdmin
 *
 * Componente de filtros para listado de empresas
 *
 * Responsabilidades:
 * - Filtrar por tipo, departamento, estado
 * - Búsqueda por texto
 * - Limpiar filtros
 */

import { Search, X } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select'
import { filterComponents } from '@/lib/theme'
import { TipoEmpresa, DepartamentoColombia, DEPARTAMENTO_LABELS } from '@/modules/gestion-empresas/types/empresa.types'
import type { EmpresasFiltros } from '../types/superadmin.types'

// ============================================================================
// TYPES
// ============================================================================

interface FiltrosEmpresasProps {
  /**
   * Filtros actuales
   */
  filtros: EmpresasFiltros

  /**
   * Callback al cambiar filtros
   */
  onChange: (filtros: EmpresasFiltros) => void

  /**
   * Callback al limpiar filtros
   */
  onClear: () => void
}

// ============================================================================
// CONSTANTES
// ============================================================================

const TIPO_OPTIONS = [
  { value: TipoEmpresa.PUBLICA, label: 'Empresa Pública Descentralizada' },
  { value: TipoEmpresa.EICE, label: 'EICE (Empresa Industrial y Comercial del Estado)' }
]

const DEPARTAMENTO_OPTIONS = Object.entries(DEPARTAMENTO_LABELS).map(([value, label]) => ({
  value,
  label
}))

const ESTADO_OPTIONS = [
  { value: 'true', label: 'Activa' },
  { value: 'false', label: 'Inactiva' }
]

// ============================================================================
// COMPONENTE
// ============================================================================

export function FiltrosEmpresas({ filtros, onChange, onClear }: FiltrosEmpresasProps) {
  // ---------------------------------------------------------------------------
  // Handlers
  // ---------------------------------------------------------------------------

  const handleTipoChange = (value: string) => {
    onChange({
      ...filtros,
      tipo: value === 'all' ? undefined : (value as TipoEmpresa)
    })
  }

  const handleDepartamentoChange = (value: string) => {
    onChange({
      ...filtros,
      departamento: value === 'all' ? undefined : (value as DepartamentoColombia)
    })
  }

  const handleEstadoChange = (value: string) => {
    onChange({
      ...filtros,
      activa: value === 'all' ? undefined : value === 'true'
    })
  }

  const handleSearchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    onChange({
      ...filtros,
      search: e.target.value || undefined
    })
  }

  const hasActiveFilters =
    filtros.tipo || filtros.departamento || filtros.activa !== undefined || filtros.search

  // ---------------------------------------------------------------------------
  // Render
  // ---------------------------------------------------------------------------

  return (
    <div className={filterComponents.container.base}>
      <div className={filterComponents.header.container}>
        <h3 className={filterComponents.header.title}>Filtros</h3>
        {hasActiveFilters && (
          <Button 
            variant="ghost" 
            size="sm" 
            onClick={onClear} 
            className={filterComponents.clearButton.base}
          >
            <X className={filterComponents.clearButton.icon} />
            Limpiar
          </Button>
        )}
      </div>

      <div className={`${filterComponents.grid.base} ${filterComponents.grid.cols4}`}>
        {/* Búsqueda */}
        <div className={filterComponents.searchInput.container}>
          <Search className={filterComponents.searchInput.icon} />
          <Input
            placeholder="Buscar empresa, NIT..."
            value={filtros.search || ''}
            onChange={handleSearchChange}
            className={filterComponents.searchInput.input}
          />
        </div>

        {/* Filtro por Tipo */}
        <Select
          value={filtros.tipo || 'all'}
          onValueChange={handleTipoChange}
        >
          <SelectTrigger className={filterComponents.select.trigger}>
            <SelectValue placeholder="Tipo de empresa" />
          </SelectTrigger>
          <SelectContent className={filterComponents.select.content}>
            <SelectItem value="all">Todos los tipos</SelectItem>
            {TIPO_OPTIONS.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {/* Filtro por Departamento */}
        <Select
          value={filtros.departamento || 'all'}
          onValueChange={handleDepartamentoChange}
        >
          <SelectTrigger className={filterComponents.select.trigger}>
            <SelectValue placeholder="Departamento" />
          </SelectTrigger>
          <SelectContent className={filterComponents.select.content}>
            <SelectItem value="all">Todos los departamentos</SelectItem>
            {DEPARTAMENTO_OPTIONS.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {/* Filtro por Estado */}
        <Select
          value={
            filtros.activa === undefined ? 'all' : filtros.activa ? 'true' : 'false'
          }
          onValueChange={handleEstadoChange}
        >
          <SelectTrigger className={filterComponents.select.trigger}>
            <SelectValue placeholder="Estado" />
          </SelectTrigger>
          <SelectContent className={filterComponents.select.content}>
            <SelectItem value="all">Todos los estados</SelectItem>
            {ESTADO_OPTIONS.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
    </div>
  )
}
