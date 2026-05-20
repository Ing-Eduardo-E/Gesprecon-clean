/**
 * LibroMayorPage
 * Libro Mayor contable — saldos por cuenta para un período (YYYY-MM).
 * GET /contabilidad/libro-mayor/?periodo=YYYY-MM
 *
 * Columnas: Código | Nombre Cuenta | Saldo Inicial D | Saldo Inicial C
 *           | Débitos | Créditos | Saldo Final D | Saldo Final C | Estado
 */

import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import api from '@/services/api'
import './LibroMayorPage.css'

const CONT_API = '/contabilidad'

const MESES = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
]

interface CuentaDetalle {
  id: number
  codigo: string
  denominacion: string
}

interface RegistroMayor {
  id: number
  cuenta: number
  cuenta_detalle?: CuentaDetalle
  periodo: string
  saldo_inicial_debito: string
  saldo_inicial_credito: string
  total_debitos_periodo: string
  total_creditos_periodo: string
  saldo_final_debito: string
  saldo_final_credito: string
  saldo_neto_deudor: string
  saldo_neto_acreedor: string
  conciliado: boolean
}

const fmt = (v: string | number) => {
  const n = typeof v === 'string' ? parseFloat(v) : v
  if (!n || n === 0) return '—'
  return n.toLocaleString('es-CO', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const LibroMayorPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const anio = vigenciaActual?.anio ?? new Date().getFullYear()

  const [mes, setMes] = useState<number>(new Date().getMonth() + 1)

  const periodo = `${anio}-${String(mes).padStart(2, '0')}`

  const { data: registros = [], isLoading } = useQuery<RegistroMayor[]>({
    queryKey: ['contabilidad', 'libro-mayor', periodo],
    queryFn: () =>
      api.get(`${CONT_API}/libro-mayor/?periodo=${periodo}`).then((r) => {
        const d = r.data
        return Array.isArray(d) ? d : (d.results ?? [])
      }),
    staleTime: 2 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  // Totales del período
  const totalD  = registros.reduce((s, r) => s + parseFloat(r.total_debitos_periodo  || '0'), 0)
  const totalC  = registros.reduce((s, r) => s + parseFloat(r.total_creditos_periodo || '0'), 0)
  const totalFD = registros.reduce((s, r) => s + parseFloat(r.saldo_neto_deudor      || '0'), 0)
  const totalFC = registros.reduce((s, r) => s + parseFloat(r.saldo_neto_acreedor    || '0'), 0)

  return (
    <div className='lm-page space-y-5'>
      {/* Header */}
      <div className='flex items-start justify-between'>
        <div>
          <div className='flex items-center gap-2 mb-1'>
            <span className='lm-badge-dot' />
            <span className='lm-badge'>CONTABILIDAD / LIBRO MAYOR</span>
          </div>
          <h1 className='lm-title'>Libro Mayor</h1>
          <p className='lm-subtitle'>Saldos por cuenta — Vigencia {anio}</p>
        </div>
        <button className='lm-btn-back' onClick={() => navigate('/dashboard/contabilidad')}>
          ← Volver
        </button>
      </div>

      {/* Filtro de mes */}
      <div className='lm-filter-bar'>
        <div>
          <label htmlFor='sel-periodo' className='lm-filter-label'>Período</label>
          <select
            id='sel-periodo'
            value={mes}
            onChange={(e) => setMes(Number(e.target.value))}
            className='lm-select'
          >
            {MESES.map((m, i) => (
              <option key={i + 1} value={i + 1}>{m} {anio}</option>
            ))}
          </select>
        </div>
        <p className='lm-period-info'>
          Período: <span className='lm-period-val'>{periodo}</span>
          &nbsp;&bull;&nbsp;
          {registros.length} cuenta{registros.length !== 1 ? 's' : ''}
        </p>
      </div>

      {/* Tabla */}
      <div className='lm-table-wrapper'>
        {isLoading ? (
          <div className='flex items-center justify-center py-16'>
            <div className='h-7 w-7 animate-spin rounded-full border-4 border-solid lm-spinner' />
          </div>
        ) : registros.length === 0 ? (
          <p className='lm-empty'>
            No hay registros en el Libro Mayor para el período seleccionado.
            El libro mayor se actualiza automáticamente al contabilizar comprobantes.
          </p>
        ) : (
          <table className='w-full'>
            <thead>
              <tr className='lm-thead-row'>
                {['Código', 'Nombre Cuenta', 'Saldo Inicial D', 'Saldo Inicial C', 'Débitos', 'Créditos', 'Saldo Final D', 'Saldo Final C', 'Estado'].map((h, i) => (
                  <th key={h} className={`lm-th ${i >= 2 ? 'lm-th-right' : ''}`}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {registros.map((r) => {
                const det = r.cuenta_detalle
                return (
                  <tr key={r.id} className='lm-row'>
                    <td className='lm-td lm-text-cod'>{det?.codigo ?? r.cuenta}</td>
                    <td className='lm-td lm-text-name'>{det?.denominacion ?? '—'}</td>
                    <td className='lm-td lm-td-right lm-text-deb'>{fmt(r.saldo_inicial_debito)}</td>
                    <td className='lm-td lm-td-right lm-text-cred'>{fmt(r.saldo_inicial_credito)}</td>
                    <td className='lm-td lm-td-right lm-text-deb'>{fmt(r.total_debitos_periodo)}</td>
                    <td className='lm-td lm-td-right lm-text-cred'>{fmt(r.total_creditos_periodo)}</td>
                    <td className='lm-td lm-td-right lm-text-final-d'>{fmt(r.saldo_final_debito)}</td>
                    <td className='lm-td lm-td-right lm-text-final-c'>{fmt(r.saldo_final_credito)}</td>
                    <td className='lm-td'>
                      <span className={r.conciliado ? 'lm-badge-conciliado' : 'lm-badge-pendiente'}>
                        {r.conciliado ? '✓ Conciliado' : 'Pendiente'}
                      </span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
            <tfoot>
              <tr className='lm-totals-row'>
                <td colSpan={4} className='lm-td'>
                  <span className='lm-totals-label'>TOTALES DEL PERÍODO</span>
                </td>
                <td className='lm-td lm-td-right lm-text-deb' style={{ fontWeight: 700 }}>
                  {totalD.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </td>
                <td className='lm-td lm-td-right lm-text-cred' style={{ fontWeight: 700 }}>
                  {totalC.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </td>
                <td className='lm-td lm-td-right lm-text-final-d'>
                  {totalFD.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </td>
                <td className='lm-td lm-td-right lm-text-final-c'>
                  {totalFC.toLocaleString('es-CO', { minimumFractionDigits: 2 })}
                </td>
                <td />
              </tr>
            </tfoot>
          </table>
        )}
      </div>
    </div>
  )
}

export default LibroMayorPage
