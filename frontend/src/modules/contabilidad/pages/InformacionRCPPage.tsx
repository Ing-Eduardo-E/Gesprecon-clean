/**
 * InformacionRCPPage
 * Parametrización de la entidad para RCP-CGN.
 * GET + PATCH a /parametrizacion/mi_entidad/
 */

import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import api from '@/services/api'

const CONT_API = '/contabilidad'

const MARCO_OPTIONS = [
  { value: 'ENTIDADES_GOBIERNO', label: 'Marco Normativo para Entidades de Gobierno (Res. 414/2014)' },
  { value: 'EICE', label: 'Marco Normativo para Empresas EICE (Res. 533/2015)' },
  { value: 'LIQUIDACION', label: 'Marco Normativo para Entidades en Liquidación' },
]

interface FormData {
  marco_normativo: string
  codigo_chip: string
  contador: string
  tarjeta_profesional_contador: string
  representante_legal: string
  cargo_representante: string
  municipio: string
  departamento: string
  mes_inicio_vigencia: number
}

const EMPTY_FORM: FormData = {
  marco_normativo: 'ENTIDADES_GOBIERNO',
  codigo_chip: '',
  contador: '',
  tarjeta_profesional_contador: '',
  representante_legal: '',
  cargo_representante: '',
  municipio: '',
  departamento: '',
  mes_inicio_vigencia: 1,
}

const CLS = {
  card: 'bg-neutral-900 border border-neutral-800 rounded-lg',
  input: 'w-full bg-[#0F0F0F] border border-neutral-800 rounded px-2.5 py-1.5 text-[13px] text-neutral-200 outline-none focus:border-violet-500 transition-colors',
  label: 'block text-[11px] font-semibold mb-1 text-neutral-500 uppercase tracking-[0.05em]',
}

