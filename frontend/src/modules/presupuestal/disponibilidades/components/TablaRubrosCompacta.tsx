import React, { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Plus, Trash2, Loader2 } from 'lucide-react'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import RubroPresupuestalSelector from './RubroPresupuestalSelector'
import { DisponibilidadService } from '../services/disponibilidadService'
import type { VerificacionDisponibilidad } from '../services/disponibilidadService'
import { FuenteFinanciacionCDP, FUENTE_FINANCIACION_LABELS } from '../types/cdp.types'
import { obtenerCentrosCostosPorEntidad } from '../constants/centrosCostos'
import { useAuth } from '@/modules/autenticacion'
import { TipoEmpresa } from '../../shared/types/presupuestal.types'
import { useCentrosCostoCatalogo } from '@/modules/configuracion/hooks/useCentrosCostos'
import { BADGE_COLOR_CENTRO, NOMBRE_CENTRO } from '@/modules/configuracion/types/centrosCostos.types'
import type { CodigoCentroCosto } from '@/modules/configuracion/types/centrosCostos.types'
import { logger } from '@/utils/logger'

interface LineaRubro {
  rubro_id: number
  valor: number
  fuente_financiacion?: FuenteFinanciacionCDP
  centro_costos?: string
}

interface TablaRubrosCompactaProps {
  lineas: LineaRubro[]
  onLineasChange: (lineas: LineaRubro[]) => void
  errors?: Record<string, string>
  onSumaChange?: (suma: number) => void
  onDisponibilidadChange?: (disponible: boolean, mensaje: string) => void
  esEdicion?: boolean // Si es true, oculta las columnas de saldo
}

