/**
 * Componente compacto de autocompletado para campos contables y contraloría
 * Diseñado para el contexto inline de la tabla de rubros (col-span-1)
 * 
 * Flujo de integración con catálogos:
 * - El backend filtra automáticamente por tipo_entidad (PUBLICA/EICE) del usuario logueado
 * - Para Entidades Públicas → catálogos contables CGN de Entidades Territoriales
 * - Para EICE → catálogos contables CGN específicos para EICE
 * - Contraloría: catálogo común para ambos tipos de entidad
 * 
 * Mapeo de clases contables (gestionado por el backend):
 * - INGRESO: contabilidad_1 → Clase 13 (Ctas x Cobrar), contabilidad_2 → Clase 4 (Ingresos)
 * - GASTO: contabilidad_1 → Clase 2 (Pasivos), contabilidad_2 → Clase 5/6 (Costos/Gastos)
 */

import { useState, useRef, useEffect, useCallback } from 'react'
import { Input } from '@/components/ui/input'
import { Loader2, Search, ChevronDown } from 'lucide-react'

interface OpcionAutocompletado {
  codigo: string
  nombre: string
  label: string
}

interface AutocompletadoInlineContableProps {
  /** Valor actual del campo */
  value: string
  /** Callback cuando cambia el valor */
  onChange: (value: string) => void
  /** Callback para buscar sugerencias (se invoca al escribir >= 1 caracter) */
  onBuscar?: (busqueda: string) => void
  /** Lista de sugerencias/opciones disponibles */
  sugerencias: OpcionAutocompletado[]
  /** Estado de carga */
  cargando?: boolean
  /** Placeholder del input */
  placeholder?: string
  /** Tooltip de ayuda (title del input) */
  ayuda?: string
  /** Campo deshabilitado */
  disabled?: boolean
  /** Mensaje de error de validación */
  error?: string
  /** Etiqueta compacta que se muestra encima del input */
  etiqueta?: string
  /** 
   * Modo del componente:
   * - 'busqueda': Busca sugerencias mientras el usuario escribe (para contabilidad)
   * - 'seleccion': Muestra lista completa al enfocar (para contraloría/prefijos)
   */
  modo?: 'busqueda' | 'seleccion'
  /**
   * Callback especial para cuando se selecciona una opción
   * Si se provee, se llama con el código seleccionado en vez de usar onChange
   * Útil para contraloría donde el código final se construye diferente
   */
  onSeleccionar?: (codigo: string) => void
  /** Ancho mínimo del dropdown en pixels */
  anchoDropdown?: number
}

