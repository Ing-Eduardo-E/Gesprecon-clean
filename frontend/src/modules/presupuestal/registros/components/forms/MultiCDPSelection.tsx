/**
 * Componente para selección múltiple de CDPs al crear un RP
 * Permite seleccionar uno o varios CDPs en estado ELABORADO disponibles
 * 
 * IMPORTANTE: Los RPs se crean a partir de CDPs ELABORADOS.
 * Después de crear el RP, los CDPs pasan a estado EXPEDIDO.
 */

import React, { useState, useEffect } from 'react'
import type { UseFormSetValue } from 'react-hook-form'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import { 
  Search, 
  FileCheck, 
  AlertCircle, 
  CheckCircle,
  Loader2,
  ChevronLeft,
  ChevronRight
} from 'lucide-react'
import { useVigenciaActual } from '../../../hooks/useVigenciaActual'
import type { CrearRPData } from '../../types/rp.types'
import { default as rpService } from '../../services/rpService'
import type { CDPDisponible } from '../../services/rpService'
import { formatearMoneda as formatCurrency } from '@/lib/utils/formatters'
import { formatISODate } from '@/utils/dateUtils'
import { logger } from '@/utils/logger'

// Interfaz para la selección múltiple de CDPs
export interface RubroEditado {
  rubro_id: number
  rubro_codigo_completo: string
  rubro_nombre: string
  valor_original: number
  valor_editado: number
  porcentaje_original: number
}

export interface CDPSeleccionado {
  cdp_id: string
  cdp: CDPDisponible
  valor_utilizado: number
  valor_disponible: number
  valor_liberado: number
  porcentaje_utilizacion: number
  rubros_editados?: RubroEditado[]
}

export interface SeleccionMultipleCDP {
  cdps_seleccionados: CDPSeleccionado[]
  valor_total_cdps: number
  valor_total_utilizado: number
  valor_total_liberado: number
  cantidad_cdps: number
}

interface MultiCDPSelectionProps {
  setValue: UseFormSetValue<CrearRPData>
  onSelectionChange?: (selection: SeleccionMultipleCDP) => void
  valorContratoActual?: number
}

