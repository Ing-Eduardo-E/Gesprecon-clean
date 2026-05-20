/**
 * Tabla compacta para mostrar aprobaciones presupuestales
 * CUMPLE REGLAS CLAUDE.md: Tabla estándar, formateo moneda colombiano, <400 líneas
 */

import { useState, useEffect, useCallback } from 'react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { RefreshCw, Eye, Shield, ShieldOff, Calendar, User, FileText } from 'lucide-react'

import type { AprobacionPresupuestal } from '../../shared/types/aprobaciones.types'
import { ESTADOS_APROBACION } from '../../shared/types/aprobaciones.types'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import { AprobacionesPresupuestalesService } from '../services/aprobacionesService'
import { logger } from '@/utils/logger'

interface TablaAprobacionesProps {
  vigenciaActual: number | null
  onSeleccionar?: (aprobacion: AprobacionPresupuestal) => void
}

export default function TablaAprobaciones({ vigenciaActual, onSeleccionar }: TablaAprobacionesProps) {
  const [aprobaciones, setAprobaciones] = useState<AprobacionPresupuestal[]>([])
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const cargarAprobaciones = useCallback(async () => {
    try {
      setCargando(true)
      setError(null)
      const response = await AprobacionesPresupuestalesService.obtenerAprobaciones(1, 50, {
        vigencia_fiscal: vigenciaActual || undefined
      })
      setAprobaciones(response.results)
    } catch (err) {
      setError('Error al cargar las aprobaciones')
      logger.error('Error cargando aprobaciones:', err)
    } finally {
      setCargando(false)
    }
  }, [vigenciaActual])

  useEffect(() => {
    if (vigenciaActual) {
      cargarAprobaciones()
    }
  }, [vigenciaActual, cargarAprobaciones])

  const obtenerColorTipo = (tipo: string): string => {
    return tipo === TipoPresupuesto.INGRESO
      ? 'bg-green-100 text-green-800'
      : 'bg-red-100 text-red-800'
  }

  const obtenerColorEstado = (estado: string): string => {
    return estado === ESTADOS_APROBACION.APROBADO
      ? 'bg-blue-100 text-blue-800'
      : 'bg-yellow-100 text-yellow-800'
  }

  const formatearFecha = (fecha: string): string => {
    return new Date(fecha).toLocaleDateString('es-CO', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <Card>
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-sm">Historial de Aprobaciones</CardTitle>
            <CardDescription className="text-xs">
              Registro de aprobaciones para vigencia {vigenciaActual || 'actual'}
            </CardDescription>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={cargarAprobaciones}
            disabled={cargando}
            className="h-8 gap-1"
          >
            <RefreshCw className={`h-3 w-3 ${cargando ? 'animate-spin' : ''}`} />
            Actualizar
          </Button>
        </div>
      </CardHeader>
      <CardContent>
        {cargando ? (
          <div className="text-center py-8">
            <RefreshCw className="mx-auto h-6 w-6 text-gray-400 animate-spin" />
            <p className="text-xs text-gray-500 mt-1">Cargando aprobaciones...</p>
          </div>
        ) : error ? (
          <div className="text-center py-8">
            <div className="text-red-500 mb-2">⚠️</div>
            <h3 className="text-xs font-medium text-gray-900 mb-1">Error al cargar</h3>
            <p className="text-xs text-gray-500 mb-3">{error}</p>
            <Button onClick={cargarAprobaciones} variant="outline" size="sm">
              <RefreshCw className="h-3 w-3 mr-1" />
              Reintentar
            </Button>
          </div>
        ) : aprobaciones.length === 0 ? (
          <div className="text-center py-8">
            <Shield className="mx-auto h-8 w-8 text-gray-400" />
            <h3 className="mt-2 text-xs font-medium text-gray-900">
              No hay aprobaciones registradas
            </h3>
            <p className="mt-1 text-xs text-gray-500">
              Las aprobaciones aparecerán aquí cuando sean procesadas
            </p>
          </div>
        ) : (
          <div className="border rounded-lg overflow-hidden">
            <table className="w-full text-xs">
              {/* Header estándar CLAUDE.md */}
              <thead className="bg-gray-50 border-b">
                <tr>
                  <th className="px-1.5 py-2 text-left text-[11px] font-medium text-gray-700">
                    Tipo
                  </th>
                  <th className="px-1.5 py-2 text-center text-[11px] font-medium text-gray-700">
                    Estado
                  </th>
                  <th className="px-1.5 py-2 text-left text-[11px] font-medium text-gray-700">
                    Fecha Aprobación
                  </th>
                  <th className="px-1.5 py-2 text-left text-[11px] font-medium text-gray-700">
                    Usuario
                  </th>
                  <th className="px-1.5 py-2 text-left text-[11px] font-medium text-gray-700">
                    Observaciones
                  </th>
                  <th className="px-1.5 py-2 text-center text-[11px] font-medium text-gray-700 w-16">
                    Acciones
                  </th>
                </tr>
              </thead>
              
              {/* Body estándar CLAUDE.md */}
              <tbody className="bg-white">
                {aprobaciones.map((aprobacion) => (
                  <tr key={aprobacion.id} className="border-b hover:bg-gray-50">
                    <td className="px-1.5 py-2 text-left">
                      <div className="flex items-center gap-1">
                        {aprobacion.tipo_presupuesto === TipoPresupuesto.INGRESO ? (
                          <Shield className="h-3 w-3 text-green-600" />
                        ) : (
                          <ShieldOff className="h-3 w-3 text-red-600" />
                        )}
                        <Badge className={obtenerColorTipo(aprobacion.tipo_presupuesto)} variant="secondary">
                          {aprobacion.tipo_presupuesto}
                        </Badge>
                      </div>
                    </td>
                    
                    <td className="px-1.5 py-2 text-center">
                      <Badge className={obtenerColorEstado(aprobacion.estado)} variant="secondary">
                        {aprobacion.estado === ESTADOS_APROBACION.APROBADO ? 'Aprobado' : 'Borrador'}
                      </Badge>
                    </td>
                    
                    <td className="px-1.5 py-2 text-left">
                      <div className="flex items-center gap-1 text-[11px]">
                        <Calendar className="h-3 w-3 text-gray-400" />
                        {aprobacion.fecha_aprobacion ? (
                          <span className="font-mono">
                            {formatearFecha(aprobacion.fecha_aprobacion)}
                          </span>
                        ) : (
                          <span className="text-gray-400 italic">Pendiente</span>
                        )}
                      </div>
                    </td>
                    
                    <td className="px-1.5 py-2 text-left">
                      <div className="flex items-center gap-1 text-[11px]">
                        <User className="h-3 w-3 text-gray-400" />
                        {aprobacion.aprobado_por ? (
                          <span>{aprobacion.aprobado_por}</span>
                        ) : (
                          <span className="text-gray-400 italic">N/A</span>
                        )}
                      </div>
                    </td>
                    
                    <td className="px-1.5 py-2 text-left">
                      <div className="flex items-center gap-1">
                        {aprobacion.observaciones ? (
                          <>
                            <FileText className="h-3 w-3 text-gray-400" />
                            <span className="text-[11px] truncate max-w-[150px]" title={aprobacion.observaciones}>
                              {aprobacion.observaciones}
                            </span>
                          </>
                        ) : (
                          <span className="text-[11px] text-gray-400 italic">Sin observaciones</span>
                        )}
                      </div>
                    </td>
                    
                    <td className="px-1.5 py-2 text-center">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => onSeleccionar?.(aprobacion)}
                        className="h-6 w-6 p-0 hover:bg-blue-50"
                        title="Ver detalles"
                      >
                        <Eye className="h-3 w-3 text-gray-500" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Resumen estadístico */}
        {!cargando && !error && aprobaciones.length > 0 && (
          <div className="mt-3 p-2 bg-blue-50 rounded-lg border border-blue-200">
            <div className="flex items-center justify-between text-[11px]">
              <div className="flex items-center gap-3">
                <div className="flex items-center gap-1">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <span className="text-green-800 font-medium">
                    Ingresos: {aprobaciones.filter(a => a.tipo_presupuesto === TipoPresupuesto.INGRESO).length}
                  </span>
                </div>
                <div className="flex items-center gap-1">
                  <div className="w-2 h-2 bg-red-500 rounded-full"></div>
                  <span className="text-red-800 font-medium">
                    Gastos: {aprobaciones.filter(a => a.tipo_presupuesto === TipoPresupuesto.GASTO).length}
                  </span>
                </div>
              </div>
              <div className="text-blue-800 font-medium">
                Total: {aprobaciones.length} aprobaciones
              </div>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  )
}