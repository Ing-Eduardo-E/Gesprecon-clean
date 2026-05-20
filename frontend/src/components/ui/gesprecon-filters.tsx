/**
 * gesprecon-filters.tsx
 * Sistema GESPRECON - Componentes de Filtros Estilizados
 *
 * Componentes de filtros con estilos predefinidos del sistema GESPRECON.
 * Estos componentes aplican automáticamente los colores y estilos corporativos.
 *
 * USO:
 * ```tsx
 * import {
 *   GespreconFilterContainer,
 *   GespreconFilterHeader,
 *   GespreconFilterGrid,
 *   GespreconSearchInput,
 *   GespreconFilterSelect
 * } from '@/components/ui/gesprecon-filters'
 *
 * <GespreconFilterContainer>
 *   <GespreconFilterHeader title="Filtros" onClear={handleClear} />
 *   <GespreconFilterGrid cols={4}>
 *     <GespreconSearchInput placeholder="Buscar..." />
 *     <GespreconFilterSelect options={tipos} />
 *   </GespreconFilterGrid>
 * </GespreconFilterContainer>
 * ```
 *
 * COLORES DEL SISTEMA:
 * - Header Title: #15803d (gesprecon-success-700) - Verde corporativo
 * - Clear Button: #dc2626 (red-600) - Rojo
 * - Input Focus: #15803d (gesprecon-success-700) - Verde
 * - Select Focus: #15803d (gesprecon-success-700) - Verde
 */

import * as React from "react"
import { Search, X } from "lucide-react"
import { cn, filterComponents } from "@/lib/theme"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from "@/components/ui/select"

// ============================================================================
// GESPRECON FILTER CONTAINER - Contenedor principal con estilos corporativos
// ============================================================================

interface GespreconFilterContainerProps extends React.HTMLAttributes<HTMLDivElement> {
  /**
   * Variante del contenedor
   * @default "base"
   */
  variant?: "base" | "transparent" | "compact"
}

export const GespreconFilterContainer = React.forwardRef<
  HTMLDivElement,
  GespreconFilterContainerProps
>(({ className, variant = "base", children, style, ...props }, ref) => {
  const variantClass = filterComponents.container[variant]
  
  return (
    <div
      ref={ref}
      className={cn(variantClass, className)}
      style={style}
      {...props}
    >
      {children}
    </div>
  )
})
GespreconFilterContainer.displayName = "GespreconFilterContainer"

// ============================================================================
// GESPRECON FILTER HEADER - Header con título y botón limpiar
// ============================================================================

interface GespreconFilterHeaderProps {
  /**
   * Título del panel de filtros
   */
  title: string
  
  /**
   * Mostrar botón de limpiar
   */
  showClearButton?: boolean
  
  /**
   * Callback al hacer clic en limpiar
   */
  onClear?: () => void
  
  /**
   * Variante del título
   * @default "title"
   */
  titleVariant?: "title" | "titleNeutral"
  
  /**
   * Clase adicional para el contenedor
   */
  className?: string
}

