/**
 * ContabilidadInicialPage
 * Apertura contable de la vigencia fiscal.
 * Permite ingresar los saldos iniciales con partida doble (D = C)
 * y genera los 12 períodos + comprobante de apertura tipo APERTURA.
 */

import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import api from '@/services/api'
import { SelectorCuentaContable } from '../components/SelectorCuentaContable'
import type { PlanCuentas } from '../types/plan-cuentas.types'

const CONT_API = '/contabilidad'

interface SaldoApertura {
  cuenta: PlanCuentas | null   // objeto completo seleccionado
  debito: number
  credito: number
}

interface EstadoVigencia {
  inicializada: boolean
  comprobante_apertura?: {
    id: number
    numero: string
    fecha: string
  }
  periodos_generados: number
}

const formatCOP = (v: number) =>
  v.toLocaleString('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 })

const ContabilidadInicialPage: React.FC = () => {
  const navigate = useNavigate()
  const { vigenciaActual } = useVigenciaContext()
  const anio = vigenciaActual?.anio ?? new Date().getFullYear()

  const [estado, setEstado] = useState<EstadoVigencia | null>(null)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [saldos, setSaldos] = useState<SaldoApertura[]>([
    { cuenta: null, debito: 0, credito: 0 },
  ])

  const totalDebitos = saldos.reduce((s, r) => s + (r.debito || 0), 0)
  const totalCreditos = saldos.reduce((s, r) => s + (r.credito || 0), 0)
  const cuadrado = Math.abs(totalDebitos - totalCreditos) < 0.01

  // Verificar estado de la vigencia
  useEffect(() => {
    const verificar = async () => {
      setLoading(true)
      try {
        const resp = await api.get(
          `${CONT_API}/contabilidad-inicial/estado_vigencia/?vigencia=${anio}`
        )
        setEstado(resp.data)
      } catch {
        // Si falla, asumimos no inicializada
        setEstado({ inicializada: false, periodos_generados: 0 })
      } finally {
        setLoading(false)
      }
    }
    verificar()
  }, [anio])

  const agregarFila = () => {
    setSaldos((prev) => [...prev, { cuenta: null, debito: 0, credito: 0 }])
  }

  const eliminarFila = (idx: number) => {
    setSaldos((prev) => prev.filter((_, i) => i !== idx))
  }

  const setCuenta = (idx: number, cuenta: PlanCuentas | null) => {
    setSaldos((prev) => prev.map((row, i) => (i === idx ? { ...row, cuenta } : row)))
  }

  const setImporte = (idx: number, campo: 'debito' | 'credito', valor: number) => {
    setSaldos((prev) => prev.map((row, i) => (i === idx ? { ...row, [campo]: valor } : row)))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!cuadrado) {
      toast.error('Los débitos deben ser iguales a los créditos (partida doble)')
      return
    }
    const sinCuenta = saldos.filter((s) => !s.cuenta)
    if (sinCuenta.length > 0) {
      toast.error('Todas las filas deben tener una cuenta seleccionada')
      return
    }
    const sinMovimiento = saldos.filter(
      (s) => s.debito === 0 && s.credito === 0
    )
    if (sinMovimiento.length > 0) {
      toast.error('Cada fila debe tener un valor mayor a cero en débito o crédito')
      return
    }
    setSubmitting(true)
    try {
      const payload = {
        vigencia: anio,
        saldos_apertura: saldos.map((s) => ({
          cuenta_id: s.cuenta!.id,
          debito: s.debito,
          credito: s.credito,
        })),
      }
      await api.post(`${CONT_API}/contabilidad-inicial/inicializar/`, payload)
      toast.success(`Contabilidad de la vigencia ${anio} inicializada correctamente`)
      // Recargar estado
      const resp = await api.get(
        `${CONT_API}/contabilidad-inicial/estado_vigencia/?vigencia=${anio}`
      )
      setEstado(resp.data)
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { message?: string } } })?.response?.data?.message
      toast.error(msg || 'Error al inicializar la contabilidad')
    } finally {
      setSubmitting(false)
    }
  }

  const INP = 'w-full bg-[#0F0F0F] border border-neutral-800 rounded px-2.5 py-1.5 text-[13px] text-neutral-200 outline-none focus:border-violet-500 transition-colors'
  const CARD = 'bg-neutral-900 border border-neutral-800 rounded-lg'

  if (loading) {
    return (
      <div className="p-6 text-neutral-200 flex items-center justify-center min-h-[400px]">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-solid border-violet-400 border-r-transparent" />
      </div>
    )
  }

  return (
    <div className="p-6 text-neutral-200 space-y-6 max-w-5xl">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="h-3 w-3 rounded-full inline-block bg-violet-400" />
            <span className="font-mono text-[10px] font-bold tracking-widest text-violet-400">
              CONTABILIDAD / APERTURA
            </span>
          </div>
          <h1 className="text-2xl font-black text-white">
            Contabilidad Inicial
          </h1>
          <p className="text-sm mt-1 text-neutral-500">
            Apertura de la vigencia fiscal {anio} — Comprobante de saldos iniciales
          </p>
        </div>
        <button
          onClick={() => navigate('/dashboard/contabilidad')}
          className="text-xs px-3 py-1.5 rounded border border-neutral-800 text-neutral-500 transition-colors"
        >
          ← Volver
        </button>
      </div>

      {/* Estado */}
      {estado?.inicializada ? (
        <div className="rounded-lg p-5 bg-green-950/10 border border-green-500/30">
          <div className="flex items-center gap-3">
            <span className="text-2xl">✅</span>
            <div>
              <p className="font-bold text-sm text-green-400">
                Vigencia {anio} ya está inicializada
              </p>
              <p className="text-xs mt-0.5 text-neutral-500">
                Comprobante de apertura:{' '}
                <strong>{estado.comprobante_apertura?.numero}</strong>{' '}
                — {estado.periodos_generados} períodos generados
              </p>
            </div>
          </div>
        </div>
      ) : (
        <div className="rounded-lg p-4 bg-orange-950/10 border border-orange-500/30">
          <p className="text-sm font-semibold text-orange-400">
            ⚠ La vigencia {anio} aún no ha sido inicializada
          </p>
          <p className="text-xs mt-1 text-neutral-500">
            Complete el formulario a continuación para crear los 12 períodos contables y el comprobante de apertura.
          </p>
        </div>
      )}

      {/* Formulario (solo si no está inicializada) */}
      {!estado?.inicializada && (
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Info */}
          <div className={`${CARD} p-5`}>
            <h2 className="font-bold text-sm mb-3 text-white">
              Instrucciones
            </h2>
            <ul className="text-xs space-y-1 text-neutral-500">
              <li>• Ingrese los saldos de cada cuenta que tiene al inicio de la vigencia {anio}.</li>
              <li>• La suma de débitos debe ser igual a la suma de créditos (partida doble).</li>
              <li>• Solo se permiten cuentas de clase 1 (Activo), 2 (Pasivo) y 3 (Patrimonio).</li>
              <li>• Al confirmar, se crearán los 12 períodos contables y el comprobante de apertura.</li>
            </ul>
          </div>

          {/* Tabla de saldos */}
          <div className={`${CARD} overflow-x-auto`}>
            <div className="p-4 border-b border-neutral-800">
              <h2 className="font-bold text-sm text-white">
                Saldos de Apertura
              </h2>
            </div>
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-violet-950/5">
                  <th className="px-4 py-2 text-left font-mono text-[10px] tracking-widest text-neutral-500"
                    colSpan={2}>
                    CUENTA CONTABLE
                  </th>
                  <th className="px-4 py-2 text-right font-mono text-[10px] tracking-widest text-neutral-500">
                    DÉBITO ($)
                  </th>
                  <th className="px-4 py-2 text-right font-mono text-[10px] tracking-widest text-neutral-500">
                    CRÉDITO ($)
                  </th>
                  <th className="px-2 py-2" />
                </tr>
              </thead>
              <tbody>
                {saldos.map((row, idx) => (
                  <tr key={idx} className="border-t border-neutral-800">
                    {/* Selector de cuenta — ocupa 2 columnas lógicas */}
                    <td className="px-4 py-2" colSpan={2}>
                      <SelectorCuentaContable
                        value={row.cuenta}
                        onChange={(cuenta) => setCuenta(idx, cuenta)}
                        soloMovimiento={false}
                        placeholder="Buscar cuenta contable..."
                      />
                    </td>
                    <td className="px-4 py-2">
                      <input
                        className={`${INP} text-right`}
                        type="number"
                        min="0"
                        step="0.01"
                        placeholder="0"
                        value={row.debito || ''}
                        onChange={(e) => setImporte(idx, 'debito', parseFloat(e.target.value) || 0)}
                      />
                    </td>
                    <td className="px-4 py-2">
                      <input
                        className={`${INP} text-right`}
                        type="number"
                        min="0"
                        step="0.01"
                        placeholder="0"
                        value={row.credito || ''}
                        onChange={(e) => setImporte(idx, 'credito', parseFloat(e.target.value) || 0)}
                      />
                    </td>
                    <td className="px-2 py-2">
                      {saldos.length > 1 && (
                        <button
                          type="button"
                          onClick={() => eliminarFila(idx)}
                          className="text-xs px-2 py-1 rounded text-red-500 bg-red-950/20"
                        >
                          ×
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="border-t border-neutral-800 font-bold bg-violet-950/5">
                  <td className="px-4 py-3 text-xs text-violet-400" colSpan={2}>
                    TOTALES
                  </td>
                  <td className="px-4 py-3 text-right text-xs text-blue-400">
                    {formatCOP(totalDebitos)}
                  </td>
                  <td className={`px-4 py-3 text-right text-xs ${cuadrado ? 'text-green-400' : 'text-red-500'}`}>
                    {formatCOP(totalCreditos)}
                  </td>
                  <td />
                </tr>
                <tr>
                  <td colSpan={5} className="px-4 py-2">
                    <div className="flex items-center justify-between">
                      <button
                        type="button"
                        onClick={agregarFila}
                        className="text-xs px-3 py-1.5 rounded border border-violet-400 text-violet-400 bg-violet-950/10 transition-colors"
                      >
                        + Agregar fila
                      </button>
                      {cuadrado ? (
                        <span className="text-xs text-green-400">
                          ✓ Partida doble cuadrada
                        </span>
                      ) : (
                        <span className="text-xs text-red-500">
                          ✗ Diferencia: {formatCOP(Math.abs(totalDebitos - totalCreditos))}
                        </span>
                      )}
                    </div>
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>

          {/* Submit */}
          <div className="flex gap-3">
            <button
              type="submit"
              disabled={submitting || !cuadrado}
              className={`px-6 py-2.5 rounded font-bold text-sm transition-colors disabled:opacity-50 ${
                cuadrado ? 'bg-violet-400 text-neutral-950' : 'bg-neutral-800 text-neutral-500'
              }`}
            >
              {submitting ? 'Inicializando...' : `Inicializar Vigencia ${anio}`}
            </button>
            <button
              type="button"
              onClick={() => navigate('/dashboard/contabilidad')}
              className="px-4 py-2.5 rounded text-sm border border-neutral-800 text-neutral-500 transition-colors"
            >
              Cancelar
            </button>
          </div>
        </form>
      )}
    </div>
  )
}

export default ContabilidadInicialPage
