/**
 * Component: VigenciaSelector
 * Sistema GESPRECON - Frontend
 *
 * Selector dropdown para cambiar entre vigencias fiscales
 * Se integra en el header de la aplicación
 */

import React, { useState } from 'react'
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectLabel,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Calendar, AlertCircle } from 'lucide-react'
import { useVigencia } from '../hooks/useVigencia'
import { useVigencias } from '../hooks/useVigencias'
import { ModalTransicionVigencia } from './ModalTransicionVigencia'
import type { Vigencia, EstadoVigencia } from '../types/vigencia.types'

// ============================================================================
// HELPERS
// ============================================================================

/**
 * Obtener badge según estado de vigencia
 */
const getEstadoBadge = (estado: EstadoVigencia) => {
  switch (estado) {
    case 'ABIERTA':
      return <Badge variant="default" className="bg-green-600 text-white border-transparent">Activa</Badge>
    case 'CERRADA':
      return <Badge variant="secondary">Cerrada</Badge>
    case 'FUTURA':
      return <Badge variant="outline">Futura</Badge>
    default:
      return null
  }
}

/**
 * Formatear display de vigencia
 */
const formatVigenciaDisplay = (vigencia: Vigencia): string => {
  const periodo = vigencia.tipo_periodo === 'TRIMESTRAL' ? 'Trim.' : 'Sem.'
  return `${vigencia.anio} - ${periodo}`
}

/**
 * Obtener clase de color según estado
 */
const getEstadoColor = (estado: EstadoVigencia): string => {
  switch (estado) {
    case 'ABIERTA':
      return 'text-green-600 dark:text-green-400'
    case 'CERRADA':
      return 'text-gray-600 dark:text-gray-400'
    case 'FUTURA':
      return 'text-blue-600 dark:text-blue-400'
    default:
      return 'text-gray-600'
  }
}

// ============================================================================
// COMPONENT
// ============================================================================

export const VigenciaSelector: React.FC = () => {
  const { vigenciaActual, modoConsulta, cambiarVigencia } = useVigencia()
  const { vigenciasAbiertas, vigenciasCerradas, vigenciasFuturas, loading, vigencias } = useVigencias()

  const [modalOpen, setModalOpen] = useState(false)
  const [vigenciaDestino, setVigenciaDestino] = useState<Vigencia | null>(null)

  /**
   * Handler: cambiar vigencia seleccionada
   */
  const handleChange = (value: string) => {
    const vigenciaId = parseInt(value, 10)
    if (!isNaN(vigenciaId) && vigenciaActual) {
      // Si es la misma vigencia, no hacer nada
      if (vigenciaId === vigenciaActual.id) {
        return
      }

      // Encontrar vigencia destino
      const vigencia = vigencias.find((v: Vigencia) => v.id === vigenciaId)
      if (vigencia) {
        setVigenciaDestino(vigencia)
        setModalOpen(true)
      }
    }
  }

  /**
   * Confirmar cambio de vigencia
   */
  const handleConfirmarCambio = () => {
    if (vigenciaDestino) {
      cambiarVigencia(vigenciaDestino.id)
      setModalOpen(false)
      setVigenciaDestino(null)
    }
  }

  /**
   * Cancelar cambio de vigencia
   */
  const handleCancelarCambio = () => {
    setModalOpen(false)
    setVigenciaDestino(null)
  }

  // Loading state
  if (loading) {
    return (
      <div className="flex items-center gap-2 px-4 py-2 text-sm text-gray-500">
        <Calendar className="h-4 w-4 animate-pulse" />
        <span>Cargando...</span>
      </div>
    )
  }

  // No hay vigencia actual
  if (!vigenciaActual) {
    return (
      <div className="flex items-center gap-2 px-4 py-2 text-sm text-amber-600 dark:text-amber-400">
        <AlertCircle className="h-4 w-4" />
        <span>Sin vigencia activa</span>
      </div>
    )
  }

  return (
    <div className="flex items-center gap-2">
      {/* Icono de calendario */}
      <Calendar className="h-4 w-4 text-white/80" />

      {/* Select de vigencias */}
      <Select
        value={vigenciaActual.id.toString()}
        onValueChange={handleChange}
      >
        <SelectTrigger className="w-[200px] border-none shadow-none focus:ring-0 bg-transparent text-white hover:text-white/90 hover:bg-white/5">
          <SelectValue>
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold text-white">
                {formatVigenciaDisplay(vigenciaActual)}
              </span>
              {getEstadoBadge(vigenciaActual.estado)}
            </div>
          </SelectValue>
        </SelectTrigger>

        <SelectContent>
          {/* Grupo: Vigencia Activa */}
          {vigenciasAbiertas.length > 0 && (
            <SelectGroup>
              <SelectLabel>Vigencia Activa</SelectLabel>
              {vigenciasAbiertas.map((vigencia) => (
                <SelectItem
                  key={vigencia.id}
                  value={vigencia.id.toString()}
                >
                  <div className="flex items-center justify-between gap-4 w-full">
                    <span className={getEstadoColor(vigencia.estado)}>
                      {formatVigenciaDisplay(vigencia)}
                    </span>
                    {vigencia.es_actual && (
                      <Badge variant="default" className="ml-2 bg-green-600 text-white border-transparent">
                        Actual
                      </Badge>
                    )}
                  </div>
                </SelectItem>
              ))}
            </SelectGroup>
          )}

          {/* Grupo: Vigencias Futuras */}
          {vigenciasFuturas.length > 0 && (
            <SelectGroup>
              <SelectLabel>Vigencias Futuras</SelectLabel>
              {vigenciasFuturas.map((vigencia) => (
                <SelectItem
                  key={vigencia.id}
                  value={vigencia.id.toString()}
                >
                  <div className="flex items-center justify-between gap-4 w-full">
                    <span className={getEstadoColor(vigencia.estado)}>
                      {formatVigenciaDisplay(vigencia)}
                    </span>
                    <Badge variant="outline">Futura</Badge>
                  </div>
                </SelectItem>
              ))}
            </SelectGroup>
          )}

          {/* Grupo: Historial (Vigencias Cerradas) */}
          {vigenciasCerradas.length > 0 && (
            <SelectGroup>
              <SelectLabel>Historial</SelectLabel>
              {vigenciasCerradas
                .sort((a, b) => b.anio - a.anio) // Ordenar por año descendente
                .map((vigencia) => (
                  <SelectItem
                    key={vigencia.id}
                    value={vigencia.id.toString()}
                  >
                    <div className="flex items-center justify-between gap-4 w-full">
                      <span className={getEstadoColor(vigencia.estado)}>
                        {formatVigenciaDisplay(vigencia)}
                      </span>
                      <div className="flex items-center gap-1">
                        <Badge variant="secondary">Cerrada</Badge>
                        {vigencia.tiene_rezago && (
                          <Badge variant="default" className="ml-1 bg-amber-600 text-white border-transparent">
                            Rezago
                          </Badge>
                        )}
                      </div>
                    </div>
                  </SelectItem>
                ))}
            </SelectGroup>
          )}
        </SelectContent>
      </Select>

      {/* Indicador de modo consulta */}
      {modoConsulta && (
        <Badge variant="outline" className="text-xs">
          Solo lectura
        </Badge>
      )}

      {/* Modal de confirmación de transición */}
      <ModalTransicionVigencia
        open={modalOpen}
        onClose={handleCancelarCambio}
        onConfirm={handleConfirmarCambio}
        vigenciaOrigen={vigenciaActual}
        vigenciaDestino={vigenciaDestino}
      />
    </div>
  )
}
