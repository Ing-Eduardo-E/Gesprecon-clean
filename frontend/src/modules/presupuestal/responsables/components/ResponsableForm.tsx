import React, { useEffect, useState } from 'react'
import { Dialog, DialogContent, DialogHeader, DialogFooter, DialogTitle, DialogDescription } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { Switch } from '@/components/ui/switch'
import type { ResponsableCreateUpdate, TipoResponsableOption } from '../types/responsables.types'
import { beneficiariosService } from '@/modules/beneficiarios/services/beneficiariosService'
import { responsablesService } from '../services/responsables.service'
import { logger } from '@/utils/logger'

interface Props {
  open: boolean
  onClose: () => void
  onSave: (payload: ResponsableCreateUpdate) => Promise<void>
  initial?: Partial<ResponsableCreateUpdate>
}

type RolKey = keyof {
  [K in keyof ResponsableCreateUpdate as ResponsableCreateUpdate[K] extends string | null | undefined ? K : never]: true
}

const ROLES_OPCIONES = [
  { value: '', label: 'Ninguno', pillCls: 'border-gray-300 text-gray-500', activeCls: 'bg-gray-200 text-gray-700 border-gray-400 font-semibold' },
  { value: 'ELABORO', label: 'Elaboró', pillCls: 'border-blue-300 text-blue-600', activeCls: 'bg-blue-600 text-white border-blue-600 font-semibold' },
  { value: 'REVISO', label: 'Revisó', pillCls: 'border-amber-400 text-amber-600', activeCls: 'bg-amber-500 text-white border-amber-500 font-semibold' },
  { value: 'APROBO', label: 'Aprobó', pillCls: 'border-emerald-400 text-emerald-600', activeCls: 'bg-emerald-600 text-white border-emerald-600 font-semibold' },
] as const

const EMPTY_FORM: ResponsableCreateUpdate = {
  tipo_responsable: '',
  nombre_manual: '',
  cargo_manual: '',
  beneficiario: null,
  // Presupuestal
  roles_cdp: null,
  roles_rp: null,
  roles_obligacion: null,
  roles_pago: null,
  // Contabilidad
  roles_comprobante_egreso: null,
  roles_comprobante_pila: null,
  // Nómina
  roles_nomina: null,
  roles_liquidacion_laboral: null,
  roles_prima_cesantias: null,
  // Contratación
  roles_estudio_previo: null,
  roles_contrato: null,
  roles_acta_inicio: null,
  roles_informe_supervision: null,
  roles_acta_liquidacion_contrato: null,
  // Comercial
  roles_factura_comercial: null,
  roles_acuerdo_pago: null,
  es_activo: true,
  orden_visualizacion: 0,
  observaciones: '',
}

// ─── Secciones y documentos por módulo ─────────────────────────────────────────
const MODULOS = [
  {
    id: 'presupuestal',
    label: 'PRESUPUESTAL',
    borderCls: 'border-l-blue-500',
    badgeCls: 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300',
    documentos: [
      { campo: 'roles_cdp' as RolKey, label: 'CDP', desc: 'Certificado de Disponibilidad Presupuestal' },
      { campo: 'roles_rp' as RolKey, label: 'RP', desc: 'Registro Presupuestal' },
      { campo: 'roles_obligacion' as RolKey, label: 'Obligación', desc: 'Obligación Presupuestal' },
      { campo: 'roles_pago' as RolKey, label: 'Pago', desc: 'Orden de Pago' },
    ],
  },
  {
    id: 'contabilidad',
    label: 'CONTABILIDAD',
    borderCls: 'border-l-emerald-500',
    badgeCls: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300',
    documentos: [
      { campo: 'roles_comprobante_egreso' as RolKey, label: 'Comp. Egreso', desc: 'Comprobante de Egreso' },
      { campo: 'roles_comprobante_pila' as RolKey, label: 'Comp. PILA', desc: 'Comprobante PILA' },
    ],
  },
  {
    id: 'nomina',
    label: 'NÓMINA',
    borderCls: 'border-l-violet-500',
    badgeCls: 'bg-violet-100 text-violet-800 dark:bg-violet-900/40 dark:text-violet-300',
    documentos: [
      { campo: 'roles_nomina' as RolKey, label: 'Colilla', desc: 'Colilla de Nómina' },
      { campo: 'roles_liquidacion_laboral' as RolKey, label: 'Liquidación', desc: 'Liquidación Laboral' },
      { campo: 'roles_prima_cesantias' as RolKey, label: 'Prima y Cesantías', desc: 'Prima y Cesantías' },
    ],
  },
  {
    id: 'contratacion',
    label: 'CONTRATACIÓN',
    borderCls: 'border-l-amber-500',
    badgeCls: 'bg-amber-100 text-amber-800 dark:bg-amber-900/40 dark:text-amber-300',
    documentos: [
      { campo: 'roles_estudio_previo' as RolKey, label: 'Estudio Previo', desc: 'Estudio Previo' },
      { campo: 'roles_contrato' as RolKey, label: 'Contrato', desc: 'Contrato / Minuta' },
      { campo: 'roles_acta_inicio' as RolKey, label: 'Acta Inicio', desc: 'Acta de Inicio' },
      { campo: 'roles_informe_supervision' as RolKey, label: 'Supervisión', desc: 'Informe de Supervisión' },
      { campo: 'roles_acta_liquidacion_contrato' as RolKey, label: 'Liq. Contrato', desc: 'Acta de Liquidación de Contrato' },
    ],
  },
  {
    id: 'comercial',
    label: 'COMERCIAL',
    borderCls: 'border-l-rose-500',
    badgeCls: 'bg-rose-100 text-rose-800 dark:bg-rose-900/40 dark:text-rose-300',
    documentos: [
      { campo: 'roles_factura_comercial' as RolKey, label: 'Factura', desc: 'Factura de Servicios' },
      { campo: 'roles_acuerdo_pago' as RolKey, label: 'Acuerdo Pago', desc: 'Acuerdo de Pago' },
    ],
  },
]

