import React, { useMemo } from 'react'
import { DataTable } from '@/components/ui/data-table'
import { Badge } from '@/components/ui/badge'
import type { ResponsableLista } from '../types/responsables.types'

interface Props {
  data: ResponsableLista[]
  onEdit: (registros: ResponsableLista[]) => void
  onDelete: (registros: ResponsableLista[]) => void
  isLoading?: boolean
}

interface ResponsableAgrupado {
  id: string
  tipo_responsable: string
  tipo_responsable_display: string
  nombre_completo: string
  cargo: string
  beneficiario_id?: number
  es_activo: boolean
  roles: {
    cdp: string[]
    rp: string[]
    obligacion: string[]
    pago: string[]
  }
  modulosActivos: string[]
  registros: ResponsableLista[]
}

/** Determina qué módulos tiene activos un registro (al menos un campo rol_en_* con valor) */
function calcularModulosActivos(r: ResponsableLista): string[] {
  const modulos: string[] = []
  const tiene = (...campos: (keyof ResponsableLista)[]) =>
    campos.some((c) => r[c] && r[c] !== null && r[c] !== '')

  if (tiene('rol_en_cdp', 'rol_en_rp', 'rol_en_obligacion', 'rol_en_pago'))
    modulos.push('Presupuestal')
  if (tiene('rol_en_comprobante_egreso', 'rol_en_comprobante_pila'))
    modulos.push('Contabilidad')
  if (tiene('rol_en_nomina', 'rol_en_liquidacion_laboral', 'rol_en_prima_cesantias'))
    modulos.push('Nómina')
  if (
    tiene(
      'rol_en_estudio_previo', 'rol_en_contrato', 'rol_en_acta_inicio',
      'rol_en_informe_supervision', 'rol_en_acta_liquidacion_contrato'
    )
  )
    modulos.push('Contratación')
  if (tiene('rol_en_factura_comercial', 'rol_en_acuerdo_pago'))
    modulos.push('Comercial')
  return modulos
}

const MODULO_COLORS: Record<string, string> = {
  Presupuestal: 'bg-blue-100 text-blue-800 border-blue-300',
  Contabilidad: 'bg-emerald-100 text-emerald-800 border-emerald-300',
  'Nómina': 'bg-violet-100 text-violet-800 border-violet-300',
  'Contratación': 'bg-amber-100 text-amber-800 border-amber-300',
  Comercial: 'bg-rose-100 text-rose-800 border-rose-300',
}

export const ListaResponsables: React.FC<Props> = ({ data, onEdit, onDelete, isLoading }) => {
  const responsablesAgrupados = useMemo(() => {
    const grupos = new Map<string, ResponsableAgrupado>()

    data.forEach((registro) => {
      const nombre = registro.nombre_completo || registro.nombre_manual || registro.beneficiario?.nombre_completo || ''
      const tipo = registro.tipo_responsable
      const beneficiarioId = registro.beneficiario?.id || 0
      const clave = `${tipo}-${nombre}-${beneficiarioId}`

      if (!grupos.has(clave)) {
        grupos.set(clave, {
          id: clave,
          tipo_responsable: registro.tipo_responsable,
          tipo_responsable_display: registro.tipo_responsable_display || registro.tipo_responsable,
          nombre_completo: nombre,
          cargo: registro.cargo || registro.cargo_manual || '',
          beneficiario_id: registro.beneficiario?.id,
          es_activo: registro.es_activo,
          roles: { cdp: [], rp: [], obligacion: [], pago: [] },
          modulosActivos: [],
          registros: [],
        })
      }

      const grupo = grupos.get(clave)!

      // Roles presupuestales
      if (registro.rol_en_cdp) {
        const d = registro.rol_en_cdp_display || registro.rol_en_cdp
        if (!grupo.roles.cdp.includes(d)) grupo.roles.cdp.push(d)
      }
      if (registro.rol_en_rp) {
        const d = registro.rol_en_rp_display || registro.rol_en_rp
        if (!grupo.roles.rp.includes(d)) grupo.roles.rp.push(d)
      }
      if (registro.rol_en_obligacion) {
        const d = registro.rol_en_obligacion_display || registro.rol_en_obligacion
        if (!grupo.roles.obligacion.includes(d)) grupo.roles.obligacion.push(d)
      }
      if (registro.rol_en_pago) {
        const d = registro.rol_en_pago_display || registro.rol_en_pago
        if (!grupo.roles.pago.includes(d)) grupo.roles.pago.push(d)
      }

      // Módulos activos (acumulativo del grupo)
      for (const mod of calcularModulosActivos(registro)) {
        if (!grupo.modulosActivos.includes(mod)) grupo.modulosActivos.push(mod)
      }

      grupo.registros.push(registro)
    })

    return Array.from(grupos.values())
  }, [data])

  const columns = [
    {
      key: 'tipo_responsable_display' as const,
      label: 'Tipo',
      render: (v: string) => v || '-',
    },
    {
      key: 'nombre_completo' as const,
      label: 'Nombre',
      render: (v: string) => v || '-',
    },
    {
      key: 'cargo' as const,
      label: 'Cargo',
      render: (v: string) => v || '-',
    },
    {
      key: 'modulosActivos' as const,
      label: 'Módulos',
      render: (_v: unknown, row: ResponsableAgrupado) =>
        row.modulosActivos.length > 0 ? (
          <div className="flex flex-wrap gap-1">
            {row.modulosActivos.map((m) => (
              <Badge key={m} variant="outline" className={`text-xs ${MODULO_COLORS[m] ?? ''}`}>
                {m}
              </Badge>
            ))}
          </div>
        ) : (
          '-'
        ),
    },
    {
      key: 'roles' as const,
      label: 'Roles Presupuestales',
      render: (_v: unknown, row: ResponsableAgrupado) => {
        const badges = []
        if (row.roles.cdp.length > 0)
          badges.push(<Badge key="cdp" variant="outline" className="bg-blue-50 text-blue-700 border-blue-200 text-xs">CDP: {row.roles.cdp.join(', ')}</Badge>)
        if (row.roles.rp.length > 0)
          badges.push(<Badge key="rp" variant="outline" className="bg-green-50 text-green-700 border-green-200 text-xs">RP: {row.roles.rp.join(', ')}</Badge>)
        if (row.roles.obligacion.length > 0)
          badges.push(<Badge key="ob" variant="outline" className="bg-yellow-50 text-yellow-700 border-yellow-200 text-xs">OB: {row.roles.obligacion.join(', ')}</Badge>)
        if (row.roles.pago.length > 0)
          badges.push(<Badge key="pg" variant="outline" className="bg-purple-50 text-purple-700 border-purple-200 text-xs">PG: {row.roles.pago.join(', ')}</Badge>)
        return badges.length > 0 ? <div className="flex flex-wrap gap-1">{badges}</div> : '-'
      },
    },
    {
      key: 'es_activo' as const,
      label: 'Activo',
      render: (v: boolean) => (v ? 'Sí' : 'No'),
    },
  ]

  return (
    <div>
      <DataTable
        title="Responsables de Documentos"
        description="Configuración de responsables para firma de documentos en todos los módulos"
        data={responsablesAgrupados}
        columns={columns}
        actions={{
          edit: (row: ResponsableAgrupado) => onEdit(row.registros),
          delete: (row: ResponsableAgrupado) => onDelete(row.registros),
        }}
        isLoading={isLoading}
      />
    </div>
  )
}

export default ListaResponsables
