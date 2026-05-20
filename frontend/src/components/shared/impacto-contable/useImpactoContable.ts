import { useQuery } from '@tanstack/react-query'
import api from '@/services/api'

export interface AsientoResumen {
  id: number
  cuenta_codigo: string
  cuenta_nombre: string
  debito: string
  credito: string
  detalle: string | null
  tercero_nombre?: string
  centro_costo_nombre?: string
}

export interface ComprobanteResumen {
  id: number
  numero: number
  fecha: string
  concepto: string
  estado: string
  tipo_codigo: string
  tipo_nombre: string
  referencia_modulo: string | null
  referencia_id: number | null
  total_debito: string
  total_credito: string
  diferencia: string
  asientos: AsientoResumen[]
}

async function fetchComprobantes(
  referenciaModulo: string,
  referenciaId: number
): Promise<ComprobanteResumen[]> {
  const { data } = await api.get('/contabilidad/comprobantes/', {
    params: {
      referencia_modulo: referenciaModulo,
      referencia_id: referenciaId,
      ordering: '-fecha,-numero',
    },
  })
  // DRF puede devolver paginated o array directo
  const results = data.results ?? data
  return results.map((c: Record<string, unknown>) => ({
    id: c.id,
    numero: c.numero,
    fecha: c.fecha,
    concepto: c.concepto,
    estado: c.estado,
    tipo_codigo: (c.tipo_detalle as Record<string, unknown>)?.codigo ?? '',
    tipo_nombre: (c.tipo_detalle as Record<string, unknown>)?.nombre ?? '',
    referencia_modulo: c.referencia_modulo,
    referencia_id: c.referencia_id,
    total_debito: String(c.total_debito ?? '0'),
    total_credito: String(c.total_credito ?? '0'),
    diferencia: String(c.diferencia ?? '0'),
    asientos: Array.isArray(c.asientos)
      ? (c.asientos as Record<string, unknown>[]).map((a) => ({
          id: a.id,
          cuenta_codigo: (a.cuenta_detalle as Record<string, unknown>)?.codigo ?? String(a.cuenta ?? ''),
          cuenta_nombre: (a.cuenta_detalle as Record<string, unknown>)?.denominacion ?? '',
          debito: String(a.debito ?? '0'),
          credito: String(a.credito ?? '0'),
          detalle: a.detalle as string | null,
          tercero_nombre: (a.tercero_detalle as Record<string, unknown>)?.nombre_completo as string | undefined,
          centro_costo_nombre: (a.centro_costo_detalle as Record<string, unknown>)?.nombre as string | undefined,
        }))
      : [],
  }))
}

export function useImpactoContable(
  referenciaModulo: string | undefined,
  referenciaId: number | undefined
) {
  return useQuery({
    queryKey: ['impacto-contable', referenciaModulo, referenciaId],
    queryFn: () => fetchComprobantes(referenciaModulo!, referenciaId!),
    enabled: !!referenciaModulo && !!referenciaId,
    staleTime: 30_000,
  })
}
