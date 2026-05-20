/**
 * Componente selector de rubro presupuestal con búsqueda en tiempo real
 * ✅ MEJORADO: Soporta rubros de GASTO e INGRESO
 * Se conecta directamente con la tabla de rubros presupuestales
 */

import React, { useState } from 'react'
import { Check, ChevronsUpDown, Search, AlertCircle, TrendingUp } from 'lucide-react'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'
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
import { Badge } from '@/components/ui/badge'
import { useBuscarRubros, useRubroPresupuestalById, useRubrosIniciales } from '../hooks/useRubrosPresupuestales'
import type { RubroPresupuestal } from '../types/cdp.types'
import { RubrosPresupuestalesService } from '../services/rubrosPresupuestalesService'

interface RubroPresupuestalSelectorProps {
  value?: number
  onValueChange: (rubroId: number | undefined) => void
  placeholder?: string
  error?: string
  disabled?: boolean
  mostrarSaldo?: boolean
  className?: string
  tipoPresupuesto?: 'INGRESO' | 'GASTO' // ✅ NUEVO: Filtro por tipo
}

const RubroPresupuestalSelector: React.FC<RubroPresupuestalSelectorProps> = ({
  value,
  onValueChange,
  placeholder = "Seleccionar rubro presupuestal...",
  error,
  disabled = false,
  mostrarSaldo = true,
  className = "",
  tipoPresupuesto = 'GASTO' // ✅ NUEVO: Default GASTO para compatibilidad
}) => {
  const [open, setOpen] = useState(false)
  
  const { query, setQuery, rubros, loading, error: searchError } = useBuscarRubros(tipoPresupuesto) // ✅ NUEVO: Pasar tipo
  const { data: rubroSeleccionado } = useRubroPresupuestalById(value)
  const { data: rubrosIniciales, isLoading: loadingIniciales } = useRubrosIniciales(tipoPresupuesto) // ✅ NUEVO: Pasar tipo

  // Determinar qué rubros mostrar: si hay búsqueda, mostrar resultados; si no, mostrar iniciales
  const rubrosParaMostrar = query.length >= 2 ? rubros : (rubrosIniciales || [])
  const isLoadingRubros = query.length >= 2 ? loading : loadingIniciales

  // Obtener el texto del rubro seleccionado
  const getSelectedText = () => {
    if (!rubroSeleccionado) return placeholder
    
    return RubrosPresupuestalesService.formatearTextoRubro(
      rubroSeleccionado, 
      mostrarSaldo
    )
  }

  // Manejar selección de rubro
  const handleSelect = (rubro: RubroPresupuestal) => {
    onValueChange(rubro.id)
    setOpen(false)
    setQuery("") // Limpiar búsqueda
  }

  // Manejar apertura del popover
  const handleOpenChange = (isOpen: boolean) => {
    setOpen(isOpen)
    if (isOpen) {
      setQuery("") // Limpiar búsqueda al abrir
    }
  }

  return (
    <div className={cn("space-y-2", className)}>
      <Popover open={open} onOpenChange={handleOpenChange}>
        <PopoverTrigger asChild>
      <Button
            variant="outline"
            role="combobox"
            aria-expanded={open}
            aria-controls="rubro-selector-list"
            className={cn(
        "w-full justify-between h-8 text-sm",
              !value && "text-muted-foreground",
              error && "border-red-500 focus:border-red-500"
            )}
            disabled={disabled}
          >
            <div className="flex items-center gap-2 truncate">
              <TrendingUp className="h-4 w-4 flex-shrink-0" />
              <span className="truncate">{getSelectedText()}</span>
            </div>
            <ChevronsUpDown className="ml-2 h-4 w-4 shrink-0 opacity-50" />
          </Button>
        </PopoverTrigger>
        <PopoverContent id="rubro-selector-list" className="w-[420px] p-0 text-sm bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700" align="start">
          <Command className="bg-transparent">
            <div className="flex items-center border-b border-pres-border px-3 bg-pres-bg-inset">
              <Search className="mr-2 h-4 w-4 shrink-0 opacity-50 dark:text-slate-400" />
              <CommandInput
                placeholder="Buscar por código o nombre..."
                value={query}
                onValueChange={setQuery}
                className="flex-1 h-8 bg-transparent dark:text-slate-100 dark:placeholder:text-slate-500"
              />
            </div>
            <CommandList className="bg-white dark:bg-slate-800">
              <CommandEmpty className="py-4">
                {isLoadingRubros ? (
                  <div className="py-5 text-center">
                    <div className="inline-flex items-center gap-2 dark:text-slate-300">
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-primary" />
                      {query.length >= 2 ? 'Buscando rubros...' : 'Cargando cuentas...'}
                    </div>
                  </div>
                ) : searchError ? (
                  <div className="py-5 text-center">
                    <div className="inline-flex items-center gap-2 text-red-600 dark:text-red-400">
                      <AlertCircle className="h-4 w-4" />
                      Error al cargar rubros
                    </div>
                  </div>
                ) : query.length < 2 ? (
                  <div className="py-5 text-center text-muted-foreground">
                    {rubrosIniciales && rubrosIniciales.length === 0 
                      ? `No hay cuentas de ${tipoPresupuesto} tipo C disponibles`
                      : `Se muestran cuentas de ${tipoPresupuesto} tipo C - Escriba para buscar`}
                  </div>
                ) : (
                  <div className="py-5 text-center text-muted-foreground">
                    No se encontraron rubros de {tipoPresupuesto}
                  </div>
                )}
              </CommandEmpty>
              <CommandGroup className="p-1">
                {rubrosParaMostrar.map((rubro) => (
                  <CommandItem
                    key={rubro.id}
                    value={`${rubro.codigo_completo} ${rubro.nombre_cuenta}`}
                    onSelect={() => handleSelect(rubro)}
                    className="cursor-pointer py-2 px-2 rounded-md bg-white dark:bg-slate-800 hover:bg-slate-100 dark:hover:bg-slate-700 data-[selected=true]:bg-slate-100 dark:data-[selected=true]:bg-slate-700 aria-selected:bg-slate-100 dark:aria-selected:bg-slate-700"
                  >
                    <div className="flex items-center justify-between w-full">
                      <div className="flex items-center gap-2">
                        <Check
                          className={cn(
                            "h-4 w-4 text-primary dark:text-blue-400",
                            value === rubro.id ? "opacity-100" : "opacity-0"
                          )}
                        />
                        <div className="flex flex-col gap-1">
                          <div className="font-medium text-sm leading-tight text-slate-900 dark:text-slate-100">
                            {rubro.codigo_completo}
                          </div>
                          <div className="text-xs text-slate-500 dark:text-slate-400 leading-tight">
                            {rubro.nombre_cuenta}
                          </div>
                        </div>
                      </div>
                      {mostrarSaldo && (
                        <div className="flex flex-col items-end gap-1 leading-tight">
                          <Badge 
                            variant={
                              rubro.disponible > 0 ? "default" : 
                              rubro.disponible === 0 ? "secondary" : 
                              "destructive"
                            }
                            className={cn(
                              "text-xs",
                              rubro.disponible === 0 && "opacity-60",
                              rubro.disponible > 0 && "bg-green-600 dark:bg-green-700 text-white"
                            )}
                          >
                            {RubrosPresupuestalesService.formatearValor(rubro.disponible)}
                          </Badge>
                          <div className="text-xs text-slate-500 dark:text-slate-400 leading-tight">
                            Disponible
                          </div>
                        </div>
                      )}
                    </div>
                  </CommandItem>
                ))}
              </CommandGroup>
            </CommandList>
          </Command>
        </PopoverContent>
      </Popover>

      {/* Información del rubro seleccionado */}
      {rubroSeleccionado && mostrarSaldo && (
        <div className="p-3 bg-muted/50 dark:bg-slate-800 rounded-lg border dark:border-slate-700">
          <div className="grid grid-cols-2 gap-4 text-xs">
            <div>
              <span className="font-medium dark:text-slate-200">Presupuesto Actual:</span>
              <div className="text-muted-foreground">
                {RubrosPresupuestalesService.formatearValor(rubroSeleccionado.presupuesto_actual)}
              </div>
            </div>
            <div>
              <span className="font-medium dark:text-slate-200">Ejecutado:</span>
              <div className="text-muted-foreground">
                {RubrosPresupuestalesService.formatearValor(rubroSeleccionado.ejecutado)}
              </div>
            </div>
            <div>
              <span className="font-medium dark:text-slate-200">Disponible:</span>
              <div className={cn(
                "font-medium",
                rubroSeleccionado.disponible > 0 ? "text-green-600 dark:text-green-400" : "text-red-600 dark:text-red-400"
              )}>
                {RubrosPresupuestalesService.formatearValor(rubroSeleccionado.disponible)}
              </div>
            </div>
            <div>
              <span className="font-medium dark:text-slate-200">% Ejecutado:</span>
              <div className="text-muted-foreground">
                {rubroSeleccionado.presupuesto_actual > 0 
                  ? ((rubroSeleccionado.ejecutado / rubroSeleccionado.presupuesto_actual) * 100).toFixed(1)
                  : '0.0'}%
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <p className="text-sm text-destructive">{error}</p>
      )}
    </div>
  )
}

export default RubroPresupuestalSelector
