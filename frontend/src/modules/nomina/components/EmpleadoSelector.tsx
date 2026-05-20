/**
 * EmpleadoSelector - Componente para seleccionar empleados
 * Búsqueda por nombre, documento o código
 * Muestra información básica del empleado
 */
import React, { useState } from 'react'
import { Search, User, X } from 'lucide-react'
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command'
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { useEmpleados } from '../hooks/useEmpleados'
import type { EmpleadoListItem } from '../types/empleado.types'
import { formatISODate } from '@/utils/dateUtils'

interface EmpleadoSelectorProps {
  value?: number
  onChange: (empleado: EmpleadoListItem | null) => void
  placeholder?: string
  soloActivos?: boolean
  /** Cuando soloActivos=false, filtra empleados que trabajaron en este período */
  periodoDesde?: string
  periodoHasta?: string
  excluirIds?: number[]
  className?: string
}

export const EmpleadoSelector: React.FC<EmpleadoSelectorProps> = ({
  value,
  onChange,
  placeholder = 'Seleccionar empleado...',
  soloActivos = true,
  periodoDesde,
  periodoHasta,
  excluirIds = [],
  className,
}) => {
  const [open, setOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')

  const filtros = soloActivos
    ? { estado: 'activo', page_size: 200 }
    : periodoDesde
      ? { periodo_desde: periodoDesde, periodo_hasta: periodoHasta, page_size: 200 }
      : { page_size: 200 }

  const { data: empleados, isLoading } = useEmpleados(filtros)

  const empleadosFiltrados = React.useMemo(() => {
    if (!empleados) return []

    const filtered = empleados.filter(emp => {
      if (excluirIds.includes(emp.id)) return false

      const search = searchTerm.toLowerCase()
      const nombreCompleto = (emp.nombre_completo || '').toLowerCase()
      const documento = (emp.numero_identificacion || '').toLowerCase()
      const codigo = (emp.codigo || '').toLowerCase()

      return nombreCompleto.includes(search) ||
             documento.includes(search) ||
             codigo.includes(search)
    })

    return filtered
  }, [empleados, searchTerm, excluirIds])

  const empleadoSeleccionado = empleados?.find(emp => emp.id === value)

  const handleSelect = (empleado: EmpleadoListItem) => {
    onChange(empleado)
    setOpen(false)
    setSearchTerm('')
  }

  const handleClear = (e: React.MouseEvent) => {
    e.stopPropagation()
    onChange(null)
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          role="combobox"
          aria-expanded={open}
          aria-controls="empleado-selector-list"
          className={cn("w-full justify-between", className)}
        >
          {empleadoSeleccionado ? (
            <div className="flex items-center gap-2 flex-1 text-left">
              <User className="h-4 w-4 text-muted-foreground" />
              <div className="flex flex-col">
                <span className="font-medium">
                  {empleadoSeleccionado.nombre_completo}
                </span>
                <span className="text-xs text-muted-foreground">
                  {empleadoSeleccionado.tipo_identificacion} {empleadoSeleccionado.numero_identificacion} - {empleadoSeleccionado.cargo}
                </span>
              </div>
              <Badge variant="outline" className="ml-auto">
                {empleadoSeleccionado.codigo}
              </Badge>
              <X
                className="h-4 w-4 ml-2 opacity-50 hover:opacity-100"
                onClick={handleClear}
              />
            </div>
          ) : (
            <>
              <Search className="mr-2 h-4 w-4 shrink-0 opacity-50" />
              {placeholder}
            </>
          )}
        </Button>
      </PopoverTrigger>
      <PopoverContent id="empleado-selector-list" className="w-[500px] p-0">
        <Command shouldFilter={false}>
          <CommandInput
            placeholder="Buscar por nombre, documento o código..."
            value={searchTerm}
            onValueChange={setSearchTerm}
          />
          <CommandList>
            {isLoading ? (
              <CommandEmpty>Cargando empleados...</CommandEmpty>
            ) : empleadosFiltrados.length === 0 ? (
              <CommandEmpty>No se encontraron empleados</CommandEmpty>
            ) : (
              <CommandGroup>
                {empleadosFiltrados.map((empleado) => (
                  <CommandItem
                    key={empleado.id}
                    value={empleado.id.toString()}
                    onSelect={() => handleSelect(empleado)}
                    className="flex items-center gap-3 py-3 px-3 rounded-md"
                  >
                    <div className="flex items-center justify-center h-8 w-8 rounded-full bg-primary/10 text-primary shrink-0">
                      <User className="h-4 w-4" />
                    </div>
                    <div className="flex flex-col flex-1 min-w-0">
                      <span className="font-semibold text-foreground truncate">
                        {empleado.nombre_completo}
                      </span>
                      <span className="text-xs text-muted-foreground truncate">
                        {empleado.tipo_identificacion} {empleado.numero_identificacion} · {empleado.cargo} · <span className="font-mono">{empleado.codigo}</span>
                      </span>
                    </div>
                    <div className="flex flex-col items-end gap-0.5 shrink-0">
                      <span
                        className={cn(
                          "inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset",
                          empleado.estado === 'activo'
                            ? "bg-emerald-50 text-emerald-700 ring-emerald-600/20 dark:bg-emerald-900/20 dark:text-emerald-400 dark:ring-emerald-500/30"
                            : empleado.estado === 'retirado'
                              ? "bg-orange-50 text-orange-700 ring-orange-600/20 dark:bg-orange-900/20 dark:text-orange-400 dark:ring-orange-500/30"
                              : "bg-muted text-muted-foreground ring-border"
                        )}
                      >
                        {empleado.estado}
                      </span>
                      {empleado.fecha_retiro && (
                        <span className="text-[10px] text-muted-foreground">
                          ret. {formatISODate(empleado.fecha_retiro, { day: '2-digit', month: 'short', year: 'numeric' })}
                        </span>
                      )}
                    </div>
                  </CommandItem>
                ))}
              </CommandGroup>
            )}
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  )
}