const InformacionRCPPage: React.FC = () => {
  const navigate = useNavigate()
  const [form, setForm] = useState<FormData>(EMPTY_FORM)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    const cargar = async () => {
      try {
        const { data } = await api.get(`${CONT_API}/parametrizacion/mi_entidad/`)
        setForm({
          marco_normativo: data.marco_normativo || 'ENTIDADES_GOBIERNO',
          codigo_chip: data.codigo_chip || '',
          contador: data.contador || '',
          tarjeta_profesional_contador: data.tarjeta_profesional_contador || '',
          representante_legal: data.representante_legal || '',
          cargo_representante: data.cargo_representante || '',
          municipio: data.municipio || '',
          departamento: data.departamento || '',
          mes_inicio_vigencia: data.mes_inicio_vigencia || 1,
        })
      } catch {
        toast.error('No se pudo cargar la parametrización')
      } finally {
        setLoading(false)
      }
    }
    cargar()
  }, [])

  const set = (field: keyof FormData, value: string | number) => {
    setForm((prev) => ({ ...prev, [field]: value }))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    try {
      await api.patch(`${CONT_API}/parametrizacion/mi_entidad/`, form)
      toast.success('Parametrización guardada correctamente')
    } catch {
      toast.error('Error al guardar la parametrización')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="p-6 text-neutral-200 flex items-center justify-center min-h-[400px]">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-solid border-violet-400 border-r-transparent" />
      </div>
    )
  }

  return (
    <div className="p-6 space-y-6 max-w-4xl text-neutral-200">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="h-3 w-3 rounded-full inline-block bg-slate-400" />
            <span className="font-mono text-[10px] font-bold tracking-widest text-slate-400">
              CONTABILIDAD / INFORMACIÓN RCP
            </span>
          </div>
          <h1 className="text-2xl font-black text-white">
            Información RCP
          </h1>
          <p className="text-sm mt-1 text-neutral-500">
            Parametrización de la entidad: código CHIP, marco normativo, contador y representante legal
          </p>
        </div>
        <button
          onClick={() => navigate('/dashboard/contabilidad')}
          className="text-xs px-3 py-1.5 rounded border border-neutral-800 text-neutral-500 hover:text-neutral-300 hover:border-neutral-600 transition-colors"
        >
          ← Volver
        </button>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        {/* Marco Normativo */}
        <div className={`${CLS.card} p-5 space-y-4`}>
          <h2 className="font-bold text-sm text-white">
            Marco Normativo
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="marco_normativo" className={CLS.label}>Marco Normativo Aplicable</label>
              <select
                id="marco_normativo"
                title="Marco Normativo Aplicable"
                className={CLS.input}
                value={form.marco_normativo}
                onChange={(e) => set('marco_normativo', e.target.value)}
              >
                {MARCO_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="codigo_chip" className={CLS.label}>Código CHIP</label>
              <input
                id="codigo_chip"
                className={CLS.input}
                value={form.codigo_chip}
                onChange={(e) => set('codigo_chip', e.target.value)}
                placeholder="Ej: 1234567"
              />
            </div>
          </div>
          <div className="max-w-[240px]">
            <label htmlFor="mes_inicio_vigencia" className={CLS.label}>Mes de Inicio Vigencia Fiscal</label>
            <select
              id="mes_inicio_vigencia"
              title="Mes de Inicio Vigencia Fiscal"
              className={CLS.input}
              value={form.mes_inicio_vigencia}
              onChange={(e) => set('mes_inicio_vigencia', parseInt(e.target.value))}
            >
              {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
                <option key={m} value={m}>
                  {new Date(2000, m - 1).toLocaleString('es-CO', { month: 'long' })}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Contador Público */}
        <div className={`${CLS.card} p-5 space-y-4`}>
          <h2 className="font-bold text-sm text-white">
            Contador Público
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="contador" className={CLS.label}>Nombre del Contador</label>
              <input
                id="contador"
                className={CLS.input}
                value={form.contador}
                onChange={(e) => set('contador', e.target.value)}
                placeholder="Nombre completo del contador"
              />
            </div>
            <div>
              <label htmlFor="tarjeta_profesional" className={CLS.label}>Tarjeta Profesional</label>
              <input
                id="tarjeta_profesional"
                className={CLS.input}
                value={form.tarjeta_profesional_contador}
                onChange={(e) => set('tarjeta_profesional_contador', e.target.value)}
                placeholder="Ej: 123456-T"
              />
            </div>
          </div>
        </div>

        {/* Representante Legal */}
        <div className={`${CLS.card} p-5 space-y-4`}>
          <h2 className="font-bold text-sm text-white">
            Representante Legal
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="representante_legal" className={CLS.label}>Nombre del Representante Legal</label>
              <input
                id="representante_legal"
                className={CLS.input}
                value={form.representante_legal}
                onChange={(e) => set('representante_legal', e.target.value)}
                placeholder="Nombre completo"
              />
            </div>
            <div>
              <label htmlFor="cargo_representante" className={CLS.label}>Cargo</label>
              <input
                id="cargo_representante"
                className={CLS.input}
                value={form.cargo_representante}
                onChange={(e) => set('cargo_representante', e.target.value)}
                placeholder="Ej: Alcalde Municipal"
              />
            </div>
          </div>
        </div>

        {/* Ubicación */}
        <div className={`${CLS.card} p-5 space-y-4`}>
          <h2 className="font-bold text-sm text-white">
            Ubicación de la Entidad
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="municipio" className={CLS.label}>Municipio</label>
              <input
                id="municipio"
                className={CLS.input}
                value={form.municipio}
                onChange={(e) => set('municipio', e.target.value)}
                placeholder="Municipio"
              />
            </div>
            <div>
              <label htmlFor="departamento" className={CLS.label}>Departamento</label>
              <input
                id="departamento"
                className={CLS.input}
                value={form.departamento}
                onChange={(e) => set('departamento', e.target.value)}
                placeholder="Departamento"
              />
            </div>
          </div>
        </div>

        {/* Acciones */}
        <div className="flex gap-3">
          <button
            type="submit"
            disabled={saving}
            className="px-6 py-2.5 rounded font-bold text-sm bg-violet-400 text-neutral-950 hover:bg-violet-300 disabled:opacity-50 transition-colors"
          >
            {saving ? 'Guardando...' : 'Guardar Parametrización'}
          </button>
          <button
            type="button"
            onClick={() => navigate('/dashboard/contabilidad')}
            className="px-4 py-2.5 rounded text-sm border border-neutral-800 text-neutral-500 hover:text-neutral-300 hover:border-neutral-600 transition-colors"
          >
            Cancelar
          </button>
        </div>
      </form>
    </div>
  )
}

export default InformacionRCPPage