// ─── Componente Pill Radio ──────────────────────────────────────────────────────
const PillRadio = ({
  rolKey,
  value,
  onChange,
}: {
  rolKey: RolKey
  value: string | null | undefined
  onChange: (campo: RolKey, val: string | null) => void
}) => (
  <div className="flex gap-1 flex-wrap">
    {ROLES_OPCIONES.map((opcion) => {
      const isActive = (value || '') === opcion.value
      return (
        <button
          key={`${String(rolKey)}-${opcion.value}`}
          type="button"
          onClick={() => onChange(rolKey, opcion.value || null)}
          className={[
            'px-2.5 py-0.5 rounded-full text-xs border transition-all duration-150 cursor-pointer select-none',
            isActive ? opcion.activeCls : `${opcion.pillCls} bg-transparent hover:bg-gray-50 dark:hover:bg-gray-800`,
          ].join(' ')}
        >
          {opcion.label}
        </button>
      )
    })}
  </div>
)

// ─── Componente principal ───────────────────────────────────────────────────────
export const ResponsableForm: React.FC<Props> = ({ open, onClose, onSave, initial }) => {
  const [beneficiarios, setBeneficiarios] = useState<Array<{ id: number; nombre_completo: string }>>([])
  const [tipos, setTipos] = useState<TipoResponsableOption[]>([])
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState<ResponsableCreateUpdate>({ ...EMPTY_FORM })

  useEffect(() => {
    responsablesService.tipos().then(setTipos).catch(console.error)
    beneficiariosService.listarResponsables()
      .then((res) => {
        const mapped = (res || [])
          .map((b: unknown) => {
            const obj = b as Record<string, unknown>
            const id = typeof obj.id === 'number' ? obj.id : 0
            let nombreCompleto = ''
            if (typeof obj.nombre_completo === 'string' && obj.nombre_completo.trim()) {
              nombreCompleto = obj.nombre_completo.trim()
            } else {
              const nombre = typeof obj.primer_nombre === 'string' ? obj.primer_nombre.trim() : ''
              const apellido = typeof obj.primer_apellido === 'string' ? obj.primer_apellido.trim() : ''
              nombreCompleto = `${nombre} ${apellido}`.trim()
            }
            return { id, nombre_completo: nombreCompleto }
          })
          .filter((b: { id: number; nombre_completo: string }) => b.id > 0 && b.nombre_completo.length > 0)
        setBeneficiarios(mapped)
      })
      .catch(() => setBeneficiarios([]))
  }, [])

  useEffect(() => {
    if (initial) {
      setForm({ ...EMPTY_FORM, ...initial })
    } else {
      setForm({ ...EMPTY_FORM })
    }
  }, [initial, open])

  const handleChange = (field: keyof ResponsableCreateUpdate, value: string | number | null | boolean) => {
    setForm((f) => ({ ...f, [field]: value }))
  }

  const setRol = (campo: RolKey, val: string | null) => {
    setForm((f) => ({ ...f, [campo]: val }))
  }

  const submit = async () => {
    setSaving(true)
    try {
      const cleanPayload: ResponsableCreateUpdate = {
        tipo_responsable: form.tipo_responsable,
        es_activo: form.es_activo ?? true,
        orden_visualizacion: form.orden_visualizacion ?? 0,
        // Presupuestal
        roles_cdp: form.roles_cdp || null,
        roles_rp: form.roles_rp || null,
        roles_obligacion: form.roles_obligacion || null,
        roles_pago: form.roles_pago || null,
        // Contabilidad
        roles_comprobante_egreso: form.roles_comprobante_egreso || null,
        roles_comprobante_pila: form.roles_comprobante_pila || null,
        // Nómina
        roles_nomina: form.roles_nomina || null,
        roles_liquidacion_laboral: form.roles_liquidacion_laboral || null,
        roles_prima_cesantias: form.roles_prima_cesantias || null,
        // Contratación
        roles_estudio_previo: form.roles_estudio_previo || null,
        roles_contrato: form.roles_contrato || null,
        roles_acta_inicio: form.roles_acta_inicio || null,
        roles_informe_supervision: form.roles_informe_supervision || null,
        roles_acta_liquidacion_contrato: form.roles_acta_liquidacion_contrato || null,
        // Comercial
        roles_factura_comercial: form.roles_factura_comercial || null,
        roles_acuerdo_pago: form.roles_acuerdo_pago || null,
      }
      if (form.nombre_manual?.trim()) cleanPayload.nombre_manual = form.nombre_manual.trim()
      if (form.cargo_manual?.trim()) cleanPayload.cargo_manual = form.cargo_manual.trim()
      if (form.beneficiario && form.beneficiario > 0) cleanPayload.beneficiario = form.beneficiario
      if (form.observaciones?.trim()) cleanPayload.observaciones = form.observaciones.trim()
      await onSave(cleanPayload)
    } catch (e) {
      logger.error('Error en submit:', e)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={(v) => { if (!v) onClose() }}>
      <DialogContent className="bg-[#f9f9fd] dark:bg-gray-900 max-w-2xl p-0 gap-0 overflow-hidden rounded-xl shadow-[0_10px_30px_-5px_rgba(25,28,30,0.12)]">

        {/* Header */}
        <DialogHeader className="px-6 pt-5 pb-4 bg-white dark:bg-gray-950 border-b border-gray-100 dark:border-gray-800">
          <DialogTitle className="text-[#191c1e] dark:text-gray-100 text-lg font-semibold tracking-tight">
            {initial?.tipo_responsable ? 'Editar Responsable' : 'Configurar Responsable de Firma'}
          </DialogTitle>
          <DialogDescription className="text-[#424752] dark:text-gray-400 text-sm mt-0.5">
            Define el rol que esta persona tiene en cada documento del sistema
          </DialogDescription>
        </DialogHeader>

        {/* Contenido scrollable */}
        <div className="overflow-y-auto max-h-[70vh] px-6 py-4 space-y-5">

          {/* ── Identidad ────────────────────────────────────────────── */}
          <section className="bg-white dark:bg-gray-950 rounded-lg p-4 shadow-sm space-y-3">
            <h3 className="text-xs font-bold uppercase tracking-widest text-[#424752] dark:text-gray-400">Identidad</h3>

            <div>
              <Label className="text-xs text-[#424752] dark:text-gray-400 mb-1 block">Tipo de Responsable *</Label>
              <Select value={form.tipo_responsable} onValueChange={(v) => handleChange('tipo_responsable', v)}>
                <SelectTrigger className="bg-[#e7e8eb] dark:bg-gray-800 border-0 focus:ring-1 focus:ring-blue-500 h-9">
                  <SelectValue placeholder="Seleccionar tipo" />
                </SelectTrigger>
                <SelectContent>
                  {tipos.map((t) => (
                    <SelectItem key={t.value} value={t.value}>{t.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <Label className="text-xs text-[#424752] dark:text-gray-400 mb-1 block">Nombre Completo</Label>
                <Input
                  value={form.nombre_manual || ''}
                  onChange={(e) => handleChange('nombre_manual', e.target.value)}
                  placeholder="Ej: Dr. Juan Pérez García"
                  className="bg-[#e7e8eb] dark:bg-gray-800 border-0 focus-visible:ring-1 focus-visible:ring-blue-500 h-9"
                />
              </div>
              <div>
                <Label className="text-xs text-[#424752] dark:text-gray-400 mb-1 block">Cargo</Label>
                <Input
                  value={form.cargo_manual || ''}
                  onChange={(e) => handleChange('cargo_manual', e.target.value)}
                  placeholder="Ej: Personero Municipal"
                  className="bg-[#e7e8eb] dark:bg-gray-800 border-0 focus-visible:ring-1 focus-visible:ring-blue-500 h-9"
                />
              </div>
            </div>

            <div>
              <Label className="text-xs text-[#424752] dark:text-gray-400 mb-1 block">Empleado / Contratista vinculado</Label>
              <Select
                value={form.beneficiario && form.beneficiario > 0 ? String(form.beneficiario) : ''}
                onValueChange={(v) => handleChange('beneficiario', v ? Number(v) : null)}
              >
                <SelectTrigger className="bg-[#e7e8eb] dark:bg-gray-800 border-0 focus:ring-1 focus:ring-blue-500 h-9">
                  <SelectValue placeholder="Buscar empleado o contratista..." />
                </SelectTrigger>
                <SelectContent>
                  {beneficiarios.map((b) => (
                    <SelectItem key={b.id} value={String(b.id)}>{b.nombre_completo}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </section>

          {/* ── Permisos de Firma por Módulo ─────────────────────────── */}
          <section className="space-y-3">
            <h3 className="text-xs font-bold uppercase tracking-widest text-[#424752] dark:text-gray-400 px-1">
              Permisos de Firma por Módulo
            </h3>

            {MODULOS.map((modulo) => (
              <div
                key={modulo.id}
                className={`bg-white dark:bg-gray-950 rounded-lg border-l-4 ${modulo.borderCls} shadow-sm overflow-hidden`}
              >
                {/* Badge del módulo */}
                <div className="px-4 py-2 flex items-center gap-2 border-b border-gray-50 dark:border-gray-800">
                  <span className={`text-[10px] font-bold uppercase tracking-widest px-2 py-0.5 rounded-full ${modulo.badgeCls}`}>
                    {modulo.label}
                  </span>
                </div>

                {/* Filas de documentos */}
                <div className="divide-y divide-gray-50 dark:divide-gray-800">
                  {modulo.documentos.map((doc, idx) => (
                    <div
                      key={doc.campo}
                      className={[
                        'flex items-center justify-between px-4 py-2.5 gap-3',
                        idx % 2 === 1 ? 'bg-[#f9f9fd] dark:bg-gray-900/50' : '',
                      ].join(' ')}
                    >
                      <div className="min-w-0 flex-1">
                        <span className="text-xs font-medium text-[#191c1e] dark:text-gray-200 block truncate">
                          {doc.desc}
                        </span>
                      </div>
                      <PillRadio
                        rolKey={doc.campo}
                        value={form[doc.campo] as string | null | undefined}
                        onChange={setRol}
                      />
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </section>

          {/* ── Opciones adicionales ──────────────────────────────────── */}
          <section className="bg-white dark:bg-gray-950 rounded-lg p-4 shadow-sm space-y-3">
            <div>
              <Label className="text-xs text-[#424752] dark:text-gray-400 mb-1 block">Observaciones</Label>
              <Textarea
                value={form.observaciones || ''}
                onChange={(e) => handleChange('observaciones', e.target.value)}
                placeholder="Notas adicionales sobre este responsable..."
                className="bg-[#e7e8eb] dark:bg-gray-800 border-0 focus-visible:ring-1 focus-visible:ring-blue-500 resize-none text-sm"
                rows={2}
              />
            </div>

            <div className="flex items-center justify-between pt-1">
              <div>
                <p className="text-sm font-medium text-[#191c1e] dark:text-gray-200">Responsable activo</p>
                <p className="text-xs text-[#424752] dark:text-gray-400">Habilita o deshabilita en los flujos de firma</p>
              </div>
              <Switch
                checked={form.es_activo ?? true}
                onCheckedChange={(checked) => handleChange('es_activo', checked)}
              />
            </div>
          </section>

        </div>

        {/* Footer */}
        <DialogFooter className="px-6 py-4 bg-white dark:bg-gray-950 border-t border-gray-100 dark:border-gray-800">
          <div className="flex gap-2 justify-end w-full">
            <Button
              variant="outline"
              onClick={onClose}
              disabled={saving}
              className="border-gray-300 text-[#424752] hover:bg-gray-50"
            >
              Cancelar
            </Button>
            <Button
              onClick={submit}
              disabled={saving}
              className="bg-gradient-to-br from-[#003f87] to-[#0056b3] text-white hover:from-[#003070] hover:to-[#004a9e] border-0"
            >
              {saving ? 'Guardando...' : 'Guardar Cambios'}
            </Button>
          </div>
        </DialogFooter>

      </DialogContent>
    </Dialog>
  )
}

export default ResponsableForm
