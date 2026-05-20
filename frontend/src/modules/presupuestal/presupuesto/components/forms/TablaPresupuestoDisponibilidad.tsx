/**
 * Tabla de Presupuesto con Disponibilidad - NUEVO COMPONENTE
 * Basado exactamente en TablaRubros.tsx con el mismo diseño visual
 * Incluye cálculos jerárquicos para todas las columnas (Presupuesto, Comprometido, CDPs Elaborados, Disponible)
 */

import { useState, useEffect, useCallback } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { ArrowLeft, RefreshCw, FileBarChart, AlertTriangle, X } from 'lucide-react'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import { rubrosService } from '@/modules/presupuestal/presupuesto/services/rubrosService'
import { DisponibilidadService } from '@/modules/presupuestal/disponibilidades/services/disponibilidadService'
import { TipoPresupuesto } from '@/modules/presupuestal/shared/types/presupuestal.types'
import { logger } from '@/utils/logger'

interface RubroDisponibilidad {
  id: number
  codigo_completo: string
  nombre_cuenta: string
  tipo: 'A' | 'C'
  nivel: number
  presupuesto_inicial: number
  presupuesto_actual: number
  valor_comprometido: number
  valor_cdps_elaborados: number
  disponible: number
  error?: string
  // Campos calculados jerárquicamente
  presupuesto_inicial_calculado?: number
  valor_comprometido_calculado?: number
  valor_cdps_elaborados_calculado?: number
  disponible_calculado?: number
}

interface TablaPresupuestoDisponibilidadProps {
  tipoPresupuesto: TipoPresupuesto
  onVolver: () => void
}

