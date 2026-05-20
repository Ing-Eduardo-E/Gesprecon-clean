/**
 * BalanceComprobacionPage
 * Balance de Comprobación — sumas, saldos y verificación de cuadre.
 * GET /contabilidad/balance-comprobacion/generar/?vigencia=X[&mes=M]
 */

import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import api from '@/services/api'
import './BalanceComprobacionPage.css'

const CONT_API = '/contabilidad'

interface LineaBalance {
  cuenta_codigo: string
  cuenta_nombre: string
  nivel: number
  suma_debitos: number
  suma_creditos: number
  saldo_deudor: number
  saldo_acreedor: number
}

interface ResultadoBalance {
  vigencia: number
  periodo_mes?: number
  fecha_generacion: string
  total_debitos: number
  total_creditos: number
  diferencia: number
  cuadrado: boolean
  lineas: LineaBalance[]
}

const MESES = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
]

const NIVEL_INDENT: Record<number, string> = {
  1: 'pl-6', 2: 'pl-9', 3: 'pl-12',
  4: 'pl-[60px]', 5: 'pl-[72px]', 6: 'pl-[84px]',
}

const fmt = (v: number) =>
  v.toLocaleString('es-CO', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

const BalanceComprobacionPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const anio = vigenciaActual?.anio ?? new Date().getFullYear()

  const [mes, setMes] = useState<string>('')
  const [resultado, setResultado] = useState<ResultadoBalance | null>(null)
  const [loading, setLoading] = useState(false)

  const generar = async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams({ vigencia: String(anio) })
      if (mes) params.set('mes', mes)
      const resp = await api.get(`${CONT_API}/balance-comprobacion/generar/?${params}`)
      setResultado(resp.data)
    } catch {
      toast.error('Error al generar el balance de comprobación')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className='bc-page space-y-5'>
      {/* Header */}
      <div className='flex items-start justify-between'>
        <div>
          <div className='flex items-center gap-2 mb-1'>
            <span className='bc-badge-dot' />
            <span className='bc-badge'>CONTABILIDAD / BALANCE COMPROBACIÓN</span>
          </div>
          <h1 className='bc-title'>Balance de Comprobación</h1>
          <p className='bc-subtitle'>Sumas, saldos y verificación de cuadre — Vigencia {anio}</p>
        </div>
        <button className='bc-btn-back' onClick={() => navigate('/dashboard/contabilidad')}>
          ← Volver
        </button>
      </div>

      {/* Controles */}
      <div className='bc-controls'>
        <div>
          <label htmlFor='sel-mes' className='bc-filter-label'>Mes (opcional)</label>
          <select
            id='sel-mes'
            value={mes}
            onChange={(e) => setMes(e.target.value)}
            className='bc-select'
          >
            <option value=''>Acumulado año</option>
            {MESES.map((m, i) => (
              <option key={i + 1} value={i + 1}>{m}</option>
            ))}
          </select>
        </div>
        <button onClick={generar} disabled={loading} className='bc-btn-generar'>
          {loading ? 'Generando...' : 'Generar Balance'}
        </button>
      </div>

      {/* Spinner */}
      {loading && (
        <div className='flex items-center justify-center py-12'>
          <div className='h-7 w-7 animate-spin rounded-full border-4 border-solid bc-spinner' />
        </div>
      )}

      {/* Resultado */}
      {!loading && resultado && (
        <div className='space-y-4'>
          {/* Cuadre */}
          <div className={resultado.cuadrado ? 'bc-cuadre-ok' : 'bc-cuadre-err'}>
            <div className='flex items-center justify-between text-sm'>
              <span className={resultado.cuadrado ? 'bc-cuadre-status-ok' : 'bc-cuadre-status-err'}>
                {resultado.cuadrado ? '✓ Balance cuadrado' : '✗ Balance descuadrado'}
              </span>
              <div className='bc-cuadre-meta'>
                <span className='bc-cuadre-deb'>Déb: {fmt(resultado.total_debitos)}</span>
                <span className='bc-cuadre-cred'>Cré: {fmt(resultado.total_creditos)}</span>
                {!resultado.cuadrado && (
                  <span className='bc-cuadre-diff'>Dif: {fmt(resultado.diferencia)}</span>
                )}
              </div>
            </div>
          </div>

          {/* Tabla */}
          <div className='bc-table-wrapper'>
            <table className='w-full'>
              <thead>
                <tr className='bc-thead-row'>
                  {['CÓDIGO', 'NOMBRE CUENTA', 'SUMA DÉBITOS', 'SUMA CRÉDITOS', 'SALDO DEUDOR', 'SALDO ACREEDOR'].map((h, i) => (
                    <th key={h} className={`bc-th ${i >= 2 ? 'bc-th-right' : ''}`}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {resultado.lineas.map((l, i) => (
                  <tr
                    key={i}
                    className={[
                      'bc-row',
                      l.nivel === 1 ? 'bc-row-nivel1' : '',
                      l.nivel <= 2 ? 'bc-row-bold' : '',
                    ].join(' ').trim()}
                  >
                    <td className='bc-td bc-text-cod'>{l.cuenta_codigo}</td>
                    <td className={`bc-td bc-text-name ${NIVEL_INDENT[l.nivel] ?? 'pl-3'}`}>
                      {l.cuenta_nombre}
                    </td>
                    <td className='bc-td bc-td-right bc-text-deb'>
                      {l.suma_debitos > 0 ? fmt(l.suma_debitos) : '—'}
                    </td>
                    <td className='bc-td bc-td-right bc-text-cred'>
                      {l.suma_creditos > 0 ? fmt(l.suma_creditos) : '—'}
                    </td>
                    <td className='bc-td bc-td-right bc-text-sld-d'>
                      {l.saldo_deudor > 0 ? fmt(l.saldo_deudor) : '—'}
                    </td>
                    <td className='bc-td bc-td-right bc-text-sld-c'>
                      {l.saldo_acreedor > 0 ? fmt(l.saldo_acreedor) : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {!loading && !resultado && (
        <div className='bc-empty'>
          Selecciona el período y presiona <strong>Generar Balance</strong> para calcular
          sumas y saldos del plan de cuentas.
        </div>
      )}
    </div>
  )
}

export default BalanceComprobacionPage
