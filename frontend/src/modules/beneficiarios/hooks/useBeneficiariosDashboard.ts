/**
 * useBeneficiariosDashboard
 * Hook principal para el dashboard del módulo de Beneficiarios
 *
 * Este hook centraliza toda la lógica de cálculo de KPIs y métricas
 * para el dashboard de beneficiarios.
 */

import { useMemo } from 'react'
import { useListarBeneficiarios } from './useBeneficiarios'
import type { Beneficiario, FiltrosBeneficiarios } from '../types/beneficiarios.types'
import { TipoBeneficiario, EstadoBeneficiario } from '../types/beneficiarios.types'

export interface DashboardKPIs {
  total: number
  activos: number
  inactivos: number
  porcentajeActivos: number
  nuevosUltimos7Dias: number
  nuevosUltimos30Dias: number
  crecimientoMensual: number
  crecimientoMensualPorcentaje: number
}

export interface StatsPorTipo {
  [key: string]: {
    total: number
    activos: number
    inactivos: number
  }
}

export interface Actividad {
  id: string
  tipo: 'creado' | 'modificado' | 'activado' | 'inactivado' | 'bloqueado'
  titulo: string
  descripcion: string
  timestamp: Date
  timestampRelativo: string
  beneficiario?: Beneficiario
}

export interface FiltrosDashboard {
  tipo_beneficiario?: string
  estado?: string
}

export interface DashboardData {
  kpis: DashboardKPIs
  statsPorTipo: StatsPorTipo
  conteos: Record<string, number>
  actividades: Actividad[]
  isLoading: boolean
  isError: boolean
  refetch: () => void
}

/**
 * Helper para formatear tiempo relativo
 */
function formatearTiempoRelativo(fecha: Date | string): string {
  const fechaObj = typeof fecha === 'string' ? new Date(fecha) : fecha
  const ahora = new Date()
  const diferenciaMs = ahora.getTime() - fechaObj.getTime()
  const diferenciaSegundos = Math.floor(diferenciaMs / 1000)
  const diferenciaMinutos = Math.floor(diferenciaSegundos / 60)
  const diferenciaHoras = Math.floor(diferenciaMinutos / 60)
  const diferenciaDias = Math.floor(diferenciaHoras / 24)

  if (diferenciaSegundos < 60) {
    return 'hace un momento'
  } else if (diferenciaMinutos < 60) {
    return `hace ${diferenciaMinutos} minuto${diferenciaMinutos !== 1 ? 's' : ''}`
  } else if (diferenciaHoras < 24) {
    return `hace ${diferenciaHoras} hora${diferenciaHoras !== 1 ? 's' : ''}`
  } else if (diferenciaDias === 1) {
    return 'ayer'
  } else if (diferenciaDias < 7) {
    return `hace ${diferenciaDias} días`
  } else {
    const semanas = Math.floor(diferenciaDias / 7)
    return `hace ${semanas} semana${semanas !== 1 ? 's' : ''}`
  }
}

/**
 * Hook principal del dashboard de beneficiarios
 */
