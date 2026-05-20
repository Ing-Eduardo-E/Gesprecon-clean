/**
 * LibroDiarioPage
 * Libro diario contable — detalle cronológico de asientos por folio
 * Consume /contabilidad/libro-diario/ (entradas individuales, no comprobantes)
 */

import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import api from '@/services/api'
import './LibroDiarioPage.css'

const CONT_API = '/contabilidad'

const MESES = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
]

interface CuentaDetalle {
  id: number
  codigo: string
  nombre_cuenta: string
  naturaleza: string
}

interface EntradaDiario {
  id: number
  numero_folio: number
  fecha_registro: string
  comprobante: number
  comprobante_numero: string
  comprobante_tipo: string
  cuenta: number
  cuenta_detalle: CuentaDetalle
  descripcion: string
  debito: string
  credito: string
}

const formatCOP = (v: string | number) => {
  const n = typeof v === 'string' ? parseFloat(v) : v
  if (!n) return '—'
  return n.toLocaleString('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 })
}

const LibroDiarioPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const anio = vigenciaActual?.anio ?? new Date().getFullYear()

  const mesActual = new Date().getMonth() + 1
  const [mes, setMes] = useState<number>(mesActual)
  const [entradas, setEntradas] = useState<EntradaDiario[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(false)

  useEffect(() => {
    const cargar = async () => {
      setLoading(true)
      setError(false)
      try {
        // Rango de fechas del mes seleccionado
        const mesStr = String(mes).padStart(2, '0')
        const diasMes = new Date(anio, mes, 0).getDate()
        const fechaInicio = `${anio}-${mesStr}-01`
        const fechaFin = `${anio}-${mesStr}-${diasMes}`

        const params = new URLSearchParams({
          fecha_registro__gte: fechaInicio,
          fecha_registro__lte: fechaFin,
          ordering: 'fecha_registro,numero_folio',
          page_size: '500',
        })
        const resp = await api.get(`${CONT_API}/libro-diario/?${params}`)
        setEntradas(resp.data.results ?? resp.data)
      } catch {
        setError(true)
        setEntradas([])
      } finally {
        setLoading(false)
      }
    }
    cargar()
  }, [anio, mes])

  // Totales
  const totalDebitos  = entradas.reduce((s, e) => s + parseFloat(e.debito  || '0'), 0)
  const totalCreditos = entradas.reduce((s, e) => s + parseFloat(e.credito || '0'), 0)
  const diferencia    = Math.abs(totalDebitos - totalCreditos)
  const cuadra        = diferencia < 0.01

  return (
    <div className="ld-page space-y-5">

      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="ld-badge-dot" />
            <span className="ld-badge">CONTABILIDAD / LIBRO DIARIO</span>
          </div>
          <h1 className="ld-title">Libro Diario</h1>
          <p className="ld-subtitle">
            Registro cronológico de asientos — Vigencia {anio}
          </p>
        </div>
        <button className="ld-btn-back" onClick={() => navigate('/dashboard/contabilidad')}>
          ← Volver
        </button>
      </div>

      {/* Filtros */}
      <div className="ld-filter-bar flex gap-4 items-center p-4 rounded-lg border">
        <label htmlFor="sel-mes-diario" className="ld-filter-label">MES:</label>
        <select
          id="sel-mes-diario"
          value={mes}
          onChange={(e) => setMes(Number(e.target.value))}
          className="ld-select"
        >
          {MESES.map((m, i) => (
            <option key={i + 1} value={i + 1}>{m}</option>
          ))}
        </select>

        {/* Cuadre rápido */}
        {!loading && entradas.length > 0 && (
          <div className={`ml-auto flex items-center gap-2 text-xs font-mono font-bold ${cuadra ? 'ld-cuadre-ok' : 'ld-cuadre-err'}`}>
            <span className={`inline-block h-2 w-2 rounded-full ${cuadra ? 'ld-dot-ok' : 'ld-dot-err'}`} />
            {cuadra ? 'CUADRE OK' : `DESCUADRE ${formatCOP(diferencia)}`}
          </div>
        )}
      </div>

      {/* Tabla */}
      <div className="ld-table-wrapper rounded-lg border overflow-x-auto">
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="ld-spinner h-6 w-6 animate-spin rounded-full border-4 border-solid border-r-transparent" />
          </div>
        ) : error ? (
          <div className="text-center py-12 text-xs ld-text-err">
            Error al cargar el libro diario
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="ld-thead-row">
                {['FOLIO', 'FECHA', 'COMPROBANTE', 'TIPO', 'CUENTA', 'DESCRIPCIÓN', 'DÉBITO', 'CRÉDITO'].map((h) => (
                  <th key={h} className="ld-th px-3 py-3 text-left">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {entradas.length === 0 ? (
                <tr>
                  <td colSpan={8} className="text-center py-10 text-xs ld-text-muted">
                    Sin movimientos en {MESES[mes - 1]} {anio}
                  </td>
                </tr>
              ) : (
                <>
                  {entradas.map((e) => (
                    <tr key={e.id} className="ld-row border-t">
                      <td className="px-3 py-2.5 font-mono text-xs ld-text-folio">
                        {String(e.numero_folio).padStart(6, '0')}
                      </td>
                      <td className="px-3 py-2.5 font-mono text-xs ld-text-fecha">
                        {e.fecha_registro}
                      </td>
                      <td className="px-3 py-2.5 text-xs font-bold ld-text-comprobante">
                        {e.comprobante_numero}
                      </td>
                      <td className="px-3 py-2.5 text-xs ld-text-muted">
                        {e.comprobante_tipo}
                      </td>
                      <td className="px-3 py-2.5 text-xs">
                        <div className="font-mono ld-text-cuenta-cod">{e.cuenta_detalle?.codigo}</div>
                        <div className="text-[10px] ld-text-muted truncate max-w-[160px]">
                          {e.cuenta_detalle?.nombre_cuenta}
                        </div>
                      </td>
                      <td className="px-3 py-2.5 text-xs ld-text-muted max-w-[200px] truncate">
                        {e.descripcion}
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono text-xs ld-text-deb">
                        {formatCOP(e.debito)}
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono text-xs ld-text-cred">
                        {formatCOP(e.credito)}
                      </td>
                    </tr>
                  ))}

                  {/* Fila totales */}
                  <tr className="ld-totals-row border-t">
                    <td colSpan={6} className="px-3 py-3 text-right font-mono text-xs font-bold ld-text-totals-label">
                      TOTALES ({entradas.length} movimientos)
                    </td>
                    <td className="px-3 py-3 text-right font-mono text-xs font-bold ld-text-deb">
                      {formatCOP(totalDebitos)}
                    </td>
                    <td className="px-3 py-3 text-right font-mono text-xs font-bold ld-text-cred">
                      {formatCOP(totalCreditos)}
                    </td>
                  </tr>
                </>
              )}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}

export default LibroDiarioPage
