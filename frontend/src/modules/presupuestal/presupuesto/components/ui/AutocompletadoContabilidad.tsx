/**
 * Componente de autocompletado dinámico para campos contables
 * Muestra un dropdown con código y nombre de las cuentas contables
 */

import { useState, useEffect, useRef } from 'react'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Search, Loader2 } from 'lucide-react'
import './AutocompletadoContabilidad.css'

interface OpcionAutocompletado {
  codigo: string
  nombre: string
  label: string
}

interface AutocompletadoContabilidadProps {
  label: string
  value: string
  placeholder: string
  onChange: (value: string) => void
  onBuscar: (busqueda: string) => void
  sugerencias: OpcionAutocompletado[]
  cargando?: boolean
  error?: string
  ayuda?: string
  requerido?: boolean
  disabled?: boolean
}

export default function AutocompletadoContabilidad({
  label,
  value,
  placeholder,
  onChange,
  onBuscar,
  sugerencias,
  cargando = false,
  error,
  ayuda,
  requerido = false,
  disabled = false
}: AutocompletadoContabilidadProps) {
  const [mostrarDropdown, setMostrarDropdown] = useState(false)
  const [inputValue, setInputValue] = useState(value || '')
  const containerRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  // Sincronizar inputValue con value externo cuando cambia la prop
  // Nota: Esta sincronización es necesaria para el comportamiento controlado
  // de inputs que necesitan mantener estado local temporal mientras el usuario escribe
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    setInputValue(value || '')
  }, [value])

  // Cerrar dropdown al hacer clic fuera
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setMostrarDropdown(false)
      }
    }

    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newValue = e.target.value
    setInputValue(newValue)
    onChange(newValue)
    onBuscar(newValue)
    setMostrarDropdown(true)
  }

  const handleSelectSugerencia = (sugerencia: OpcionAutocompletado) => {
    setInputValue(sugerencia.codigo)
    onChange(sugerencia.codigo)
    setMostrarDropdown(false)
    inputRef.current?.blur()
  }

  const handleFocus = () => {
    if (inputValue && sugerencias.length > 0) {
      setMostrarDropdown(true)
    }
  }

  return (
    <div className="col-span-3" ref={containerRef}>
      <Label className="text-[10px] text-gray-600 dark:text-gray-400 mb-0.5 block">
        {label} {requerido && <span className="text-red-500 dark:text-red-400">*</span>}
      </Label>
      
      <div className="relative">
        {/* Input */}
        <div className="relative">
          <Input
            ref={inputRef}
            value={inputValue}
            onChange={handleInputChange}
            onFocus={handleFocus}
            placeholder={placeholder}
            className="h-6 text-[10px] font-mono py-0.5 pr-6 border-blue-300 dark:border-blue-600 focus:border-blue-500 dark:focus:border-blue-400 dark:bg-blue-900/20 dark:text-blue-100"
            disabled={disabled}
          />
          
          {/* Icono de búsqueda o loading */}
          <div className="absolute right-2 top-1/2 transform -translate-y-1/2">
            {cargando ? (
              <Loader2 className="h-3 w-3 text-blue-500 dark:text-blue-400 animate-spin" />
            ) : (
              <Search className="h-3 w-3 text-gray-400 dark:text-gray-500" />
            )}
          </div>
        </div>

        {/* Dropdown de sugerencias - Con z-index alto para aparecer sobre la tabla */}
        {mostrarDropdown && sugerencias.length > 0 && (
          <div
            className="dropdown-fixed dark:bg-gray-800 dark:border-gray-600"
            style={{
              top: `${inputRef.current?.getBoundingClientRect().bottom ?? 0}px`,
              left: `${inputRef.current?.getBoundingClientRect().left ?? 0}px`,
              width: `${inputRef.current?.getBoundingClientRect().width ?? 400}px`
            }}
          >
            {sugerencias.map((sugerencia, index) => (
              <button
                key={`${sugerencia.codigo}-${index}`}
                type="button"
                onClick={() => handleSelectSugerencia(sugerencia)}
                className="w-full px-2 py-1.5 text-left hover:bg-blue-50 dark:hover:bg-blue-900/50 focus:bg-blue-100 dark:focus:bg-blue-900/70 focus:outline-none border-b border-gray-100 dark:border-gray-700 last:border-0"
              >
                <div className="flex items-start gap-2">
                  <span className="text-[10px] font-mono font-semibold text-blue-700 dark:text-blue-300 min-w-[80px]">
                    {sugerencia.codigo}
                  </span>
                  <span className="text-[10px] text-gray-700 dark:text-gray-300 flex-1 line-clamp-2">
                    {sugerencia.nombre}
                  </span>
                </div>
              </button>
            ))}
          </div>
        )}

        {/* Mensaje cuando no hay resultados - Con posicionamiento fijo */}
        {mostrarDropdown && !cargando && inputValue.length >= 2 && sugerencias.length === 0 && (
          <div
            className="no-results-dropdown dark:bg-gray-800 dark:border-gray-600"
            style={{
              top: `${inputRef.current?.getBoundingClientRect().bottom ?? 0}px`,
              left: `${inputRef.current?.getBoundingClientRect().left ?? 0}px`,
              width: `${inputRef.current?.getBoundingClientRect().width ?? 200}px`
            }}
          >
            <p className="text-[10px] text-gray-500 dark:text-gray-400 text-center">
              No se encontraron cuentas contables
            </p>
          </div>
        )}
      </div>

      {/* Texto de ayuda */}
      {ayuda && !error && (
        <span className="text-[9px] text-blue-600 dark:text-blue-400 mt-0.5 block">
          {ayuda}
        </span>
      )}

      {/* Error */}
      {error && (
        <span className="text-red-500 dark:text-red-400 text-[9px] block mt-0.5">
          {error}
        </span>
      )}
    </div>
  )
}