export function useBeneficiariosDashboard(filtros?: FiltrosBeneficiarios): DashboardData {
  const {
    data: beneficiarios = [],
    isLoading,
    isError,
    refetch
  } = useListarBeneficiarios(filtros || {})

  const kpis = useMemo<DashboardKPIs>(() => {
    const total = beneficiarios.length
    const activos = beneficiarios.filter(b => b.estado === EstadoBeneficiario.ACTIVO).length
    const inactivos = total - activos
    const porcentajeActivos = total > 0 ? Math.round((activos / total) * 100) : 0

    const ahora = new Date()
    const hace7Dias = new Date(ahora.getTime() - 7 * 24 * 60 * 60 * 1000)
    const hace30Dias = new Date(ahora.getTime() - 30 * 24 * 60 * 60 * 1000)

    // Usar created_at (campo real del tipo Beneficiario)
    const nuevosUltimos7Dias = beneficiarios.filter(b => {
      if (!b.created_at) return false
      const fechaCreacion = new Date(b.created_at)
      return fechaCreacion >= hace7Dias && fechaCreacion <= ahora
    }).length

    const nuevosUltimos30Dias = beneficiarios.filter(b => {
      if (!b.created_at) return false
      const fechaCreacion = new Date(b.created_at)
      return fechaCreacion >= hace30Dias && fechaCreacion <= ahora
    }).length

    // Calcular crecimiento mensual
    const mesActual = ahora.getMonth()
    const anioActual = ahora.getFullYear()
    const mesAnterior = mesActual === 0 ? 11 : mesActual - 1
    const anioMesAnterior = mesActual === 0 ? anioActual - 1 : anioActual

    const creadosMesActual = beneficiarios.filter(b => {
      if (!b.created_at) return false
      const fecha = new Date(b.created_at)
      return fecha.getMonth() === mesActual && fecha.getFullYear() === anioActual
    }).length

    const creadosMesAnterior = beneficiarios.filter(b => {
      if (!b.created_at) return false
      const fecha = new Date(b.created_at)
      return fecha.getMonth() === mesAnterior && fecha.getFullYear() === anioMesAnterior
    }).length

    const crecimientoMensual = creadosMesActual - creadosMesAnterior
    const crecimientoMensualPorcentaje = creadosMesAnterior > 0
      ? Math.round((crecimientoMensual / creadosMesAnterior) * 100)
      : creadosMesActual > 0 ? 100 : 0

    return {
      total,
      activos,
      inactivos,
      porcentajeActivos,
      nuevosUltimos7Dias,
      nuevosUltimos30Dias,
      crecimientoMensual,
      crecimientoMensualPorcentaje
    }
  }, [beneficiarios])

  const conteos = useMemo<Record<string, number>>(() => {
    const counts: Record<string, number> = { TODOS: beneficiarios.length }
    for (const b of beneficiarios) {
      const tipo = b.tipo_beneficiario
      counts[tipo] = (counts[tipo] || 0) + 1
    }
    return counts
  }, [beneficiarios])

  const statsPorTipo = useMemo<StatsPorTipo>(() => {
    const stats: StatsPorTipo = {}
    const tipos = [
      TipoBeneficiario.EMPLEADO,
      TipoBeneficiario.CONTRATISTA,
      TipoBeneficiario.PROVEEDOR,
      TipoBeneficiario.ENTIDAD_PUBLICA,
      TipoBeneficiario.PENSIONADO
    ]

    for (const tipo of tipos) {
      const delTipo = beneficiarios.filter(b => b.tipo_beneficiario === tipo)
      const activos = delTipo.filter(b => b.estado === EstadoBeneficiario.ACTIVO).length
      stats[tipo] = {
        total: delTipo.length,
        activos,
        inactivos: delTipo.length - activos
      }
    }

    const tiposConocidos = tipos as string[]
    const otros = beneficiarios.filter(b => !tiposConocidos.includes(b.tipo_beneficiario))
    const otrosActivos = otros.filter(b => b.estado === EstadoBeneficiario.ACTIVO).length
    stats['otros'] = {
      total: otros.length,
      activos: otrosActivos,
      inactivos: otros.length - otrosActivos
    }

    return stats
  }, [beneficiarios])

  const actividades = useMemo<Actividad[]>(() => {
    const actividadesOrdenadas: Actividad[] = []

    // Generar actividades basadas en los datos reales usando created_at / updated_at
    for (const b of beneficiarios.slice(0, 15)) {
      if (b.created_at) {
        actividadesOrdenadas.push({
          id: `act-${b.id}-creado`,
          tipo: 'creado',
          titulo: 'Beneficiario creado',
          descripcion: b.nombre_completo || `${b.primer_nombre ?? ''} ${b.primer_apellido ?? ''}`.trim() || b.razon_social || `ID: ${b.id}`,
          timestamp: new Date(b.created_at),
          timestampRelativo: formatearTiempoRelativo(b.created_at),
          beneficiario: b
        })
      }

      if (b.updated_at && b.updated_at !== b.created_at) {
        actividadesOrdenadas.push({
          id: `act-${b.id}-modificado`,
          tipo: 'modificado',
          titulo: 'Información actualizada',
          descripcion: b.nombre_completo || `${b.primer_nombre ?? ''} ${b.primer_apellido ?? ''}`.trim() || b.razon_social || `ID: ${b.id}`,
          timestamp: new Date(b.updated_at),
          timestampRelativo: formatearTiempoRelativo(b.updated_at),
          beneficiario: b
        })
      }
    }

    // Ordenar por fecha más reciente y tomar los primeros 10
    return actividadesOrdenadas
      .sort((a, b) => b.timestamp.getTime() - a.timestamp.getTime())
      .slice(0, 10)
  }, [beneficiarios])

  return {
    kpis,
    statsPorTipo,
    conteos,
    actividades,
    isLoading,
    isError,
    refetch
  }
}