const TablaRubrosCompacta: React.FC<TablaRubrosCompactaProps> = ({
  lineas,
  onLineasChange,
  errors = {},
  onSumaChange,
  onDisponibilidadChange,
  esEdicion = false
}) => {
  const { user } = useAuth()
  const [verificaciones, setVerificaciones] = useState<Record<number, { 
    disponible: boolean
    verificando: boolean
    saldo_actual?: number
    saldo_final?: number
  }>>({})

  // Obtener centros de costos según tipo de entidad
  // Detecta: EICE, Personería, Concejo Municipal, o Alcaldía/Pública
  const tipoEntidad = React.useMemo(() => {
    const nombreEmpresa = user?.empresa?.nombre?.toLowerCase() || ''
    const tipoEmpresa = user?.empresa?.tipo
    
    // EICE - Empresa Industrial y Comercial del Estado
    if (tipoEmpresa === TipoEmpresa.EICE) return 'EICE' as const
    
    // Personería Municipal
    if (nombreEmpresa.includes('personería') || nombreEmpresa.includes('personeria')) {
      return 'PERSONERIA' as const
    }
    
    // Concejo Municipal
    if (nombreEmpresa.includes('concejo')) {
      return 'CONCEJO' as const
    }
    
    // Alcaldía o cualquier otra entidad pública
    return 'ALCALDIA' as const
  }, [user?.empresa?.tipo, user?.empresa?.nombre])

  const centrosCostos = React.useMemo(() => obtenerCentrosCostosPorEntidad(tipoEntidad), [tipoEntidad])

  // Para EICE: cargar centros de costo desde la DB (configuracion app)
  const { data: centrosCostoCatalogo, isLoading: loadingCatalogo } = useCentrosCostoCatalogo(
    tipoEntidad === 'EICE' ? 'EICE' : 'PUBLICA'
  )

  // Si no hay líneas, inicializar con una línea vacía (MEMOIZADO para evitar loops)
  // Maneja tanto undefined como array vacío
  const lineasMostrar = React.useMemo(() =>
    (!lineas || lineas.length === 0)
      ? [{ rubro_id: 0, valor: 0, fuente_financiacion: undefined, centro_costos: '' }]
      : lineas,
    [lineas]
  )

  const agregarLinea = () => {
    // Solo permitir agregar si todas las líneas actuales tienen rubro válido
    const lineasArray = lineas || []
    const rubrosInvalidos = lineasArray.some(l => !l.rubro_id || l.rubro_id === 0)
    if (rubrosInvalidos) {
      alert('Debes seleccionar un rubro válido en todas las líneas antes de agregar otra.');
      return;
    }
    const nuevasLineas = [...lineasArray, { rubro_id: 0, valor: 0, fuente_financiacion: undefined, centro_costos: '' }]
    onLineasChange(nuevasLineas)
  }

  const eliminarLinea = (index: number) => {
    const lineasArray = lineas || []
    if (lineasArray.length <= 1) return // No eliminar la única línea
    const nuevasLineas = lineasArray.filter((_, i) => i !== index)
    onLineasChange(nuevasLineas)
  }

  const actualizarLinea = (index: number, campo: keyof LineaRubro, valor: unknown) => {
    const lineasArray = lineas || []
    // Si no hay líneas reales aún, crear la primera línea a partir del placeholder
    if (lineasArray.length === 0) {
      // Solo permitir crear si el valor es válido
      if (campo === 'rubro_id' && (!valor || valor === 0)) {
        alert('Debes seleccionar un rubro válido.');
        return;
      }
      const base: LineaRubro = { rubro_id: 0, valor: 0, fuente_financiacion: undefined, centro_costos: '' }
      const nueva = { ...base, [campo]: valor } as LineaRubro
      onLineasChange([nueva])
      return
    }

    const nuevasLineas = lineasArray.map((linea, i) => {
      if (i === index) {
        const lineaActualizada = { ...linea, [campo]: valor }
        return lineaActualizada
      }
      return linea
    })
    onLineasChange(nuevasLineas)
  }

  // Memoizar las líneas para verificación (solo rubro_id y valor) para dependencias estables
  const lineasParaVerificar = React.useMemo(() =>
    lineasMostrar.map(l => ({ rubro_id: l.rubro_id, valor: l.valor })),
    [lineasMostrar]
  )

  // Verificar disponibilidad con debounce para evitar ciclos infinitos
  useEffect(() => {
    // Debounce para evitar demasiadas peticiones
    const debounceTimer = setTimeout(() => {
      const verificar = async () => {
        const nuevasVerificaciones: Record<number, { disponible: boolean; verificando: boolean }> = {}
        let hayErroresDisponibilidad = false
        let mensajeError = ''

        for (let i = 0; i < lineasMostrar.length; i++) {
          const linea = lineasMostrar[i]
          if (linea.rubro_id && linea.valor > 0) {
            nuevasVerificaciones[i] = { disponible: false, verificando: true }

            try {
              const verificacion = await DisponibilidadService.verificarDisponibilidadCDP(
                linea.rubro_id,
                linea.valor
              )
              nuevasVerificaciones[i] = {
                disponible: verificacion.verificacion.disponible,
                verificando: false,
                saldo_actual: verificacion.rubro.disponible,
                saldo_final: verificacion.rubro.disponible - linea.valor
              }

              // Si no está disponible, marcar error y guardar mensaje
              if (!verificacion.verificacion.disponible) {
                hayErroresDisponibilidad = true
                if (!mensajeError) {
                  mensajeError = verificacion.verificacion.mensaje
                }
              }
            } catch {
              nuevasVerificaciones[i] = { disponible: false, verificando: false }
              hayErroresDisponibilidad = true
              if (!mensajeError) {
                mensajeError = 'Error al verificar disponibilidad presupuestal'
              }
            }
          }
        }

        setVerificaciones(nuevasVerificaciones)

        // Notificar al formulario principal sobre el estado de disponibilidad
        if (onDisponibilidadChange) {
          onDisponibilidadChange(!hayErroresDisponibilidad, mensajeError)
        }
      }

      verificar()
    }, 500) // Debounce de 500ms

    return () => clearTimeout(debounceTimer)
  }, [lineasParaVerificar, onDisponibilidadChange]) // Dependencia estable memoizada

  const formatCurrency = (value: number): string => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2
    }).format(value)
  }

  // Redondear a 2 decimales para evitar errores de precisión de punto flotante
  // que causan rechazo del backend (DecimalField solo acepta 2 decimales)
  // IMPORTANTE: Number(linea.valor) convierte strings del backend a números antes de sumar
  const sumaLineas = Number(
    lineasMostrar.reduce((acc, linea) => acc + (Number(linea.valor) || 0), 0).toFixed(2)
  )

  // Totales por centro de costo (solo relevante para EICE)
  const totalesPorCentro = React.useMemo(() => {
    if (tipoEntidad !== 'EICE') return {}
    const map: Record<string, number> = {}
    lineasMostrar.forEach((linea) => {
      if (linea.centro_costos && linea.valor > 0) {
        map[linea.centro_costos] = (map[linea.centro_costos] || 0) + Number(linea.valor)
      }
    })
    return map
  }, [lineasMostrar, tipoEntidad])

  const lineasEICESinCentro = tipoEntidad === 'EICE'
    ? lineasMostrar.filter(l => l.rubro_id > 0 && (!l.centro_costos || l.centro_costos === ''))
    : []

  // Notificar al componente padre sobre la suma cuando cambie
  useEffect(() => {
    if (onSumaChange) {
      onSumaChange(sumaLineas)
    }
  }, [sumaLineas, onSumaChange])

  return (
    <div className="space-y-1.5">
      {/* Tabla compacta */}
      <div className="border border-slate-200 dark:border-slate-700 rounded shadow-sm transition-colors">
        <table className="w-full text-[11px]">
          <thead>
            <tr className="bg-slate-100 dark:bg-slate-800 border-b border-slate-200 dark:border-slate-700 transition-colors">
              <th className="px-2 py-0.5 text-left font-medium text-slate-700 dark:text-slate-300 w-8 transition-colors">#</th>
              <th className="px-2 py-0.5 text-left font-medium text-slate-700 dark:text-slate-300 min-w-[200px] transition-colors">Rubro *</th>
              <th className="px-2 py-0.5 text-center font-medium text-slate-700 dark:text-slate-300 w-40 transition-colors">Valor *</th>
              <th className="px-2 py-0.5 text-center font-medium text-slate-700 dark:text-slate-300 w-36 transition-colors">Fuente de Financiación *</th>
              <th className="px-2 py-0.5 text-center font-medium text-slate-700 dark:text-slate-300 w-32 transition-colors">Centro de Costos *</th>
              {!esEdicion && <th className="px-2 py-0.5 text-right font-medium text-slate-700 dark:text-slate-300 w-32 transition-colors">Saldo Actual</th>}
              {!esEdicion && <th className="px-2 py-0.5 text-right font-medium text-slate-700 dark:text-slate-300 w-32 transition-colors">Saldo Final</th>}
              <th className="px-2 py-0.5 text-center font-medium text-slate-700 dark:text-slate-300 w-16 transition-colors">+</th>
              <th className="px-2 py-0.5 text-center font-medium text-slate-700 dark:text-slate-300 w-20 transition-colors">Estado</th>
              <th className="px-2 py-0.5 text-center font-medium text-slate-700 dark:text-slate-300 w-12 transition-colors">Acc</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800 transition-colors">
            {lineasMostrar.map((linea, index) => (
              <tr key={index} className="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors">
                {/* Número */}
                <td className="px-2 py-0.5 text-center text-slate-500 dark:text-slate-400 align-top transition-colors">
                  {index + 1}
                </td>

                {/* Selector de rubro - Con expansión vertical */}
                <td className="px-2 py-0.5 align-top">
                  <div className="min-w-[200px] max-w-[300px]">
                    <RubroPresupuestalSelector
                      value={linea.rubro_id ?? undefined}
                      onValueChange={(rubroId) => actualizarLinea(index, 'rubro_id', rubroId || 0)}
                      placeholder="Seleccionar rubro..."
                      mostrarSaldo={false}
                      error={undefined}
                    />
                  </div>
                </td>

                {/* Valor */}
                <td className="px-2 py-0.5 align-top">
                  <Input
                    type="number"
                    min="0"
                    step="0.01"
                    value={linea.valor ?? ''}
                    onChange={(e) => actualizarLinea(index, 'valor', parseFloat(e.target.value) || 0)}
                    className="h-7 text-xs text-right w-full font-mono bg-white dark:bg-slate-800 border-slate-300 dark:border-slate-600 hover:border-slate-400 dark:hover:border-slate-500 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all"
                    placeholder="0.00"
                  />
                </td>

                {/* Fuente de Financiación */}
                <td className="px-2 py-0.5 align-top">
                  <Select
                    value={linea.fuente_financiacion || "__no_selection__"}
                    onValueChange={(value) => {
                      logger.debug('💰 Seleccionando fuente de financiación:', value)
                      actualizarLinea(index, 'fuente_financiacion', value === "__no_selection__" ? undefined : value as FuenteFinanciacionCDP)
                    }}
                    required
                  >
                    <SelectTrigger className="h-7 text-xs bg-white dark:bg-slate-800 border-slate-300 dark:border-slate-600 hover:border-slate-400 dark:hover:border-slate-500 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all">
                      <SelectValue placeholder="Seleccionar fuente..." />
                    </SelectTrigger>
                    <SelectContent className="bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700 shadow-lg">
                      <SelectItem value="__no_selection__" className="text-xs text-slate-400 dark:text-slate-500">
                        Seleccione fuente...
                      </SelectItem>
                      {Object.values(FuenteFinanciacionCDP).map(fuente => (
                        <SelectItem key={fuente} value={fuente} className="text-xs text-slate-900 dark:text-white">
                          {FUENTE_FINANCIACION_LABELS[fuente]}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </td>

                {/* Centro de Costos */}
                <td className="px-2 py-1 align-top">
                  {tipoEntidad === 'EICE' ? (
                    // EICE: opciones desde la DB con badges de colores
                    <Select
                      value={linea.centro_costos || '__no_selection__'}
                      onValueChange={(value) =>
                        actualizarLinea(index, 'centro_costos', value === '__no_selection__' ? '' : value)
                      }
                      required
                    >
                      <SelectTrigger
                        className={`h-7 text-xs bg-white dark:bg-slate-800 border-slate-300 dark:border-slate-600 hover:border-slate-400 dark:hover:border-slate-500 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all ${
                          !linea.centro_costos ? 'border-amber-400 dark:border-amber-600' : ''
                        }`}
                      >
                        {linea.centro_costos ? (
                          <span className="flex items-center gap-1">
                            <span
                              className={`inline-flex items-center px-1 py-0 rounded text-[10px] font-semibold ${
                                BADGE_COLOR_CENTRO[linea.centro_costos as CodigoCentroCosto] ||
                                'bg-slate-100 text-slate-700'
                              }`}
                            >
                              {linea.centro_costos}
                            </span>
                            <span className="truncate">
                              {NOMBRE_CENTRO[linea.centro_costos as CodigoCentroCosto] || linea.centro_costos}
                            </span>
                          </span>
                        ) : (
                          <SelectValue placeholder={loadingCatalogo ? 'Cargando...' : 'Centro...'} />
                        )}
                      </SelectTrigger>
                      <SelectContent className="bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700 shadow-lg">
                        <SelectItem value="__no_selection__" className="text-xs text-slate-400 dark:text-slate-500">
                          Seleccione centro...
                        </SelectItem>
                        {(centrosCostoCatalogo ?? []).map((centro) => (
                          <SelectItem key={centro.codigo} value={centro.codigo} className="text-xs">
                            <div className="flex items-center gap-2">
                              <span
                                className={`inline-flex items-center px-1.5 py-0 rounded text-[10px] font-bold ${
                                  BADGE_COLOR_CENTRO[centro.codigo as CodigoCentroCosto] ||
                                  'bg-slate-100 text-slate-700'
                                }`}
                              >
                                {centro.codigo}
                              </span>
                              <span className="text-slate-700 dark:text-slate-200">
                                {NOMBRE_CENTRO[centro.codigo as CodigoCentroCosto] || centro.nombre}
                              </span>
                            </div>
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  ) : (
                    // No-EICE (Alcaldía, Personería, Concejo): opciones estáticas
                    <Select
                      value={linea.centro_costos || '__no_selection__'}
                      onValueChange={(value) =>
                        actualizarLinea(index, 'centro_costos', value === '__no_selection__' ? '' : value)
                      }
                      required
                    >
                      <SelectTrigger className="h-7 text-xs bg-white dark:bg-slate-800 border-slate-300 dark:border-slate-600 hover:border-slate-400 dark:hover:border-slate-500 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all">
                        <SelectValue placeholder="Seleccionar centro..." />
                      </SelectTrigger>
                      <SelectContent className="bg-white dark:bg-slate-800 border-slate-200 dark:border-slate-700 shadow-lg">
                        <SelectItem value="__no_selection__" className="text-xs text-slate-400 dark:text-slate-500">
                          Seleccione centro...
                        </SelectItem>
                        {centrosCostos.map((centro) => (
                          <SelectItem key={centro} value={centro} className="text-xs text-slate-900 dark:text-white">
                            {centro}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                </td>

                {/* Saldo Actual */}
                {!esEdicion && (
                  <td className="px-2 py-0.5 text-right align-top">
                    {verificaciones[index]?.verificando ? (
                      <Loader2 className="h-4 w-4 animate-spin text-slate-400 dark:text-slate-500 ml-auto transition-colors" />
                    ) : verificaciones[index]?.saldo_actual !== undefined ? (
                      <span className="text-xs font-mono text-blue-600 dark:text-blue-400 transition-colors">
                        {formatCurrency(verificaciones[index].saldo_actual!)}
                      </span>
                    ) : linea.rubro_id && linea.valor > 0 ? (
                      <span className="text-xs text-slate-400 dark:text-slate-500 transition-colors">Calculando...</span>
                    ) : (
                      <span className="text-xs text-slate-300 dark:text-slate-600 transition-colors">-</span>
                    )}
                  </td>
                )}

                {/* Saldo Final */}
                {!esEdicion && (
                  <td className="px-2 py-0.5 text-right align-top">
                    {verificaciones[index]?.verificando ? (
                      <Loader2 className="h-4 w-4 animate-spin text-slate-400 dark:text-slate-500 ml-auto transition-colors" />
                    ) : verificaciones[index]?.saldo_final !== undefined ? (
                      <span className={`text-xs font-mono font-semibold transition-colors ${
                        verificaciones[index].saldo_final! >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'
                      }`}>
                        {formatCurrency(verificaciones[index].saldo_final!)}
                      </span>
                    ) : linea.rubro_id && linea.valor > 0 ? (
                      <span className="text-xs text-slate-400 dark:text-slate-500 transition-colors">Calculando...</span>
                    ) : (
                      <span className="text-xs text-slate-300 dark:text-slate-600 transition-colors">-</span>
                    )}
                  </td>
                )}

                {/* Botón agregar */}
                <td className="px-2 py-0.5 text-center">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={agregarLinea}
                    className="h-7 w-7 p-0 rounded-full bg-green-500 text-white hover:bg-green-600 hover:text-white"
                    title="Agregar línea"
                  >
                    <Plus className="h-3 w-3" />
                  </Button>
                </td>

                {/* Estado */}
                <td className="px-2 py-0.5 text-center">
                  {linea.rubro_id && linea.valor > 0 ? (
                    verificaciones[index]?.verificando ? (
                      <Loader2 className="h-4 w-4 animate-spin text-slate-400 dark:text-slate-500 mx-auto transition-colors" />
                    ) : verificaciones[index] ? (
                      <div className={`h-6 w-6 rounded-full flex items-center justify-center mx-auto transition-colors ${
                        verificaciones[index].disponible
                          ? 'bg-green-500 dark:bg-green-600 text-white'
                          : 'bg-red-500 dark:bg-red-600 text-white'
                      }`}>
                        {verificaciones[index].disponible ? '✓' : '⚠'}
                      </div>
                    ) : null
                  ) : null}
                </td>

                {/* Eliminar */}
                <td className="px-2 py-1 text-center align-top">
                  {lineasMostrar.length > 1 && (
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => eliminarLinea(index)}
                      className="h-7 w-7 p-0 rounded text-red-600 hover:text-red-700 hover:bg-red-50 border border-red-300"
                      title="Eliminar línea"
                    >
                      <Trash2 className="h-3 w-3" />
                    </Button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Resumen como en la imagen CDP */}
      <div className="flex justify-between items-center px-2 py-1.5 bg-slate-50 dark:bg-slate-800/50 rounded text-[11px] border-t border-slate-200 dark:border-slate-700 transition-colors">
        <div className="flex gap-6">
          <span className="text-slate-600 dark:text-slate-400 transition-colors">Líneas: <strong className="text-slate-800 dark:text-slate-200 transition-colors">{lineasMostrar.length}</strong></span>
          <span className="text-slate-600 dark:text-slate-400 transition-colors">Suma: <strong className="text-blue-600 dark:text-blue-400 transition-colors">{formatCurrency(sumaLineas)}</strong></span>
          <span className="text-slate-600 dark:text-slate-400 transition-colors">Certificado: <strong className="text-green-600 dark:text-green-400 transition-colors">{formatCurrency(sumaLineas)}</strong></span>
        </div>

        {/* Indicador de disponibilidad */}
        <div className="flex items-center gap-2">
          {Object.values(verificaciones).some(v => !v.disponible && !v.verificando) && (
            <div className="flex items-center gap-1 text-red-600 dark:text-red-400 transition-colors">
              <div className="w-2 h-2 bg-red-500 dark:bg-red-600 rounded-full transition-colors"></div>
              <span className="text-[10px] font-medium">Sin disponibilidad</span>
            </div>
          )}
          {Object.values(verificaciones).some(v => v.verificando) && (
            <div className="flex items-center gap-1 text-slate-500 dark:text-slate-400 transition-colors">
              <div className="w-2 h-2 bg-slate-400 dark:bg-slate-500 rounded-full animate-pulse transition-colors"></div>
              <span className="text-[10px]">Verificando...</span>
            </div>
          )}
          {Object.values(verificaciones).length > 0 && Object.values(verificaciones).every(v => v.disponible && !v.verificando) && (
            <div className="flex items-center gap-1 text-green-600 dark:text-green-400 transition-colors">
              <div className="w-2 h-2 bg-green-500 dark:bg-green-600 rounded-full transition-colors"></div>
              <span className="text-[10px] font-medium">Disponible</span>
            </div>
          )}
        </div>
      </div>

      {/* Alerta EICE: líneas sin centro de costo */}
      {lineasEICESinCentro.length > 0 && (
        <div className="flex items-center gap-2 px-2 py-1 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded text-[11px] text-amber-700 dark:text-amber-300">
          <span>⚠️</span>
          <span>{lineasEICESinCentro.length} línea(s) sin centro de costo asignado — requerido para EICE</span>
        </div>
      )}

      {/* Distribución por centro de costo (solo EICE) */}
      {tipoEntidad === 'EICE' && Object.keys(totalesPorCentro).length > 0 && (
        <div className="px-2 py-1.5 bg-slate-50 dark:bg-slate-800/40 rounded border border-slate-200 dark:border-slate-700 text-[11px]">
          <div className="flex flex-wrap items-center gap-3">
            <span className="text-slate-500 dark:text-slate-400 font-medium">Distribución:</span>
            {Object.entries(totalesPorCentro).map(([codigo, total]) => (
              <div key={codigo} className="flex items-center gap-1">
                <span
                  className={`inline-flex items-center px-1.5 py-0 rounded text-[10px] font-bold ${
                    BADGE_COLOR_CENTRO[codigo as CodigoCentroCosto] || 'bg-slate-100 text-slate-700'
                  }`}
                >
                  {codigo}
                </span>
                <span className="font-mono font-medium text-slate-700 dark:text-slate-200">
                  {formatCurrency(total)}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Error de rubro no seleccionado */}
      {lineasMostrar.some(l => !l.rubro_id || l.rubro_id === 0) && (
        <p className="text-xs text-red-700 dark:text-red-400 px-2 transition-colors">⚠️ Debes seleccionar un rubro válido en todas las líneas antes de guardar.</p>
      )}
      {/* Error */}
      {errors.detalles && (
        <p className="text-xs text-red-700 dark:text-red-400 px-2 transition-colors">⚠️ {errors.detalles}</p>
      )}
    </div>
  )
}

export default TablaRubrosCompacta