export default function TablaPresupuestoDisponibilidad({
  tipoPresupuesto,
  onVolver
}: TablaPresupuestoDisponibilidadProps) {
  const { vigenciaActual } = useVigenciaContext()
  const [rubros, setRubros] = useState<RubroDisponibilidad[]>([])
  const [cargando, setCargando] = useState(true)
  const [actualizado, setActualizado] = useState<Date>(new Date())
  const [error, setError] = useState<string | null>(null)

  // Función para calcular totales jerárquicos para TODAS las columnas
  const calcularTotalesJerarquicos = (rubros: RubroDisponibilidad[]): RubroDisponibilidad[] => {
    const rubrosMap = new Map<string, RubroDisponibilidad>()

    // Crear mapa de rubros
    rubros.forEach(rubro => {
      rubrosMap.set(rubro.codigo_completo, {
        ...rubro,
        presupuesto_inicial_calculado: Number(rubro.presupuesto_inicial ?? 0),
        valor_comprometido_calculado: Number(rubro.valor_comprometido ?? 0),
        valor_cdps_elaborados_calculado: Number(rubro.valor_cdps_elaborados ?? 0),
        disponible_calculado: Number(rubro.disponible ?? 0)
      })
    })

    // Obtener niveles únicos ordenados de mayor a menor (8, 7, 6, ...)
    const nivelesUnicos = [...new Set(rubros.map(r => r.nivel))].sort((a, b) => b - a)

    // Calcular totales por nivel (de hoja hacia raíz)
    nivelesUnicos.forEach(nivelActual => {
      // Buscar todas las cuentas que pueden tener hijos
      const rubrosDelNivel = Array.from(rubrosMap.values())
        .filter(r => r.nivel === nivelActual)

      rubrosDelNivel.forEach(rubroPadre => {
        const codigoPadre = rubroPadre.codigo_completo

        // Encontrar todos los hijos directos de este padre
        const hijosDirectos = Array.from(rubrosMap.values()).filter(rubro => {
          const codigoActual = rubro.codigo_completo
          const nivelHijo = rubro.nivel

          return nivelHijo === nivelActual + 1 &&
            codigoActual.startsWith(codigoPadre) &&
            codigoActual !== codigoPadre
        })

        if (hijosDirectos.length > 0) {
          // Sumar valores de todos los hijos para todas las columnas
          const totales = hijosDirectos.reduce((acc, hijo) => ({
            presupuesto: acc.presupuesto + Number(hijo.presupuesto_inicial_calculado ?? hijo.presupuesto_inicial ?? 0),
            comprometido: acc.comprometido + Number(hijo.valor_comprometido_calculado ?? hijo.valor_comprometido ?? 0),
            elaborados: acc.elaborados + Number(hijo.valor_cdps_elaborados_calculado ?? hijo.valor_cdps_elaborados ?? 0),
            disponible: acc.disponible + Number(hijo.disponible_calculado ?? hijo.disponible ?? 0)
          }), { presupuesto: 0, comprometido: 0, elaborados: 0, disponible: 0 })

          // Actualizar el padre con los totales calculados
          const padreActualizado = rubrosMap.get(codigoPadre)!
          padreActualizado.presupuesto_inicial_calculado = totales.presupuesto
          padreActualizado.valor_comprometido_calculado = totales.comprometido
          padreActualizado.valor_cdps_elaborados_calculado = totales.elaborados
          padreActualizado.disponible_calculado = totales.disponible

          rubrosMap.set(codigoPadre, padreActualizado)
        }
      })
    })

    return Array.from(rubrosMap.values()).sort((a, b) => {
      const codigoA = a.codigo_completo || ''
      const codigoB = b.codigo_completo || ''
      return codigoA.localeCompare(codigoB)
    })
  }

  const obtenerValor = (rubro: RubroDisponibilidad, tipo: 'presupuesto' | 'comprometido' | 'elaborados' | 'disponible'): number => {
    switch (tipo) {
      case 'presupuesto':
        return rubro.presupuesto_inicial_calculado ?? rubro.presupuesto_inicial ?? 0
      case 'comprometido':
        return rubro.valor_comprometido_calculado ?? rubro.valor_comprometido ?? 0
      case 'elaborados':
        return rubro.valor_cdps_elaborados_calculado ?? rubro.valor_cdps_elaborados ?? 0
      case 'disponible':
        return rubro.disponible_calculado ?? rubro.disponible ?? 0
      default:
        return 0
    }
  }

  const formatearValorColombiano = (valor: number): string => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(valor || 0)
  }

  const cargarDatos = useCallback(async () => {
    if (!vigenciaActual) return

    try {
      setCargando(true)
      setError(null)

      // Extraer la vigencia fiscal (número) del objeto Vigencia
      const vigenciaFiscal = vigenciaActual.anio

      // Obtener rubros usando el servicio estándar
      const datosRubros = await rubrosService.obtenerRubros(tipoPresupuesto, vigenciaFiscal)

      // Enriquecer con datos de disponibilidad
      const rubrosConDisponibilidad: RubroDisponibilidad[] = await Promise.all(
        datosRubros.map(async (rubro) => {
          try {
            if (rubro.tipo === 'C' && rubro.id) {
              // Solo buscar disponibilidad real para cuentas finales usando ID numérico
              const rubroId = typeof rubro.id === 'string' ? parseInt(rubro.id, 10) : rubro.id
              if (isNaN(rubroId)) {
                throw new Error(`ID de rubro inválido: ${rubro.id}`)
              }
              const disponibilidad = await DisponibilidadService.consultarSaldoDisponibleReal(rubroId)

              return {
                ...rubro,
                id: rubroId,
                // PRESERVAR presupuesto_inicial del rubro original y convertir a número
                presupuesto_inicial: Number(rubro.presupuesto_inicial ?? 0),
                // COMPROMETIDO debería ser RPs expedidos, no CDPs - por ahora 0
                valor_comprometido: 0, // TODO: Implementar consulta de RPs por rubro
                valor_cdps_elaborados: disponibilidad.cdps_activos.elaborados.valor_total || 0,
                disponible: disponibilidad.saldo_disponible.valor || 0
              } as unknown as RubroDisponibilidad
            }
            return {
              ...rubro,
              id: typeof rubro.id === 'string' ? parseInt(rubro.id, 10) : rubro.id,
              // PRESERVAR presupuesto_inicial del rubro original y convertir a número
              presupuesto_inicial: Number(rubro.presupuesto_inicial ?? 0),
              valor_comprometido: 0,
              valor_cdps_elaborados: 0,
              disponible: rubro.disponible || rubro.presupuesto_inicial || 0
            } as unknown as RubroDisponibilidad
          } catch (error) {
            logger.warn(`Error obteniendo disponibilidad para ${rubro.codigo_completo}:`, error)
            return {
              ...rubro,
              id: typeof rubro.id === 'string' ? parseInt(rubro.id, 10) : rubro.id,
              // PRESERVAR presupuesto_inicial del rubro original y convertir a número
              presupuesto_inicial: Number(rubro.presupuesto_inicial ?? 0),
              valor_comprometido: 0,
              valor_cdps_elaborados: 0,
              disponible: rubro.disponible || rubro.presupuesto_inicial || 0,
              error: 'Error al obtener disponibilidad'
            } as unknown as RubroDisponibilidad
          }
        })
      ) as unknown as RubroDisponibilidad[]

      // Aplicar cálculos jerárquicos
      const rubrosCalculados = calcularTotalesJerarquicos(rubrosConDisponibilidad)
      setRubros(rubrosCalculados)
      setActualizado(new Date())

    } catch (error) {
      logger.error('Error cargando datos:', error)
      setError('Error al cargar los datos de disponibilidad presupuestal')
    } finally {
      setCargando(false)
    }
  }, [tipoPresupuesto, vigenciaActual])

  const handleActualizar = () => {
    cargarDatos()
  }

  useEffect(() => {
    cargarDatos()
  }, [cargarDatos])

  const obtenerColorPorNivel = (nivel: number, tipo: 'A' | 'C') => {
    if (tipo === 'C') return 'bg-white'

    const colores = [
      'bg-gray-50',     // Nivel 1
      'bg-blue-50',     // Nivel 2  
      'bg-green-50',    // Nivel 3
      'bg-yellow-50',   // Nivel 4
      'bg-purple-50',   // Nivel 5
      'bg-pink-50',     // Nivel 6
      'bg-indigo-50',   // Nivel 7
      'bg-red-50'       // Nivel 8+
    ]

    return colores[Math.min(nivel - 1, colores.length - 1)] || 'bg-gray-50'
  }

  const tituloSeccion = tipoPresupuesto === TipoPresupuesto.INGRESO
    ? 'Disponibilidad Presupuestal - Ingresos'
    : 'Disponibilidad Presupuestal - Gastos'

  if (cargando) {
    return (
      <div className="p-6 bg-pres-bg min-h-screen">
        <Card>
          <CardContent className="p-8 text-center">
            <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4 text-gesprecon-anakiwa" />
            <p className="text-gray-600">Cargando datos de disponibilidad presupuestal...</p>
          </CardContent>
        </Card>
      </div>
    )
  }

  if (error) {
    return (
      <div className="p-6 bg-pres-bg min-h-screen">
        <Card>
          <CardContent className="p-8 text-center">
            <AlertTriangle className="h-12 w-12 mx-auto mb-4 text-red-500" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">Error al cargar datos</h3>
            <p className="text-gray-600 mb-4">{error}</p>
            <Button onClick={handleActualizar} variant="outline">
              <RefreshCw className="h-4 w-4 mr-2" />
              Reintentar
            </Button>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="p-6 bg-pres-bg min-h-screen">
      <Card className="w-full">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Button
                variant="outline"
                size="sm"
                onClick={onVolver}
                className="h-8 w-8 p-0"
              >
                <ArrowLeft className="h-4 w-4" />
              </Button>
              <div className="flex items-center gap-2">
                <FileBarChart className="h-5 w-5 text-gesprecon-fog" />
                <CardTitle className="text-lg font-semibold text-gesprecon-fog">
                  {tituloSeccion}
                </CardTitle>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <Badge variant="outline" className="text-xs">
                Vigencia {vigenciaActual?.anio || 'No definida'}
              </Badge>
              <Badge variant="outline" className="text-xs">
                {rubros.length} rubros
              </Badge>
              <Badge variant="outline" className="text-xs">
                Actualizado: {actualizado.toLocaleTimeString()}
              </Badge>
              <Button
                variant="outline"
                size="sm"
                onClick={handleActualizar}
                disabled={cargando}
                className="h-8 w-8 p-0"
                title="Actualizar datos"
              >
                <RefreshCw className={`h-4 w-4 ${cargando ? 'animate-spin' : ''}`} />
              </Button>
              {/* Botón de cierre obligatorio - Reglas CLAUDE.md */}
              <Button
                variant="outline"
                size="sm"
                onClick={onVolver}
                className="h-8 w-8 p-0 hover:bg-red-50 hover:border-red-300"
                title="Cerrar y volver al dashboard"
              >
                <X className="h-4 w-4 text-gray-600" />
              </Button>
            </div>
          </div>
        </CardHeader>

        <CardContent className="p-4">
          {rubros.length === 0 ? (
            <div className="text-center py-8">
              <FileBarChart className="h-12 w-12 mx-auto mb-4 text-gray-400" />
              <p className="text-gray-500">No se encontraron rubros para mostrar</p>
            </div>
          ) : (
            <div className="overflow-x-auto border rounded-lg">
              <table className="w-full text-sm border-collapse">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-1.5 py-2 text-right border-b text-[11px] font-medium text-gray-700 min-w-[120px]">
                      Código
                    </th>
                    <th className="px-1.5 py-2 text-left border-b text-[11px] font-medium text-gray-700 min-w-[300px]">
                      Nombre de la Cuenta
                    </th>
                    <th className="px-1.5 py-2 text-right border-b text-[11px] font-medium text-gray-700 min-w-[140px]">
                      Presupuesto Inicial
                    </th>
                    <th className="px-1.5 py-2 text-right border-b text-[11px] font-medium text-gray-700 min-w-[140px]">
                      Comprometido (RPs)
                    </th>
                    <th className="px-1.5 py-2 text-right border-b text-[11px] font-medium text-gray-700 min-w-[140px]">
                      CDPs Elaborados
                    </th>
                    <th className="px-1.5 py-2 text-right border-b text-[11px] font-medium text-gray-700 min-w-[140px]">
                      Saldo Disponible
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {rubros.map((rubro, index) => {
                    const codigoRubro = rubro.codigo_completo
                    const colorFondo = obtenerColorPorNivel(rubro.nivel, rubro.tipo)

                    return (
                      <tr
                        key={`${codigoRubro}-${index}`}
                        className={`border-b hover:bg-gray-50 ${colorFondo} ${rubro.tipo === 'A' ? 'font-medium' : ''
                          }`}
                      >
                        <td className="px-1.5 py-0.5 text-[11px] font-mono text-right">
                          {codigoRubro}
                        </td>

                        <td className="px-1.5 py-0.5 text-[11px]">
                          {rubro.nombre_cuenta}
                          {rubro.error && (
                            <div className="flex items-center gap-1 mt-1 text-red-600">
                              <AlertTriangle className="h-3 w-3" />
                              <span className="text-xs">{rubro.error}</span>
                            </div>
                          )}
                        </td>

                        <td className="px-1.5 py-0.5 text-[11px] font-mono text-right">
                          <span className={`${rubro.tipo === 'A' ? 'text-blue-700 font-semibold' : 'text-green-600'
                            }`}>
                            {formatearValorColombiano(obtenerValor(rubro, 'presupuesto'))}
                          </span>
                        </td>

                        <td className="px-1.5 py-0.5 text-[11px] font-mono text-right">
                          <span className={`${rubro.tipo === 'A' ? 'text-blue-700 font-semibold' : 'text-orange-600'
                            }`}>
                            {formatearValorColombiano(obtenerValor(rubro, 'comprometido'))}
                          </span>
                        </td>

                        <td className="px-1.5 py-0.5 text-[11px] font-mono text-right">
                          <span className={`${rubro.tipo === 'A' ? 'text-blue-700 font-semibold' : 'text-yellow-600'
                            }`}>
                            {formatearValorColombiano(obtenerValor(rubro, 'elaborados'))}
                          </span>
                        </td>

                        <td className="px-1.5 py-0.5 text-[11px] font-mono text-right">
                          <span className={`${rubro.tipo === 'A'
                              ? 'text-blue-700 font-semibold'
                              : obtenerValor(rubro, 'disponible') > 0
                                ? 'text-green-600'
                                : obtenerValor(rubro, 'disponible') < 0
                                  ? 'text-red-600'
                                  : 'text-gray-600'
                            }`}>
                            {formatearValorColombiano(obtenerValor(rubro, 'disponible'))}
                          </span>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