export const GespreconFilterHeader: React.FC<GespreconFilterHeaderProps> = ({
  title,
  showClearButton = true,
  onClear,
  titleVariant = "title",
  className
}) => {
  return (
    <div className={cn(filterComponents.header.container, className)}>
      <h3 className={filterComponents.header[titleVariant]}>
        {title}
      </h3>
      {showClearButton && onClear && (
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
  )
}
GespreconFilterHeader.displayName = "GespreconFilterHeader"

// ============================================================================
// GESPRECON FILTER GRID - Grid responsivo para filtros
// ============================================================================

interface GespreconFilterGridProps extends React.HTMLAttributes<HTMLDivElement> {
  /**
   * Número de columnas en pantallas grandes
   * @default 4
   */
  cols?: 1 | 2 | 3 | 4 | 5
}

export const GespreconFilterGrid = React.forwardRef<
  HTMLDivElement,
  GespreconFilterGridProps
>(({ className, cols = 4, children, ...props }, ref) => {
  const colsClass = filterComponents.grid[`cols${cols}` as keyof typeof filterComponents.grid]
  
  return (
    <div
      ref={ref}
      className={cn(filterComponents.grid.base, colsClass, className)}
      {...props}
    >
      {children}
    </div>
  )
})
GespreconFilterGrid.displayName = "GespreconFilterGrid"

// ============================================================================
// GESPRECON SEARCH INPUT - Input de búsqueda con icono
// ============================================================================

interface GespreconSearchInputProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'type'> {
  /**
   * Icono personalizado (por defecto Search)
   */
  icon?: React.ReactNode
}

export const GespreconSearchInput = React.forwardRef<
  HTMLInputElement,
  GespreconSearchInputProps
>(({ className, icon, ...props }, ref) => {
  return (
    <div className={filterComponents.searchInput.container}>
      {icon || <Search className={filterComponents.searchInput.icon} />}
      <Input
        ref={ref}
        type="text"
        className={cn(filterComponents.searchInput.input, className)}
        {...props}
      />
    </div>
  )
})
GespreconSearchInput.displayName = "GespreconSearchInput"

// ============================================================================
// GESPRECON FILTER SELECT - Select estilizado para filtros
// ============================================================================

interface GespreconFilterSelectOption {
  value: string
  label: string
}

interface GespreconFilterSelectProps {
  /**
   * Valor actual
   */
  value?: string
  
  /**
   * Placeholder
   */
  placeholder?: string
  
  /**
   * Opciones del select
   */
  options: GespreconFilterSelectOption[]
  
  /**
   * Callback al cambiar valor
   */
  onValueChange?: (value: string) => void
  
  /**
   * Mostrar opción "Todos"
   */
  showAllOption?: boolean
  
  /**
   * Etiqueta de la opción "Todos"
   * @default "Todos"
   */
  allOptionLabel?: string
  
  /**
   * Valor de la opción "Todos"
   * @default "all"
   */
  allOptionValue?: string
  
  /**
   * Clase adicional para el trigger
   */
  className?: string
  
  /**
   * Disabled
   */
  disabled?: boolean
}

export const GespreconFilterSelect: React.FC<GespreconFilterSelectProps> = ({
  value,
  placeholder,
  options,
  onValueChange,
  showAllOption = true,
  allOptionLabel = "Todos",
  allOptionValue = "all",
  className,
  disabled
}) => {
  return (
    <Select value={value} onValueChange={onValueChange} disabled={disabled}>
      <SelectTrigger className={cn(filterComponents.select.trigger, className)}>
        <SelectValue placeholder={placeholder} />
      </SelectTrigger>
      <SelectContent className={filterComponents.select.content}>
        {showAllOption && (
          <SelectItem value={allOptionValue}>{allOptionLabel}</SelectItem>
        )}
        {options.map((option) => (
          <SelectItem key={option.value} value={option.value}>
            {option.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}
GespreconFilterSelect.displayName = "GespreconFilterSelect"

// ============================================================================
// GESPRECON ACTIVE FILTERS - Badges de filtros activos
// ============================================================================

interface ActiveFilter {
  id: string
  label: string
  value: string
}

interface GespreconActiveFiltersProps {
  /**
   * Filtros activos
   */
  filters: ActiveFilter[]
  
  /**
   * Callback al remover un filtro
   */
  onRemove?: (id: string) => void
  
  /**
   * Clase adicional
   */
  className?: string
}

export const GespreconActiveFilters: React.FC<GespreconActiveFiltersProps> = ({
  filters,
  onRemove,
  className
}) => {
  if (filters.length === 0) return null
  
  return (
    <div className={cn(filterComponents.activeFilters.container, className)}>
      {filters.map((filter) => (
        <span key={filter.id} className={filterComponents.activeFilters.badge}>
          <span className="font-medium">{filter.label}:</span> {filter.value}
          {onRemove && (
            <X
              className={filterComponents.activeFilters.removeIcon}
              onClick={() => onRemove(filter.id)}
            />
          )}
        </span>
      ))}
    </div>
  )
}
GespreconActiveFilters.displayName = "GespreconActiveFilters"

// ============================================================================
// GESPRECON FILTER COUNTER - Contador de filtros aplicados
// ============================================================================

interface GespreconFilterCounterProps {
  /**
   * Cantidad de filtros aplicados
   */
  count: number
  
  /**
   * Texto descriptivo
   * @default "filtros aplicados"
   */
  label?: string
  
  /**
   * Clase adicional
   */
  className?: string
}

export const GespreconFilterCounter: React.FC<GespreconFilterCounterProps> = ({
  count,
  label = "filtros aplicados",
  className
}) => {
  if (count === 0) return null
  
  return (
    <div className={cn("inline-flex items-center", className)}>
      <span className={filterComponents.counter.badge}>{count}</span>
      <span className={filterComponents.counter.label}>{label}</span>
    </div>
  )
}
GespreconFilterCounter.displayName = "GespreconFilterCounter"

// ============================================================================
// EXPORTS
// ============================================================================

export {
  type GespreconFilterContainerProps,
  type GespreconFilterHeaderProps,
  type GespreconFilterGridProps,
  type GespreconSearchInputProps,
  type GespreconFilterSelectProps,
  type GespreconFilterSelectOption,
  type GespreconActiveFiltersProps,
  type ActiveFilter,
  type GespreconFilterCounterProps
}
