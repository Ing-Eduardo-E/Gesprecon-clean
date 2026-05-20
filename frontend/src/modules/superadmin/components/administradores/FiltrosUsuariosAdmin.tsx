/**
 * Componente de filtros para administradores
 * Sistema GESPRECON - Clean Architecture
 */

import { useState, useEffect } from 'react'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from '@/components/ui/select'
import { X, Search, Filter } from 'lucide-react'
import type { UsuariosAdminFiltros, TipoEmpresa, DepartamentoColombia } from '../../types/superadmin.types'
import { DEPARTAMENTOS_COLOMBIA } from '@/modules/gestion-empresas/constants/departamentos'
import { filterComponents } from '@/lib/theme'

interface FiltrosUsuariosAdminProps {
  filtros: UsuariosAdminFiltros
  onFiltrosChange: (filtros: UsuariosAdminFiltros) => void
  onClearFiltros?: () => void
}

export function FiltrosUsuariosAdmin({
  filtros,
  onFiltrosChange,
  onClearFiltros
}: FiltrosUsuariosAdminProps) {
  // Estado local para campos de entrada
  const [searchInput, setSearchInput] = useState(filtros.search || '')
  const [empresaNombreInput, setEmpresaNombreInput] = useState(filtros.empresa_nombre || '')

  // Sincronizar con filtros externos cuando cambien
  useEffect(() => {
    setSearchInput(filtros.search || '')
    setEmpresaNombreInput(filtros.empresa_nombre || '')
  }, [filtros.search, filtros.empresa_nombre])

  /**
   * Manejar cambio en búsqueda general
   */
  const handleSearchChange = (value: string) => {
    setSearchInput(value)
    if (value === '') {
      // Si se limpia, aplicar inmediatamente
      onFiltrosChange({ ...filtros, search: undefined })
    }
  }

  /**
   * Manejar búsqueda al presionar Enter o botón
   */
  const handleSearchSubmit = () => {
    onFiltrosChange({
      ...filtros,
      search: searchInput.trim() || undefined
    })
  }

  /**
   * Manejar cambio en búsqueda por empresa
   */
  const handleEmpresaNombreChange = (value: string) => {
    setEmpresaNombreInput(value)
    if (value === '') {
      onFiltrosChange({ ...filtros, empresa_nombre: undefined })
    }
  }

  /**
   * Manejar búsqueda por empresa al presionar Enter o botón
   */
  const handleEmpresaNombreSubmit = () => {
    onFiltrosChange({
      ...filtros,
      empresa_nombre: empresaNombreInput.trim() || undefined
    })
  }

  /**
   * Manejar cambio en estado activo
   */
  const handleActivoChange = (value: string) => {
    if (value === 'todos') {
      onFiltrosChange({ ...filtros, activo: undefined })
    } else {
      onFiltrosChange({ ...filtros, activo: value === 'activo' })
    }
  }

  /**
   * Manejar cambio en departamento
   */
  const handleDepartamentoChange = (value: string) => {
    if (value === 'todos') {
      onFiltrosChange({ ...filtros, departamento: undefined })
    } else {
      onFiltrosChange({ ...filtros, departamento: value as DepartamentoColombia })
    }
  }

  /**
   * Manejar cambio en tipo de empresa
   */
  const handleTipoEmpresaChange = (value: string) => {
    if (value === 'todos') {
      onFiltrosChange({ ...filtros, tipo_empresa: undefined })
    } else {
      onFiltrosChange({ ...filtros, tipo_empresa: value as TipoEmpresa })
    }
  }

  /**
   * Verificar si hay filtros activos
   */
  const hasFiltrosActivos = () => {
    return (
      filtros.search ||
      filtros.empresa_nombre ||
      filtros.activo !== undefined ||
      filtros.departamento ||
      filtros.tipo_empresa
    )
  }

  return (
    <div className={filterComponents.container.base}>
      {/* Header */}
      <div className={filterComponents.header.container}>
        <div className="flex items-center gap-2">
          <Filter className="h-4 w-4 text-gesprecon-success-700" />
          <h3 className={filterComponents.header.title}>
            Filtros de búsqueda
          </h3>
        </div>

        {hasFiltrosActivos() && onClearFiltros && (
          <Button
            variant="ghost"
            size="sm"
            onClick={onClearFiltros}
            className={filterComponents.clearButton.base}
          >
            <X className={filterComponents.clearButton.icon} />
            Limpiar filtros
          </Button>
        )}
      </div>

      {/* Filtros */}
      <div className={`${filterComponents.grid.base} ${filterComponents.grid.cols5}`}>
        {/* Búsqueda general */}
        <div className="space-y-2">
          <Label htmlFor="search" className="text-sm font-medium text-gesprecon-neutral-700">
            Buscar por nombre o email
          </Label>
          <div className="flex gap-2">
            <Input
              id="search"
              type="text"
              placeholder="Buscar..."
              value={searchInput}
              onChange={(e) => handleSearchChange(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  handleSearchSubmit()
                }
              }}
              className={filterComponents.searchInput.input}
            />
            <Button
              variant="outline"
              size="icon"
              onClick={handleSearchSubmit}
              className="shrink-0"
            >
              <Search className="h-4 w-4" />
            </Button>
          </div>
        </div>

        {/* Búsqueda por empresa */}
        <div className="space-y-2">
          <Label htmlFor="empresa" className="text-sm font-medium text-gesprecon-neutral-700">
            Empresa
          </Label>
          <div className="flex gap-2">
            <Input
              id="empresa"
              type="text"
              placeholder="Nombre de empresa..."
              value={empresaNombreInput}
              onChange={(e) => handleEmpresaNombreChange(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  handleEmpresaNombreSubmit()
                }
              }}
              className={filterComponents.searchInput.input}
            />
            <Button
              variant="outline"
              size="icon"
              onClick={handleEmpresaNombreSubmit}
              className="shrink-0"
            >
              <Search className="h-4 w-4" />
            </Button>
          </div>
        </div>

        {/* Estado */}
        <div className="space-y-2">
          <Label htmlFor="estado" className="text-sm font-medium text-gesprecon-neutral-700">
            Estado
          </Label>
          <Select
            value={
              filtros.activo === undefined
                ? 'todos'
                : filtros.activo
                ? 'activo'
                : 'inactivo'
            }
            onValueChange={handleActivoChange}
          >
            <SelectTrigger 
              id="estado"
              className={filterComponents.select.trigger}
            >
              <SelectValue placeholder="Seleccione estado" />
            </SelectTrigger>
            <SelectContent className={filterComponents.select.content}>
              <SelectItem value="todos" className={filterComponents.select.item}>
                Todos los estados
              </SelectItem>
              <SelectItem value="activo" className={filterComponents.select.item}>
                Activos
              </SelectItem>
              <SelectItem value="inactivo" className={filterComponents.select.item}>
                Inactivos
              </SelectItem>
            </SelectContent>
          </Select>
        </div>

        {/* Departamento */}
        <div className="space-y-2">
          <Label htmlFor="departamento" className="text-sm font-medium text-gesprecon-neutral-700">
            Departamento
          </Label>
          <Select
            value={filtros.departamento || 'todos'}
            onValueChange={handleDepartamentoChange}
          >
            <SelectTrigger 
              id="departamento"
              className={filterComponents.select.trigger}
            >
              <SelectValue placeholder="Seleccione departamento" />
            </SelectTrigger>
            <SelectContent className={filterComponents.select.content}>
              <SelectItem value="todos" className={filterComponents.select.item}>
                Todos los departamentos
              </SelectItem>
              {DEPARTAMENTOS_COLOMBIA.map((dpto) => (
                <SelectItem 
                  key={dpto.value} 
                  value={dpto.value}
                  className={filterComponents.select.item}
                >
                  {dpto.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {/* Tipo de empresa */}
        <div className="space-y-2">
          <Label htmlFor="tipo" className="text-sm font-medium text-gesprecon-neutral-700">
            Tipo de empresa
          </Label>
          <Select
            value={filtros.tipo_empresa || 'todos'}
            onValueChange={handleTipoEmpresaChange}
          >
            <SelectTrigger 
              id="tipo"
              className={filterComponents.select.trigger}
            >
              <SelectValue placeholder="Seleccione tipo" />
            </SelectTrigger>
            <SelectContent className={filterComponents.select.content}>
              <SelectItem value="todos" className={filterComponents.select.item}>
                Todos los tipos
              </SelectItem>
              <SelectItem value="EICE" className={filterComponents.select.item}>
                EICE
              </SelectItem>
              <SelectItem value="PUBLICA" className={filterComponents.select.item}>
                Pública
              </SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>
    </div>
  )
}
