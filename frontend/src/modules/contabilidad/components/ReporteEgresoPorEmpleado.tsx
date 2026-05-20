import { useState } from 'react'
import ComprobantesNominaService from '../services/comprobantes-nomina.service'
import type { EgresoEmpleadoAgrupado } from '../types/comprobantes-nomina.types'

const formatCurrency = (value: string | number) =>
  new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(Number(value))

const estadoColor: Record<string, string> = {
  BORRADOR: 'bg-gray-100 text-gray-700',
  APROBADO: 'bg-blue-100 text-blue-700',
  PAGADO: 'bg-green-100 text-green-700',
  ANULADO: 'bg-red-100 text-red-700',
}

export default function ReporteEgresoPorEmpleado() {
  const [identificacion, setIdentificacion] = useState('')
  const [resultados, setResultados] = useState<EgresoEmpleadoAgrupado[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [buscado, setBuscado] = useState(false)
  const [expandidos, setExpandidos] = useState<Set<number>>(new Set())

  const buscar = async () => {
    const trimmed = identificacion.trim()
    if (!trimmed) return
    setLoading(true)
    setError('')
    setBuscado(true)
    try {
      const data = await ComprobantesNominaService.getEgresosPorEmpleado({ identificacion: trimmed })
      setResultados(data)
      // Auto-expandir el primer resultado
      if (data.length > 0) setExpandidos(new Set([data[0].egreso_id]))
    } catch {
      setError('Error al buscar egresos del empleado')
      setResultados([])
    } finally {
      setLoading(false)
    }
  }

  const toggleExpandido = (id: number) => {
    setExpandidos(prev => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  // Extraer info del empleado del primer detalle
  const primerDetalle = resultados[0]?.detalles[0]
  const nombreEmpleado = primerDetalle?.beneficiario_nombre || ''
  const idEmpleado = primerDetalle?.beneficiario_identificacion || identificacion

  // Calcular totales históricos
  const totales = resultados.reduce(
    (acc, eg) => {
      eg.detalles.forEach(d => {
        const v = Number(d.valor)
        if (d.tipo_concepto === 'DEVENGADO') acc.devengado += v
        else if (d.tipo_concepto === 'DEDUCCION') acc.deduccion += v
        else if (d.tipo_concepto === 'APORTE_PATRONAL') acc.aporte += v
      })
      return acc
    },
    { devengado: 0, deduccion: 0, aporte: 0 }
  )

  return (
    <div className="space-y-6">
      {/* Header + búsqueda */}
      <div>
        <h2 className="text-xl font-bold">Reporte de Egresos por Empleado</h2>
        <p className="text-muted-foreground text-sm">Consulta el historial de pagos de nómina por empleado</p>
      </div>

      <div className="flex gap-2 items-end">
        <div className="flex-1 max-w-xs">
          <label className="text-sm font-medium mb-1 block">Número de identificación</label>
          <input
            type="text"
            value={identificacion}
            onChange={e => setIdentificacion(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && buscar()}
            placeholder="Ej: 1234567890"
            className="w-full px-3 py-2 border rounded-md text-sm bg-background focus:outline-none focus:ring-2 focus:ring-primary/50"
          />
        </div>
        <button
          onClick={buscar}
          disabled={loading || !identificacion.trim()}
          className="px-4 py-2 bg-primary text-primary-foreground rounded-md text-sm font-medium hover:bg-primary/90 disabled:opacity-50 transition-colors"
        >
          {loading ? 'Buscando...' : 'Buscar'}
        </button>
      </div>

      {error && <p className="text-destructive text-sm">{error}</p>}

      {/* Resultado */}
      {buscado && !loading && resultados.length === 0 && !error && (
        <p className="text-muted-foreground text-center py-8">No se encontraron egresos para esta identificación</p>
      )}

      {resultados.length > 0 && (
        <>
          {/* Card del empleado */}
          <div className="bg-card border rounded-lg p-4">
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 bg-primary/10 rounded-full flex items-center justify-center text-primary font-bold">
                {nombreEmpleado.charAt(0) || '?'}
              </div>
              <div>
                <h3 className="font-semibold">{nombreEmpleado}</h3>
                <p className="text-sm text-muted-foreground">CC {idEmpleado}</p>
              </div>
              <div className="ml-auto text-right">
                <p className="text-sm text-muted-foreground">{resultados.length} período(s)</p>
                <p className="font-semibold text-green-600">{formatCurrency(totales.devengado - totales.deduccion)} neto histórico</p>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-4 mt-4">
              <div className="bg-muted/30 p-3 rounded-md">
                <p className="text-xs text-muted-foreground">Total Devengado</p>
                <p className="font-semibold">{formatCurrency(totales.devengado)}</p>
              </div>
              <div className="bg-muted/30 p-3 rounded-md">
                <p className="text-xs text-muted-foreground">Total Deducciones</p>
                <p className="font-semibold">{formatCurrency(totales.deduccion)}</p>
              </div>
              <div className="bg-muted/30 p-3 rounded-md">
                <p className="text-xs text-muted-foreground">Total Aportes Patronales</p>
                <p className="font-semibold">{formatCurrency(totales.aporte)}</p>
              </div>
            </div>
          </div>

          {/* Lista de egresos */}
          <div className="space-y-2">
            {resultados.map(eg => {
              const expandido = expandidos.has(eg.egreso_id)
              const devengado = eg.detalles
                .filter(d => d.tipo_concepto === 'DEVENGADO')
                .reduce((s, d) => s + Number(d.valor), 0)
              const deduccion = eg.detalles
                .filter(d => d.tipo_concepto === 'DEDUCCION')
                .reduce((s, d) => s + Number(d.valor), 0)

              return (
                <div key={eg.egreso_id} className="border rounded-lg overflow-hidden">
                  <button
                    className="w-full flex items-center gap-3 p-3 hover:bg-muted/30 transition-colors text-left"
                    onClick={() => toggleExpandido(eg.egreso_id)}
                  >
                    <span className="text-xs">{expandido ? '▼' : '▶'}</span>
                    <span className="font-mono text-sm font-medium">CE-NOM-{eg.egreso_numero}</span>
                    <span className="text-sm text-muted-foreground">{eg.egreso_fecha}</span>
                    <span className="text-sm flex-1 truncate">{eg.egreso_concepto}</span>
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${estadoColor[eg.egreso_estado] || 'bg-gray-100'}`}>
                      {eg.egreso_estado}
                    </span>
                    <span className="font-mono text-sm font-semibold">{formatCurrency(devengado - deduccion)}</span>
                  </button>

                  {expandido && (
                    <div className="border-t bg-muted/10 p-3">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b">
                            <th className="text-left p-2">Tipo</th>
                            <th className="text-left p-2">Concepto</th>
                            <th className="text-right p-2">Valor</th>
                          </tr>
                        </thead>
                        <tbody>
                          {eg.detalles.map(d => (
                            <tr key={d.id} className="border-b last:border-0">
                              <td className="p-2">
                                <span className={`px-1.5 py-0.5 rounded text-xs ${
                                  d.tipo_concepto === 'DEVENGADO' ? 'bg-green-100 text-green-700' :
                                  d.tipo_concepto === 'DEDUCCION' ? 'bg-red-100 text-red-700' :
                                  'bg-blue-100 text-blue-700'
                                }`}>
                                  {d.tipo_concepto_display || d.tipo_concepto}
                                </span>
                              </td>
                              <td className="p-2">{d.concepto}</td>
                              <td className="p-2 text-right font-mono">{formatCurrency(d.valor)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </>
      )}
    </div>
  )
}