const MultiCDPSelection: React.FC<MultiCDPSelectionProps> = ({
  setValue,
  onSelectionChange,
  valorContratoActual = 0
}) => {
  const [searchTerm, setSearchTerm] = useState('')
  const [loading, setLoading] = useState(false)
  const [cdpsDisponibles, setCdpsDisponibles] = useState<CDPDisponible[]>([])
  const [error, setError] = useState<string | null>(null)
  const { vigenciaActual } = useVigenciaActual()
  
  // Estados de paginación
  const [currentPage, setCurrentPage] = useState(1)
  const [itemsPerPage, setItemsPerPage] = useState(10)
  
  const [seleccion, setSeleccion] = useState<SeleccionMultipleCDP>({
    cdps_seleccionados: [],
    valor_total_cdps: 0,
    valor_total_utilizado: 0,
    valor_total_liberado: 0,
    cantidad_cdps: 0
  })

  // Cargar CDPs disponibles al montar el componente
  useEffect(() => {
    const cargarCDPsDisponibles = async () => {
      if (!vigenciaActual) return

      setLoading(true)
      setError(null)
      
      try {
        const response = await rpService.obtenerCDPsDisponibles(vigenciaActual)
        setCdpsDisponibles(response.results || [])
      } catch (error) {
        logger.error('Error al cargar CDPs disponibles:', error)
        setError('Error al cargar CDPs disponibles. Por favor intente nuevamente.')
      } finally {
        setLoading(false)
      }
    }

    cargarCDPsDisponibles()
  }, [vigenciaActual])

  // CDPs filtrados por búsqueda
  const cdpsFiltrados = cdpsDisponibles.filter(cdp => {
    const searchLower = searchTerm.toLowerCase()
    
    // Buscar en número CDP y objeto
    const matchNumeroObjeto = cdp.numero_cdp?.toLowerCase().includes(searchLower) ||
      cdp.objeto_gasto?.toLowerCase().includes(searchLower)
    
    // Buscar en primer rubro (compatibilidad)
    const matchPrimerRubro = cdp.rubro_codigo_completo?.toLowerCase().includes(searchLower) ||
      cdp.rubro_presupuestal_nombre?.toLowerCase().includes(searchLower)
    
    // Buscar en TODOS los rubros
    const matchRubros = cdp.rubros?.some(rubro =>
      rubro.rubro_codigo_completo?.toLowerCase().includes(searchLower) ||
      rubro.rubro_nombre?.toLowerCase().includes(searchLower)
    )
    
    return matchNumeroObjeto || matchPrimerRubro || matchRubros
  })

  // Resetear página cuando cambia el filtro o el tamaño de página
  // Nota: Este reset es necesario cuando cambian las dependencias de paginación
  // para evitar que el usuario quede en una página inexistente después de filtrar
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => {
    setCurrentPage(1)
  }, [searchTerm, itemsPerPage])

  // Cálculos de paginación
  const totalPages = Math.ceil(cdpsFiltrados.length / itemsPerPage)
  const startIndex = (currentPage - 1) * itemsPerPage
  const endIndex = startIndex + itemsPerPage
  const cdpsPaginados = cdpsFiltrados.slice(startIndex, endIndex)

  // Verificar si un CDP está seleccionado
  const isCDPSeleccionado = (cdpId: number): boolean => {
    return seleccion.cdps_seleccionados.some(s => s.cdp_id === cdpId.toString())
  }

  // Obtener datos de un CDP seleccionado
  const getCDPSeleccionado = (cdpId: number): CDPSeleccionado | undefined => {
    return seleccion.cdps_seleccionados.find(s => s.cdp_id === cdpId.toString())
  }

  // Manejar selección/deselección de CDP
  const handleCDPToggle = (cdp: CDPDisponible, checked: boolean) => {
    if (checked) {
      // Inicializar rubros editados con los valores originales del CDP
      const rubrosEditados: RubroEditado[] = cdp.rubros?.map(rubro => ({
        rubro_id: rubro.rubro_id,
        rubro_codigo_completo: rubro.rubro_codigo_completo,
        rubro_nombre: rubro.rubro_nombre,
        valor_original: rubro.valor_asignado,
        valor_editado: rubro.valor_asignado,
        porcentaje_original: rubro.porcentaje
      })) || []
      
      // Agregar CDP a la selección
      const nuevoCDP: CDPSeleccionado = {
        cdp_id: cdp.id.toString(),
        cdp: cdp,
        valor_utilizado: cdp.valor_solicitado, // Por defecto usar todo el valor
        valor_disponible: cdp.valor_solicitado,
        valor_liberado: 0,
        porcentaje_utilizacion: 100,
        rubros_editados: rubrosEditados
      }
      
      const nuevaSeleccion = {
        ...seleccion,
        cdps_seleccionados: [...seleccion.cdps_seleccionados, nuevoCDP]
      }
      
      actualizarSeleccion(nuevaSeleccion)
    } else {
      // Remover CDP de la selección
      const nuevaSeleccion = {
        ...seleccion,
        cdps_seleccionados: seleccion.cdps_seleccionados.filter(s => s.cdp_id !== cdp.id.toString())
      }
      
      actualizarSeleccion(nuevaSeleccion)
    }
  }

  // Manejar cambio de valor utilizado de un CDP
  const handleValorUtilizadoChange = (cdpId: string, nuevoValor: number) => {
    const nuevaSeleccion = {
      ...seleccion,
      cdps_seleccionados: seleccion.cdps_seleccionados.map(s => {
        if (s.cdp_id === cdpId) {
          const valorLiberado = s.valor_disponible - nuevoValor
          const porcentaje = (nuevoValor / s.valor_disponible) * 100
          return {
            ...s,
            valor_utilizado: nuevoValor,
            valor_liberado: valorLiberado,
            porcentaje_utilizacion: porcentaje
          }
        }
        return s
      })
    }
    
    actualizarSeleccion(nuevaSeleccion)
  }

  // Manejar cambio de valor de un rubro individual
  const handleValorRubroChange = (cdpId: string, rubroId: number, nuevoValor: number) => {
    const nuevaSeleccion = {
      ...seleccion,
      cdps_seleccionados: seleccion.cdps_seleccionados.map(s => {
        if (s.cdp_id === cdpId) {
          // Actualizar el rubro editado
          const rubrosActualizados = s.rubros_editados?.map(rubro => {
            if (rubro.rubro_id === rubroId) {
              return {
                ...rubro,
                valor_editado: nuevoValor
              }
            }
            return rubro
          }) || []
          
          // Calcular nuevo valor total utilizado (suma de todos los rubros editados)
          const nuevoValorTotal = rubrosActualizados.reduce((sum, r) => sum + r.valor_editado, 0)
          const valorLiberado = s.valor_disponible - nuevoValorTotal
          const porcentaje = (nuevoValorTotal / s.valor_disponible) * 100
          
          return {
            ...s,
            rubros_editados: rubrosActualizados,
            valor_utilizado: nuevoValorTotal,
            valor_liberado: valorLiberado,
            porcentaje_utilizacion: porcentaje
          }
        }
        return s
      })
    }
    
    actualizarSeleccion(nuevaSeleccion)
  }

  // Actualizar totales y propagar cambios
  const actualizarSeleccion = (nuevaSeleccion: SeleccionMultipleCDP) => {
    const totales = nuevaSeleccion.cdps_seleccionados.reduce(
      (acc, cdp) => ({
        valor_total_cdps: acc.valor_total_cdps + cdp.valor_disponible,
        valor_total_utilizado: acc.valor_total_utilizado + cdp.valor_utilizado,
        valor_total_liberado: acc.valor_total_liberado + cdp.valor_liberado
      }),
      { valor_total_cdps: 0, valor_total_utilizado: 0, valor_total_liberado: 0 }
    )

    const seleccionFinal = {
      ...nuevaSeleccion,
      ...totales,
      cantidad_cdps: nuevaSeleccion.cdps_seleccionados.length
    }

    setSeleccion(seleccionFinal)
    
    // Actualizar formulario principal con valores calculados
    if (seleccionFinal.cdps_seleccionados.length > 0) {
      setValue('valor_total_cdps', seleccionFinal.valor_total_utilizado)
      setValue('valor_contrato', seleccionFinal.valor_total_utilizado)
    } else {
      // Si no hay CDPs seleccionados, resetear valores a 0
      setValue('valor_total_cdps', 0)
      setValue('valor_contrato', 0)
    }
    
    // Propagar cambios al componente padre
    onSelectionChange?.(seleccionFinal)
  }


  // Validaciones
  const hayErrores = () => {
    return valorContratoActual > seleccion.valor_total_utilizado
  }

  const getMensajeValidacion = () => {
    if (seleccion.cantidad_cdps === 0) {
      return "Debe seleccionar al menos un CDP"
    }
    if (valorContratoActual > seleccion.valor_total_utilizado) {
      return `El valor del contrato (${formatCurrency(valorContratoActual)}) excede el valor total de CDPs seleccionados (${formatCurrency(seleccion.valor_total_utilizado)})`
    }
    return null
  }

  return (
    <Card className="bg-pres-bg-card border-pres-border transition-colors">
      <CardHeader className="bg-blue-50 dark:bg-blue-950/20 border-b border-blue-200 dark:border-blue-800/50 transition-colors">
        <CardTitle className="text-blue-800 dark:text-blue-300 flex items-center gap-2">
          <FileCheck className="h-5 w-5" />
          Selección de CDPs Disponibles (Estado: ELABORADO)
          {loading && <Loader2 className="h-4 w-4 animate-spin" />}
        </CardTitle>
        <CardDescription className="text-blue-700 dark:text-blue-400">
          Seleccione uno o más CDPs en estado ELABORADO para comprometer en este Registro Presupuestal.
          Los CDPs pasarán a estado EXPEDIDO después de crear el RP.
        </CardDescription>
      </CardHeader>
      
      <CardContent className="space-y-4 pt-4">
        {/* Búsqueda y controles */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center gap-2">
          <div className="relative flex-1 w-full">
            <Search className="absolute left-3 top-2.5 h-4 w-4 text-pres-text-muted" />
            <Input
              placeholder="Buscar CDPs por número, objeto, rubro..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-10"
            />
          </div>
          
          {/* Selector de tamaño de página */}
          <div className="flex items-center gap-2 w-full sm:w-auto">
            <Label className="text-xs text-pres-text-secondary whitespace-nowrap">Mostrar:</Label>
            <select
              value={itemsPerPage}
              onChange={(e) => setItemsPerPage(Number(e.target.value))}
              title="Registros por página"
              className="h-9 px-3 py-1 text-sm border border-pres-border rounded-md bg-pres-bg-card text-pres-text focus:outline-none focus:ring-2 focus:ring-blue-500 transition-colors"
            >
              <option value={10}>10</option>
              <option value={25}>25</option>
              <option value={50}>50</option>
              <option value={100}>100</option>
            </select>
            <span className="text-xs text-pres-text-secondary">por página</span>
          </div>
          
          <Badge variant="outline" className="text-xs whitespace-nowrap">
            {cdpsFiltrados.length} encontrados
          </Badge>
          {totalPages > 1 && (
            <Badge variant="secondary" className="text-xs whitespace-nowrap">
              Pág. {currentPage}/{totalPages}
            </Badge>
          )}
        </div>

        {/* Resumen de selección */}
        {seleccion.cantidad_cdps > 0 && (
          <Card className="bg-green-50 dark:bg-green-950/20 border-green-200 dark:border-green-800/50 transition-colors">
            <CardContent className="pt-4">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                <div>
                  <Label className="text-green-700 dark:text-green-400">CDPs Seleccionados</Label>
                  <div className="font-semibold text-green-800 dark:text-green-300">{seleccion.cantidad_cdps}</div>
                </div>
                <div>
                  <Label className="text-green-700 dark:text-green-400">Valor Total CDPs</Label>
                  <div className="font-semibold text-green-800 dark:text-green-300">{formatCurrency(seleccion.valor_total_cdps)}</div>
                </div>
                <div>
                  <Label className="text-green-700 dark:text-green-400">Valor Utilizado</Label>
                  <div className="font-semibold text-green-800 dark:text-green-300">{formatCurrency(seleccion.valor_total_utilizado)}</div>
                </div>
                <div>
                  <Label className="text-green-700 dark:text-green-400">Valor a Liberar</Label>
                  <div className="font-semibold text-green-800 dark:text-green-300">{formatCurrency(seleccion.valor_total_liberado)}</div>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Error de carga */}
        {error && (
          <div className="flex items-center gap-2 p-3 rounded-md bg-red-50 dark:bg-red-950/20 text-red-700 dark:text-red-400 transition-colors">
            <AlertCircle className="h-4 w-4" />
            <span className="text-sm">{error}</span>
          </div>
        )}

        {/* Validaciones */}
        {getMensajeValidacion() && (
          <div className={`flex items-center gap-2 p-3 rounded-md transition-colors ${
            hayErrores() ? 'bg-red-50 dark:bg-red-950/20 text-red-700 dark:text-red-400' : 'bg-yellow-50 dark:bg-yellow-950/20 text-yellow-700 dark:text-yellow-400'
          }`}>
            <AlertCircle className="h-4 w-4" />
            <span className="text-sm">{getMensajeValidacion()}</span>
          </div>
        )}

        {/* Tabla de CDPs - Estilos estándar CLAUDE.md */}
        <div className="border border-pres-border rounded-lg overflow-hidden transition-colors">
          <div className="overflow-x-auto">
            <table className="w-full text-sm border-collapse">
            <thead className="bg-pres-bg-inset border-b border-pres-border sticky top-0 z-10 transition-colors">
              <tr>
                <th className="px-1.5 py-0.5 text-center text-[11px] font-medium text-pres-text-secondary w-12">Sel.</th>
                <th className="px-1.5 py-0.5 text-left text-[11px] font-medium text-pres-text-secondary w-28">Número CDP</th>
                <th className="px-1.5 py-0.5 text-center text-[11px] font-medium text-pres-text-secondary w-20">Fecha</th>
                <th className="px-1.5 py-0.5 text-left text-[11px] font-medium text-pres-text-secondary w-64">Rubros</th>
                <th className="px-1.5 py-0.5 text-right text-[11px] font-medium text-pres-text-secondary w-32">Valor Original</th>
                <th className="px-1.5 py-0.5 text-right text-[11px] font-medium text-pres-text-secondary w-44">Valor a Utilizar</th>
                <th className="px-1.5 py-0.5 text-center text-[11px] font-medium text-pres-text-secondary w-16">% Uso</th>
                <th className="px-1.5 py-0.5 text-left text-[11px] font-medium text-pres-text-secondary">Objeto</th>
              </tr>
            </thead>
            <tbody className="bg-pres-bg-card transition-colors">
              {cdpsPaginados.map((cdp) => {
                const isSelected = isCDPSeleccionado(cdp.id)
                const cdpData = getCDPSeleccionado(cdp.id)
                const tieneMultiplesRubros = cdp.rubros && cdp.rubros.length > 1
                
                return (
                  <tr 
                    key={cdp.id} 
                    className={`border-b border-pres-border hover:bg-pres-bg-inset transition-colors ${isSelected ? 'bg-blue-50 dark:bg-blue-950/20 hover:bg-blue-100 dark:hover:bg-blue-950/30' : ''}`}
                  >
                    <td className="px-1.5 py-0.5 text-center text-[11px]">
                      <Checkbox
                        checked={isSelected}
                        onCheckedChange={(checked) => handleCDPToggle(cdp, checked as boolean)}
                      />
                    </td>
                    <td className="px-1.5 py-0.5 text-left text-[11px] font-mono">
                      <div className="flex items-center gap-1">
                        {cdp.numero_cdp}
                        {isSelected && <CheckCircle className="h-3 w-3 text-green-600" />}
                      </div>
                    </td>
                    <td className="px-1.5 py-0.5 text-center text-[11px]">
                      {formatISODate(cdp.fecha_expedicion) || 'N/A'}
                    </td>
                    <td className="px-1.5 py-0.5 text-left text-[11px]">
                      {/* Mostrar rubros: comprimido si no está seleccionado, expandido si lo está */}
                      {cdp.rubros && cdp.rubros.length > 0 ? (
                        isSelected ? (
                          // Vista expandida cuando está seleccionado
                          <div className="space-y-1">
                            {cdp.rubros.map((rubro, idx) => (
                              <div key={idx} className="flex items-start gap-1">
                                <div className="flex-1">
                                  <div className="font-mono text-[10px]">{rubro.rubro_codigo_completo}</div>
                                  <div className="text-pres-text-muted truncate max-w-32 text-[10px]">{rubro.rubro_nombre}</div>
                                </div>
                                <div className="text-right text-[10px] text-pres-text-secondary whitespace-nowrap">
                                  {formatCurrency(rubro.valor_asignado)}
                                  <span className="text-pres-text-muted ml-1">({rubro.porcentaje.toFixed(1)}%)</span>
                                </div>
                              </div>
                            ))}
                            {tieneMultiplesRubros && (
                              <Badge variant="secondary" className="text-[9px] px-1 py-0">
                                {cdp.rubros.length} rubros
                              </Badge>
                            )}
                          </div>
                        ) : (
                          // Vista comprimida cuando NO está seleccionado
                          <div>
                            <div className="font-mono text-[10px]">{cdp.rubros[0].rubro_codigo_completo}</div>
                            <div className="text-pres-text-muted truncate max-w-32 text-[10px]">{cdp.rubros[0].rubro_nombre}</div>
                            {tieneMultiplesRubros && (
                              <Badge variant="secondary" className="text-[9px] px-1 py-0 mt-0.5">
                                +{cdp.rubros.length - 1} más
                              </Badge>
                            )}
                          </div>
                        )
                      ) : (
                        // Fallback al primer rubro (compatibilidad)
                        <div>
                          <div className="font-mono text-[10px]">{cdp.rubro_codigo_completo || 'N/A'}</div>
                          <div className="text-pres-text-muted truncate max-w-32 text-[10px]">{cdp.rubro_presupuestal_nombre || 'Sin rubro'}</div>
                        </div>
                      )}
                    </td>
                    <td className="px-1.5 py-0.5 text-right text-[11px]">
                      {formatCurrency(cdp.valor_solicitado)}
                    </td>
                    <td className="px-1.5 py-0.5 text-right text-[11px]">
                      {isSelected && cdpData ? (
                        <div className="space-y-1.5">
                          {/* Inputs editables para cada rubro */}
                          {cdpData.rubros_editados && cdpData.rubros_editados.length > 0 ? (
                            cdpData.rubros_editados.map((rubro, idx) => {
                              const fueModificado = rubro.valor_editado !== rubro.valor_original
                              return (
                                <div key={idx} className="flex items-center gap-1">
                                  <div className="flex-1">
                                    <div className="text-[9px] text-pres-text-muted mb-0.5">{rubro.rubro_codigo_completo}</div>
                                    <Input
                                      type="number"
                                      value={rubro.valor_editado}
                                      onChange={(e) => handleValorRubroChange(
                                        cdp.id.toString(), 
                                        rubro.rubro_id,
                                        parseFloat(e.target.value) || 0
                                      )}
                                      className={`w-full h-5 text-[10px] px-1.5 ${fueModificado ? 'border-orange-400 dark:border-orange-500 bg-orange-50 dark:bg-orange-950/20' : ''}`}
                                      max={cdp.valor_solicitado}
                                      min={0}
                                      step="any"
                                    />
                                  </div>
                                  {fueModificado && (
                                    <span className="text-[9px] text-orange-600 dark:text-orange-400" title="Valor modificado">✏️</span>
                                  )}
                                </div>
                              )
                            })
                          ) : (
                            // Fallback: input único para el valor total
                            <Input
                              type="number"
                              value={cdpData.valor_utilizado}
                              onChange={(e) => handleValorUtilizadoChange(
                                cdp.id.toString(), 
                                parseFloat(e.target.value) || 0
                              )}
                              className="w-full h-5 text-[10px] px-1.5"
                              max={cdp.valor_solicitado}
                              min={0}
                              step="any"
                            />
                          )}
                          
                          {/* Total y diferencia */}
                          <div className="pt-1 border-t border-pres-border">
                            <div className="text-[10px] font-semibold text-pres-text-secondary">
                              Total: {formatCurrency(cdpData.valor_utilizado)}
                            </div>
                            {cdpData.valor_liberado > 0 && (
                              <div className="text-[10px] text-orange-600 dark:text-orange-400">
                                A liberar: {formatCurrency(cdpData.valor_liberado)}
                              </div>
                            )}
                          </div>
                        </div>
                      ) : (
                        <span className="text-pres-text-muted">-</span>
                      )}
                    </td>
                    <td className="px-1.5 py-0.5 text-center text-[11px]">
                      {isSelected && cdpData ? (
                        <Badge variant={cdpData.porcentaje_utilizacion === 100 ? 'default' : 'secondary'}>
                          {cdpData.porcentaje_utilizacion.toFixed(1)}%
                        </Badge>
                      ) : (
                        <span className="text-pres-text-muted">-</span>
                      )}
                    </td>
                    <td className="px-1.5 py-0.5 text-left text-[11px]">
                      <div className="truncate max-w-48" title={cdp.objeto_gasto}>
                        {cdp.objeto_gasto}
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
          </div>
        </div>

        {/* Paginación mejorada */}
        {totalPages > 1 && (
          <div className="flex flex-col sm:flex-row items-center justify-between gap-3 border-t border-pres-border pt-3">
            <div className="text-sm text-pres-text-secondary order-2 sm:order-1">
              Mostrando <span className="font-medium">{startIndex + 1}</span> a{' '}
              <span className="font-medium">{Math.min(endIndex, cdpsFiltrados.length)}</span> de{' '}
              <span className="font-medium">{cdpsFiltrados.length}</span> CDPs
              {seleccion.cantidad_cdps > 0 && (
                <span className="ml-2 text-green-600 dark:text-green-400">
                  ({seleccion.cantidad_cdps} seleccionado{seleccion.cantidad_cdps !== 1 ? 's' : ''})
                </span>
              )}
            </div>
            <div className="flex gap-2 order-1 sm:order-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setCurrentPage(1)}
                disabled={currentPage === 1}
                className="h-8 hidden sm:flex"
                title="Primera página"
              >
                Primera
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                disabled={currentPage === 1}
                className="h-8"
                title="Página anterior"
              >
                <ChevronLeft className="h-4 w-4 sm:mr-1" />
                <span className="hidden sm:inline">Anterior</span>
              </Button>
              <div className="flex items-center gap-1">
                {Array.from({ length: totalPages }, (_, i) => i + 1)
                  .filter(page => {
                    // Mostrar primera, última, actual y adyacentes
                    if (totalPages <= 7) return true // Mostrar todas si son pocas
                    return page === 1 || 
                           page === totalPages || 
                           Math.abs(page - currentPage) <= 1
                  })
                  .map((page, idx, arr) => (
                    <React.Fragment key={page}>
                      {idx > 0 && arr[idx - 1] !== page - 1 && (
                        <span className="px-2 text-pres-text-muted text-sm">...</span>
                      )}
                      <Button
                        variant={currentPage === page ? "default" : "outline"}
                        size="sm"
                        onClick={() => setCurrentPage(page)}
                        className="h-8 w-8 p-0"
                        title={`Ir a página ${page}`}
                      >
                        {page}
                      </Button>
                    </React.Fragment>
                  ))}
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                disabled={currentPage >= totalPages}
                className="h-8"
                title="Página siguiente"
              >
                <span className="hidden sm:inline">Siguiente</span>
                <ChevronRight className="h-4 w-4 sm:ml-1" />
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setCurrentPage(totalPages)}
                disabled={currentPage >= totalPages}
                className="h-8 hidden sm:flex"
                title="Última página"
              >
                Última
              </Button>
            </div>
          </div>
        )}

        {cdpsFiltrados.length === 0 && !loading && (
          <div className="text-center py-8 text-pres-text-secondary">
            <FileCheck className="h-12 w-12 mx-auto mb-2 text-pres-text-muted" />
            <p>No se encontraron CDPs en estado ELABORADO disponibles</p>
            <p className="text-xs">
              {searchTerm 
                ? 'Intente con otros términos de búsqueda' 
                : 'Verifique que existan CDPs en estado ELABORADO para esta vigencia. Los CDPs deben estar elaborados antes de poder crear un RP.'}
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

export default MultiCDPSelection