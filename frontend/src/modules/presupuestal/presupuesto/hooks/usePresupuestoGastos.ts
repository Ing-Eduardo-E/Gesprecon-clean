/**
 * Hook personalizado para gestión de datos de presupuesto de gastos
 * Migrado a TanStack Query
 */

import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { rubrosService } from '../services/rubrosService'
import { DisponibilidadService } from '../../disponibilidades/services/disponibilidadService'
import { TipoPresupuesto } from '../../shared/types/presupuestal.types'
import { useVigenciaContext } from '@/contexts/VigenciaContextDefinition'
import type { RubroPresupuestoGasto } from '../types/presupuesto.types'
import { logger } from '@/utils/logger'

export const presupuestoGastosQueryKeys = {
  all: ['presupuestal', 'presupuesto-gastos'] as const,
  list: (vigencia: unknown) => [...presupuestoGastosQueryKeys.all, 'list', vigencia] as const,
}

async function fetchRubrosConDisponibilidad(): Promise<RubroPresupuestoGasto[]> {
  const rubrosGasto = await rubrosService.obtenerRubros(TipoPresupuesto.GASTO)
  const rubrosFinales = rubrosGasto.filter(r => r.tipo === 'C')
  const rubrosConDisponibilidad: RubroPresupuestoGasto[] = []

  for (const rubro of rubrosFinales) {
    try {
      if (!rubro.id) continue

      const saldoDisponibilidadReal = await DisponibilidadService.consultarSaldoDisponibleReal(parseInt(rubro.id))

      const cdpsElaborados = saldoDisponibilidadReal.cdps_activos.elaborados.detalle || []
      const cdpsExpedidos = saldoDisponibilidadReal.cdps_activos.expedidos.detalle || []
      const totalCdpsActivos = saldoDisponibilidadReal.cdps_activos.total_activos || 0

      const hoy = new Date()
      const treintaDias = new Date(hoy.getTime() + 30 * 24 * 60 * 60 * 1000)

      const cdpsProximosAVencer = saldoDisponibilidadReal.cdps_activos.expedidos.detalle
        ?.filter(cdp => {
          if (!cdp.fecha_vencimiento) return false
          const fechaVencimiento = new Date(cdp.fecha_vencimiento)
          return fechaVencimiento <= treintaDias && fechaVencimiento >= hoy
        }) || []

      rubrosConDisponibilidad.push({
        id: rubro.id,
        codigo_completo: rubro.codigo_completo,
        nombre_cuenta: rubro.nombre_cuenta,
        tipo: rubro.tipo,
        nivel: rubro.nivel,
        presupuesto_inicial: rubro.presupuesto_inicial || 0,
        presupuesto_actual: rubro.presupuesto_actual || 0,
        ejecutado: rubro.ejecutado || 0,
        disponible: saldoDisponibilidadReal.saldo_disponible.valor || 0,
        valor_comprometido: saldoDisponibilidadReal.cdps_activos.total_activos || 0,
        valor_cdps_elaborados: saldoDisponibilidadReal.cdps_activos.elaborados.valor_total || 0,
        valor_cdps_expedidos: saldoDisponibilidadReal.cdps_activos.expedidos.valor_total || 0,
        valor_cdps_anulados: 0,
        total_cdps_activos: totalCdpsActivos,
        cdps_elaborados: cdpsElaborados,
        cdps_expedidos: cdpsExpedidos,
        cdps_proximos_vencer: cdpsProximosAVencer,
        activo: rubro.activo
      })
    } catch (rubroError) {
      logger.error(`Error procesando rubro ${rubro.codigo_completo}:`, rubroError)
      rubrosConDisponibilidad.push({
        id: rubro.id,
        codigo_completo: rubro.codigo_completo,
        nombre_cuenta: rubro.nombre_cuenta,
        tipo: rubro.tipo,
        nivel: rubro.nivel,
        presupuesto_inicial: rubro.presupuesto_inicial || 0,
        presupuesto_actual: rubro.presupuesto_actual || 0,
        ejecutado: rubro.ejecutado || 0,
        disponible: 0,
        valor_comprometido: 0,
        valor_cdps_elaborados: 0,
        valor_cdps_expedidos: 0,
        valor_cdps_anulados: 0,
        total_cdps_activos: 0,
        cdps_elaborados: [],
        cdps_expedidos: [],
        cdps_proximos_vencer: [],
        activo: rubro.activo,
        error: 'Error al cargar disponibilidad'
      })
    }
  }

  return rubrosConDisponibilidad
}

export const usePresupuestoGastos = () => {
  const { vigenciaActual } = useVigenciaContext()
  const queryClient = useQueryClient()
  const [filtroTexto, setFiltroTexto] = useState('')

  const query = useQuery({
    queryKey: presupuestoGastosQueryKeys.list(vigenciaActual),
    queryFn: fetchRubrosConDisponibilidad,
    enabled: !!vigenciaActual,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  })

  const rubros = query.data ?? []

  // Filtrar rubros según texto de búsqueda
  const rubrosFiltrados = rubros.filter(rubro =>
    rubro.codigo_completo.toLowerCase().includes(filtroTexto.toLowerCase()) ||
    rubro.nombre_cuenta.toLowerCase().includes(filtroTexto.toLowerCase())
  )

  return {
    rubros,
    rubrosFiltrados,
    loading: query.isLoading,
    error: query.error ? (query.error instanceof Error ? query.error.message : 'Error al cargar los datos del presupuesto de gastos') : null,
    filtroTexto,
    setFiltroTexto,
    recargarDatos: () => { queryClient.invalidateQueries({ queryKey: presupuestoGastosQueryKeys.all }) }
  }
}
