/**
 * Selector de Tipos de Modificación - CON VALIDACIÓN DE INCOMPATIBILIDADES
 * Implementa validación en tiempo real de tipos incompatibles
 */

import { useCallback, memo } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Badge } from '@/components/ui/badge'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { CheckCircle2 } from 'lucide-react'
import { TipoModificacion } from '../../types/modificaciones.types'

interface SelectorTiposModificacionProps {
  tiposSeleccionados: TipoModificacion[]
  onChange: (tipos: TipoModificacion[]) => void
  disabled?: boolean
}

// Todos los tipos disponibles según Decreto 111/1996
const TIPOS_DISPONIBLES = [
  TipoModificacion.ADICION,
  TipoModificacion.REDUCCION,
  TipoModificacion.CONTRACREDITO,
  TipoModificacion.APLAZAMIENTO,
  TipoModificacion.DESAPLAZAMIENTO
]

// Incompatibilidades según reglas de negocio
const INCOMPATIBILIDADES: Record<TipoModificacion, TipoModificacion[]> = {
  ADICION: [TipoModificacion.REDUCCION],
  REDUCCION: [TipoModificacion.ADICION],
  CREDITO: [],
  CONTRACREDITO: [],
  APLAZAMIENTO: [TipoModificacion.DESAPLAZAMIENTO],
  DESAPLAZAMIENTO: [TipoModificacion.APLAZAMIENTO]
}

const obtenerDescripcionTipo = (tipo: TipoModificacion): string => {
  const descripciones: Record<TipoModificacion, string> = {
    ADICION: 'Incrementa el presupuesto total de ingresos y gastos',
    REDUCCION: 'Disminuye el presupuesto total por menor recaudo',
    CREDITO: 'Aumenta el presupuesto en rubros de gastos (destino del traslado)',
    CONTRACREDITO: 'Traslado presupuestal entre rubros de gastos (origen del traslado)',
    APLAZAMIENTO: 'Congela temporalmente recursos de gasto',
    DESAPLAZAMIENTO: 'Libera recursos previamente aplazados'
  }
  return descripciones[tipo] || tipo
}

const obtenerColorTipo = (tipo: TipoModificacion): string => {
  const colores: Record<TipoModificacion, string> = {
    ADICION: 'bg-emerald-100 text-emerald-800 border-emerald-300',
    REDUCCION: 'bg-rose-100 text-rose-800 border-rose-300',
    CREDITO: 'bg-sky-100 text-sky-800 border-sky-300',
    CONTRACREDITO: 'bg-orange-100 text-orange-800 border-orange-300',
    APLAZAMIENTO: 'bg-amber-100 text-amber-800 border-amber-300',
    DESAPLAZAMIENTO: 'bg-blue-100 text-blue-800 border-blue-300'
  }
  return colores[tipo] || 'bg-slate-100 text-slate-800 border-slate-300'
}

export default memo(function SelectorTiposModificacion({
  tiposSeleccionados,
  onChange,
  disabled = false
}: SelectorTiposModificacionProps) {

  // Determinar qué tipos están deshabilitados por incompatibilidad
  const obtenerTiposDeshabilitados = useCallback((): TipoModificacion[] => {
    const deshabilitados: TipoModificacion[] = []

    tiposSeleccionados.forEach(tipoSeleccionado => {
      const incompatibles = INCOMPATIBILIDADES[tipoSeleccionado] || []
      incompatibles.forEach(incompatible => {
        if (!deshabilitados.includes(incompatible)) {
          deshabilitados.push(incompatible)
        }
      })
    })

    return deshabilitados
  }, [tiposSeleccionados])

  const tiposDeshabilitados = obtenerTiposDeshabilitados()

  // Handler con validación de incompatibilidades
  const handleToggleTipo = useCallback((tipo: TipoModificacion) => {
    if (disabled) return

    const yaSeleccionado = tiposSeleccionados.includes(tipo)
    const estaDeshabilitado = tiposDeshabilitados.includes(tipo)

    // No permitir seleccionar tipos incompatibles
    if (!yaSeleccionado && estaDeshabilitado) {
      return
    }

    if (yaSeleccionado) {
      // Deseleccionar: remover el tipo
      const nuevosTipos = tiposSeleccionados.filter(t => t !== tipo)
      // Permitir deseleccionar todos
      onChange(nuevosTipos)
    } else {
      // Seleccionar: agregar el tipo
      onChange([...tiposSeleccionados, tipo])
    }
  }, [tiposSeleccionados, tiposDeshabilitados, onChange, disabled])

  return (
    <div className="space-y-4">
      {/* Checkboxes en fila horizontal */}
      <div className="flex flex-wrap gap-6">
        {TIPOS_DISPONIBLES.map((tipo) => {
          const isSeleccionado = tiposSeleccionados.includes(tipo)
          const estaDeshabilitado = tiposDeshabilitados.includes(tipo)

          return (
            <div
              key={tipo}
              className={`flex items-center gap-2 ${
                estaDeshabilitado ? 'opacity-40 cursor-not-allowed' : 'cursor-pointer'
              }`}
            >
              <Checkbox
                id={`tipo-${tipo}`}
                checked={isSeleccionado}
                disabled={disabled || estaDeshabilitado}
                onCheckedChange={() => handleToggleTipo(tipo)}
                className="h-4 w-4"
              />
              <label
                htmlFor={`tipo-${tipo}`}
                className={`text-sm font-semibold transition-colors ${
                  estaDeshabilitado 
                    ? 'text-pres-text-muted cursor-not-allowed' 
                    : isSeleccionado
                      ? 'text-blue-700 dark:text-blue-300'
                      : 'text-pres-text cursor-pointer hover:text-blue-600 dark:hover:text-blue-400'
                }`}
              >
                {tipo}
                {estaDeshabilitado && (
                  <span className="text-xs ml-1 italic">(Incompatible)</span>
                )}
              </label>
            </div>
          )
        })}
      </div>

      {/* Alert informativa si hay selección */}
      {tiposSeleccionados.length > 0 && (
        <Alert className="border-blue-200 dark:border-blue-800 bg-blue-50 dark:bg-blue-900/20">
          <CheckCircle2 className="h-4 w-4 text-blue-600 dark:text-blue-400" />
          <AlertDescription className="text-sm text-blue-700 dark:text-blue-300">
            {tiposSeleccionados.length === 1
              ? `Tipo seleccionado: ${tiposSeleccionados[0]}`
              : `Modificación compuesta con ${tiposSeleccionados.length} tipos seleccionados`
            }
          </AlertDescription>
        </Alert>
      )}
    </div>
  )
})
