/**
 * Selector de Beneficiarios - Componente Reutilizable
 *
 * Puede ser usado por cualquier módulo que necesite seleccionar beneficiarios:
 * - Presupuestal: Responsables de CDPs, RPs
 * - Contable: Terceros en movimientos
 * - Contratación: Proveedores, contratistas
 *
 * Ejemplo de uso:
 * ```tsx
 * import { SelectorBeneficiario } from '@/modules/beneficiarios'
 *
 * <SelectorBeneficiario
 *   value={formData.responsable}
 *   onChange={(beneficiario) => setFormData({...formData, responsable: beneficiario})}
 *   label="Responsable del CDP"
 *   soloResponsables={true}
 *   required={true}
 * />
 * ```
 */

import React, { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover'
import { User, Search, X, Users } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import type { Beneficiario, TipoBeneficiario } from '../types/beneficiarios.types'
import { TipoBeneficiarioLabels } from '../types/beneficiarios.types'
import { useListarBeneficiarios, useListarResponsables } from '../hooks/useBeneficiarios'

export interface SelectorBeneficiarioProps {
  /** Beneficiario seleccionado actualmente */
  value?: Beneficiario | null

  /** Callback cuando cambia la selección */
  onChange: (beneficiario: Beneficiario | null) => void

  /** Etiqueta del campo */
  label: string

  /** Placeholder cuando no hay selección */
  placeholder?: string

  /** Descripción adicional */
  description?: string

  /** Si el campo es obligatorio */
  required?: boolean

  /** Clases CSS adicionales */
  className?: string

  /** Solo mostrar beneficiarios que pueden ser responsables (EMPLEADO activos) */
  soloResponsables?: boolean

  /** Filtrar por tipos de beneficiario específicos */
  tiposBeneficiario?: TipoBeneficiario[]

  /** Deshabilitar el selector */
  disabled?: boolean
}

export const SelectorBeneficiario: React.FC<SelectorBeneficiarioProps> = ({
  value,
  onChange,
  label,
  placeholder = 'Seleccionar beneficiario...',
  description,
  required = false,
  className = '',
  soloResponsables = false,
  tiposBeneficiario,
  disabled = false,
}) => {
  const [open, setOpen] = useState(false)
  const [busqueda, setBusqueda] = useState('')

  // Usar el hook apropiado según los filtros
  const { data: beneficiarios, isLoading } = soloResponsables
    ? useListarResponsables()
    : useListarBeneficiarios({
        search: busqueda.length >= 2 ? busqueda : undefined,
        tipo_beneficiario: tiposBeneficiario?.[0], // Solo toma el primero si hay
      })

  // Filtrar localmente los resultados
  const beneficiariosFiltrados = React.useMemo(() => {
    if (!beneficiarios) return []

    let filtered = beneficiarios

    // Filtrar por tipos si se especificaron
    if (tiposBeneficiario && tiposBeneficiario.length > 0) {
      filtered = filtered.filter(b =>
        tiposBeneficiario.includes(b.tipo_beneficiario)
      )
    }

    // Filtrar por búsqueda local
    if (busqueda.length >= 2) {
      const searchLower = busqueda.toLowerCase()
      filtered = filtered.filter(
        b =>
          b.nombre_completo?.toLowerCase().includes(searchLower) ||
          b.numero_identificacion.toLowerCase().includes(searchLower) ||
          b.email?.toLowerCase().includes(searchLower)
      )
    }

    return filtered
  }, [beneficiarios, tiposBeneficiario, busqueda])

  const limpiarSeleccion = () => {
    onChange(null)
    setBusqueda('')
  }

  const seleccionarBeneficiario = (beneficiario: Beneficiario) => {
    onChange(beneficiario)
    setOpen(false)
    setBusqueda('')
  }

  return (
    <div className={cn('space-y-2', className)}>
      {/* Label */}
      <Label className="text-sm font-medium text-gray-700">
        {label}
        {required && <span className="text-red-500 ml-1">*</span>}
      </Label>

      {/* Descripción */}
      {description && (
        <p className="text-xs text-gray-500">{description}</p>
      )}

      {/* Selector Popover */}
      <Popover open={open} onOpenChange={setOpen}>
        <PopoverTrigger asChild>
          <Button
            variant="outline"
            role="combobox"
            aria-expanded={open}
            disabled={disabled}
            className="w-full justify-between h-auto min-h-[40px] px-3 py-2 text-sm hover:bg-gray-50"
          >
            <div className="flex items-center gap-2 min-w-0 flex-1">
              <User className="h-4 w-4 text-gray-400 flex-shrink-0" />
              <div className="flex flex-col items-start min-w-0 flex-1">
                {value ? (
                  <>
                    <span className="truncate text-left font-medium">
                      {value.nombre_completo}
                    </span>
                    <span className="text-xs text-gray-500">
                      {value.numero_identificacion}
                    </span>
                  </>
                ) : (
                  <span className="text-gray-400">{placeholder}</span>
                )}
              </div>
            </div>

            {value && !disabled && (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                className="h-6 w-6 p-0 hover:bg-red-100"
                onClick={(e) => {
                  e.stopPropagation()
                  limpiarSeleccion()
                }}
              >
                <X className="h-3 w-3 text-red-500" />
              </Button>
            )}
          </Button>
        </PopoverTrigger>

        <PopoverContent className="w-96 p-0" side="bottom" align="start">
          {/* Barra de búsqueda */}
          <div className="p-3 border-b bg-gray-50">
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Search className="absolute left-2 top-2.5 h-4 w-4 text-gray-400" />
                <Input
                  placeholder="Buscar por nombre o documento..."
                  value={busqueda}
                  onChange={(e) => setBusqueda(e.target.value)}
                  className="pl-8 text-sm"
                />
              </div>
            </div>

            {value && (
              <div className="mt-2 pt-2 border-t flex items-center justify-between">
                <div className="text-xs text-gray-600">
                  <strong>Seleccionado:</strong> {value.nombre_completo}
                </div>
                <Button
                  onClick={limpiarSeleccion}
                  variant="ghost"
                  size="sm"
                  className="h-6 text-xs px-2"
                >
                  <X className="h-3 w-3 mr-1" />
                  Limpiar
                </Button>
              </div>
            )}
          </div>

          {/* Lista de resultados */}
          <div className="max-h-[300px] overflow-y-auto">
            {isLoading ? (
              <div className="flex items-center justify-center py-8">
                <div className="flex flex-col items-center gap-2">
                  <div className="w-8 h-8 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin" />
                  <p className="text-sm text-gray-500">Cargando...</p>
                </div>
              </div>
            ) : beneficiariosFiltrados.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-8 text-gray-500">
                <Users className="h-12 w-12 text-gray-300 mb-2" />
                <p className="text-sm">
                  {busqueda.length >= 2
                    ? 'No se encontraron beneficiarios'
                    : 'Escriba para buscar'}
                </p>
              </div>
            ) : (
              <div className="p-1">
                {beneficiariosFiltrados.map((beneficiario) => (
                  <button
                    key={beneficiario.id}
                    type="button"
                    onClick={() => seleccionarBeneficiario(beneficiario)}
                    className={cn(
                      'w-full text-left px-3 py-2 rounded-md hover:bg-gray-100 transition-colors',
                      value?.id === beneficiario.id && 'bg-blue-50 hover:bg-blue-100'
                    )}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex-1 min-w-0">
                        <div className="font-medium text-sm truncate">
                          {beneficiario.nombre_completo}
                        </div>
                        <div className="text-xs text-gray-500">
                          {beneficiario.numero_identificacion}
                        </div>
                        {beneficiario.cargo && (
                          <div className="text-xs text-gray-400 truncate">
                            {beneficiario.cargo}
                          </div>
                        )}
                      </div>
                      <Badge variant="outline" className="flex-shrink-0 text-xs">
                        {TipoBeneficiarioLabels[beneficiario.tipo_beneficiario]}
                      </Badge>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Footer con contador */}
          {beneficiariosFiltrados.length > 0 && (
            <div className="p-2 border-t bg-gray-50 text-xs text-gray-500 text-center">
              {beneficiariosFiltrados.length}{' '}
              {beneficiariosFiltrados.length === 1 ? 'resultado' : 'resultados'}
            </div>
          )}
        </PopoverContent>
      </Popover>
    </div>
  )
}