export default function AutocompletadoInlineContable({
  value,
  onChange,
  onBuscar,
  sugerencias,
  cargando = false,
  placeholder = '',
  ayuda,
  disabled = false,
  error,
  etiqueta,
  modo = 'busqueda',
  onSeleccionar,
  anchoDropdown = 320,
}: AutocompletadoInlineContableProps) {
  const [mostrarDropdown, setMostrarDropdown] = useState(false)
  const [inputLocal, setInputLocal] = useState(value || '')
  const containerRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  // Sincronizar valor externo → local
  useEffect(() => {
    setInputLocal(value || '')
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

  // Cerrar dropdown al hacer scroll en el contenedor padre
  useEffect(() => {
    if (!mostrarDropdown) return

    const handleScroll = () => {
      setMostrarDropdown(false)
    }

    // Buscar el contenedor scrollable más cercano
    let parent = containerRef.current?.parentElement
    while (parent) {
      if (parent.scrollHeight > parent.clientHeight) {
        parent.addEventListener('scroll', handleScroll, { passive: true })
        break
      }
      parent = parent.parentElement
    }

    window.addEventListener('scroll', handleScroll, { passive: true })

    return () => {
      let p = containerRef.current?.parentElement
      while (p) {
        if (p.scrollHeight > p.clientHeight) {
          p.removeEventListener('scroll', handleScroll)
          break
        }
        p = p.parentElement
      }
      window.removeEventListener('scroll', handleScroll)
    }
  }, [mostrarDropdown])

  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const newValue = e.target.value
    setInputLocal(newValue)
    onChange(newValue)

    if (modo === 'busqueda' && onBuscar) {
      onBuscar(newValue)
      if (newValue.length >= 1) {
        setMostrarDropdown(true)
      } else {
        setMostrarDropdown(false)
      }
    }
  }, [onChange, onBuscar, modo])

  const handleFocus = useCallback(() => {
    if (modo === 'seleccion') {
      // En modo selección, mostrar todas las opciones al enfocar
      setMostrarDropdown(true)
    } else if (inputLocal && sugerencias.length > 0) {
      setMostrarDropdown(true)
    }
  }, [modo, inputLocal, sugerencias.length])

  const handleSeleccionar = useCallback((opcion: OpcionAutocompletado) => {
    if (onSeleccionar) {
      onSeleccionar(opcion.codigo)
    } else {
      setInputLocal(opcion.codigo)
      onChange(opcion.codigo)
    }
    setMostrarDropdown(false)
    inputRef.current?.blur()
  }, [onSeleccionar, onChange])

  // Calcular posición del dropdown
  const getDropdownStyle = useCallback((): React.CSSProperties => {
    if (!inputRef.current) return {}
    const rect = inputRef.current.getBoundingClientRect()
    const viewportHeight = window.innerHeight
    const spaceBelow = viewportHeight - rect.bottom
    const dropdownMaxHeight = 192 // 12rem = 192px

    // Si hay poco espacio abajo, mostrar arriba
    const showAbove = spaceBelow < dropdownMaxHeight && rect.top > dropdownMaxHeight

    return {
      position: 'fixed' as const,
      left: `${rect.left}px`,
      width: `${Math.max(rect.width, anchoDropdown)}px`,
      maxHeight: `${dropdownMaxHeight}px`,
      zIndex: 9999,
      ...(showAbove
        ? { bottom: `${viewportHeight - rect.top + 2}px` }
        : { top: `${rect.bottom + 2}px` }),
    }
  }, [anchoDropdown])

  const opcionesFiltradas = modo === 'seleccion' && inputLocal
    ? sugerencias.filter(s =>
        s.codigo.toLowerCase().includes(inputLocal.toLowerCase()) ||
        s.nombre.toLowerCase().includes(inputLocal.toLowerCase())
      )
    : sugerencias

  return (
    <div className="col-span-1" ref={containerRef}>
      {/* Etiqueta compacta opcional */}
      {etiqueta && (
        <span className="text-[7px] font-semibold text-blue-600 dark:text-blue-400 block leading-none mb-0.5 truncate" title={ayuda}>
          {etiqueta}
        </span>
      )}

      <div className="relative">
        <Input
          ref={inputRef}
          value={inputLocal}
          onChange={handleInputChange}
          onFocus={handleFocus}
          placeholder={placeholder}
          title={ayuda}
          className="h-6 text-[9px] font-mono py-0.5 pr-5 border-blue-300 dark:border-blue-600 focus:border-blue-500 dark:focus:border-blue-400 dark:bg-blue-900/20 dark:text-blue-100"
          disabled={disabled}
        />

        {/* Icono indicador */}
        <div className="absolute right-1 top-1/2 transform -translate-y-1/2 pointer-events-none">
          {cargando ? (
            <Loader2 className="h-2.5 w-2.5 text-blue-500 animate-spin" />
          ) : modo === 'seleccion' ? (
            <ChevronDown className="h-2.5 w-2.5 text-gray-400" />
          ) : (
            <Search className="h-2.5 w-2.5 text-gray-400" />
          )}
        </div>
      </div>

      {/* Dropdown de sugerencias */}
      {mostrarDropdown && opcionesFiltradas.length > 0 && (
        <div
          className="bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-md shadow-2xl overflow-y-auto"
          style={getDropdownStyle()}
        >
          {opcionesFiltradas.map((opcion, index) => (
            <button
              key={`${opcion.codigo}-${index}`}
              type="button"
              onClick={() => handleSeleccionar(opcion)}
              className="w-full px-2 py-1.5 text-left hover:bg-blue-50 dark:hover:bg-blue-900/50 focus:bg-blue-100 dark:focus:bg-blue-900/70 focus:outline-none border-b border-gray-100 dark:border-gray-700 last:border-0 transition-colors"
            >
              <div className="flex items-start gap-2">
                <span className="text-[10px] font-mono font-semibold text-blue-700 dark:text-blue-300 whitespace-nowrap">
                  {opcion.codigo}
                </span>
                <span className="text-[10px] text-gray-700 dark:text-gray-300 flex-1 line-clamp-2 leading-tight">
                  {opcion.nombre}
                </span>
              </div>
            </button>
          ))}
        </div>
      )}

      {/* Mensaje cuando no hay resultados en modo búsqueda */}
      {mostrarDropdown && !cargando && modo === 'busqueda' && inputLocal.length >= 2 && opcionesFiltradas.length === 0 && (
        <div
          className="bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-md shadow-lg p-2"
          style={getDropdownStyle()}
        >
          <p className="text-[10px] text-gray-500 dark:text-gray-400 text-center">
            No se encontraron cuentas
          </p>
        </div>
      )}

      {/* Error de validación */}
      {error && (
        <span className="text-red-500 text-[8px] block leading-tight mt-0.5">
          {error}
        </span>
      )}
    </div>
  )
}
